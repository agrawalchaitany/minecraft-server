package local.network;

import java.io.File;
import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.logging.Logger;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * A game server's own lobby world (Survival #1's Harvest Hollow), between the network lobby and the real
 * world, as big networks do it: a separate empty world called "lobby" holds the build from NETWORK_SPAWN_DIR.
 * New players arrive there, /spawn and deaths without a bed bring players back, the whole world is protected
 * (no breaking, placing, damage), its people are spawned by Npcs, and its Wild Gate sends players to a random
 * safe spot in the real world. New players get a welcome and a starter kit.
 */
final class SpawnLobby implements Listener {
    private final JavaPlugin plugin;
    private final Logger log;
    private final World world;       // the lobby world
    private final World wild;        // the real survival world
    private final Hub hub;
    private final Set<Long> gate;
    private final Map<UUID, Long> cooldown = new ConcurrentHashMap<>();
    private final Random random = new Random();

    SpawnLobby(JavaPlugin plugin, World wild, File dir) {
        this.plugin = plugin;
        this.log = plugin.getLogger();
        this.wild = wild;
        // An empty world: the default ChunkGenerator generates nothing.
        this.world = new org.bukkit.WorldCreator("lobby").generator(new org.bukkit.generator.ChunkGenerator() {})
            .environment(World.Environment.NORMAL).generateStructures(false).createWorld();
        world.setSpawnFlags(false, false);
        world.setStorm(false);
        world.setDifficulty(org.bukkit.Difficulty.PEACEFUL);
        this.hub = new Hub(world, dir);
        this.gate = hub.rtpCells();
        // Take the earlier floating version back out of the real world.
        File[] old = plugin.getDataFolder().listFiles((d, n) -> n.startsWith("spawn-built-"));
        if (old != null && old.length > 0) {
            new Hub(wild, dir).clear(log);
            for (File f : old) f.delete();
        }
    }

    boolean ready() { return hub.loaded; }

    void start() {
        File marker = new File(plugin.getDataFolder(), "lobbyworld-built-" + hub.version());
        // Rebuild if it was never built, or if the ground under the spawn is missing (the world lost it).
        boolean missing = hub.spawn().clone().add(0, -1, 0).getBlock().getType().isAir();
        if (!marker.exists() || missing) {
            if (marker.exists()) log.warning("The spawn lobby's ground is missing; rebuilding it");
            hub.build(log);
            world.save();
            try {
                plugin.getDataFolder().mkdirs();
                marker.createNewFile();
            } catch (IOException e) {
                log.warning("Could not record that the spawn was built: " + e.getMessage());
            }
        }
        Location s = hub.spawn();
        world.setSpawnLocation(s);
        world.setTime(12800);
        // Always dusk in the lobby world, as on the surveyed server.
        plugin.getServer().getScheduler().runTaskTimer(plugin, () -> world.setTime(12800), 200, 200);
        java.util.Set<Long> chunks = new java.util.HashSet<>();
        for (Hub.Label l : hub.labels()) chunks.add(((long) ((int) Math.floor(l.x()) >> 4) << 32) ^ (((int) Math.floor(l.z()) >> 4) & 0xffffffffL));
        for (long c : chunks) world.setChunkForceLoaded((int) (c >> 32), (int) c, true);
        for (Hub.Label l : hub.labels()) {
            NamedTextColor colour = NamedTextColor.NAMES.value(l.colour());
            world.spawn(new Location(world, l.x(), l.y(), l.z()), ArmorStand.class, a -> {
                a.setMarker(true);
                a.setVisible(false);
                a.setGravity(false);
                a.setInvulnerable(true);
                a.setPersistent(false);
                a.setCustomNameVisible(true);
                a.customName(Component.text(l.text(), colour == null ? NamedTextColor.WHITE : colour, TextDecoration.BOLD));
                a.addScoreboardTag("network-label");
            });
        }
        Npcs npcs = new Npcs(world, hub.mobs(), log);
        plugin.getServer().getPluginManager().registerEvents(npcs, plugin);
        npcs.start();
        if (hub.hasMine()) {
            resetMine();
            plugin.getServer().getScheduler().runTaskTimer(plugin, () -> {
                resetMine();
                plugin.getServer().broadcast(Component.text("| Mine has been reset, new level - Normal.\n| Teleport - /warp mine", NamedTextColor.YELLOW));
            }, 15 * 60 * 20L, 15 * 60 * 20L);
        }
        log.info("Spawn lobby ready: " + hub.name() + " (" + gate.size() + " Wild Gate cells" + (hub.hasMine() ? ", a mine" : "") + ")");
    }

    Location spawn() { return hub.spawn(); }

    /** Refill the mine with ore; anyone inside is lifted to its floor first so nobody is buried. */
    private void resetMine() {
        java.util.List<Material> pool = new java.util.ArrayList<>();
        for (String part : hub.mineOres().split(",")) {
            String[] kv = part.trim().split("\\*");
            Material m = Material.matchMaterial(kv[0]);
            int w = kv.length > 1 ? (int) Math.round(Double.parseDouble(kv[1])) : 1;
            if (m != null) for (int i = 0; i < w; i++) pool.add(m);
        }
        if (pool.isEmpty()) return;
        for (Player p : world.getPlayers()) {
            Location l = p.getLocation();
            if (l.getX() >= hub.mine("x1") && l.getX() <= hub.mine("x2") + 1 && l.getZ() >= hub.mine("z1") && l.getZ() <= hub.mine("z2") + 1
                    && l.getY() < hub.mine("y2") + 2) p.teleport(hub.mineWarp());
        }
        for (int x = hub.mine("x1"); x <= hub.mine("x2"); x++)
            for (int y = hub.mine("y1"); y <= hub.mine("y2"); y++)
                for (int z = hub.mine("z1"); z <= hub.mine("z2"); z++)
                    world.getBlockAt(x, y, z).setType(pool.get(random.nextInt(pool.size())), false);
    }

    private boolean guarded(Player p) { return !p.hasPermission("network.build"); }

    private boolean inLobby(Location l) { return l.getWorld() == world; }

    private boolean inMine(Location l) {
        return hub.hasMine() && l.getWorld() == world && l.getBlockX() >= hub.mine("x1") && l.getBlockX() <= hub.mine("x2")
            && l.getBlockY() >= hub.mine("y1") && l.getBlockY() <= hub.mine("y2") && l.getBlockZ() >= hub.mine("z1") && l.getBlockZ() <= hub.mine("z2");
    }

    // ---- arriving ----

    @EventHandler
    public void onJoin(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        if (p.hasPlayedBefore()) return;
        p.teleport(hub.spawn());
        p.sendMessage(Component.text("┏━━━ Welcome to " + hub.name() + " Survival #1", NamedTextColor.GOLD, TextDecoration.BOLD));
        p.sendMessage(Component.text("┃ Read the board, visit the Tutorial booth, then walk south", NamedTextColor.GRAY));
        p.sendMessage(Component.text("┃ through the Wild Gate to start your adventure.", NamedTextColor.GRAY));
        p.sendMessage(Component.text("┃ /spawn brings you back here, /lobby to the lobby.", NamedTextColor.GRAY));
        p.sendMessage(Component.text("┗━━━━━━━━━━━━━━━━", NamedTextColor.GOLD));
        for (ItemStack it : List.of(new ItemStack(Material.STONE_SWORD), new ItemStack(Material.STONE_PICKAXE),
                new ItemStack(Material.STONE_AXE), new ItemStack(Material.STONE_SHOVEL), new ItemStack(Material.BREAD, 16),
                new ItemStack(Material.TORCH, 16), new ItemStack(Material.OAK_LOG, 8))) {
            p.getInventory().addItem(it);
        }
        p.sendMessage(Component.text("| Received kit: starter.", NamedTextColor.GREEN));
    }

    @EventHandler
    public void onRespawn(PlayerRespawnEvent e) {
        if (!e.isBedSpawn() && !e.isAnchorSpawn()) e.setRespawnLocation(hub.spawn());
    }

    // ---- the Wild Gate ----

    @EventHandler
    public void onMove(PlayerMoveEvent e) {
        Location to = e.getTo();
        if (to == null || to.getWorld() != world) return;
        // Fell off the edge of the floating spawn: catch them before they hit the ground far below.
        if (to.getY() < hub.boundsY1()) {
            e.getPlayer().teleport(hub.spawn());
            return;
        }
        if (to.getBlockX() == e.getFrom().getBlockX() && to.getBlockZ() == e.getFrom().getBlockZ()) return;
        if (!gate.contains(Hub.cell(to.getBlockX(), to.getBlockY(), to.getBlockZ()))) return;
        Player p = e.getPlayer();
        long now = System.currentTimeMillis();
        Long last = cooldown.get(p.getUniqueId());
        if (last != null && now - last < 4000) return;
        cooldown.put(p.getUniqueId(), now);
        Location target = randomSpot();
        if (target == null) {
            p.sendMessage(Component.text("The Wild Gate flickers... try again.", NamedTextColor.RED));
            return;
        }
        p.sendMessage(Component.text("The Wild Gate carries you away...", NamedTextColor.LIGHT_PURPLE));
        p.teleport(target);
    }

    private Location randomSpot() {
        int r = hub.rtpRadius();
        for (int i = 0; i < 12; i++) {
            int x = random.nextInt(2 * r) - r, z = random.nextInt(2 * r) - r;
            if (Math.abs(x) < 200 && Math.abs(z) < 200) continue;
            Block top = wild.getHighestBlockAt(x, z);
            Material m = top.getType();
            if (m == Material.WATER || m == Material.LAVA || m.name().contains("LEAVES") || m == Material.MAGMA_BLOCK
                    || m == Material.CACTUS || m == Material.POWDER_SNOW) continue;
            return new Location(wild, x + 0.5, top.getY() + 1, z + 0.5, random.nextFloat() * 360, 0);
        }
        return null;
    }

    /** /spawn on this server means the lobby world (HuskHomes' own /spawn would mean the real world's). */
    @EventHandler(priority = EventPriority.LOWEST)
    public void onCommand(org.bukkit.event.player.PlayerCommandPreprocessEvent e) {
        String m = e.getMessage().toLowerCase(java.util.Locale.ROOT).trim();
        if (m.equals("/spawn") || m.equals("/lobbyspawn")) {
            e.setCancelled(true);
            e.getPlayer().teleport(hub.spawn());
        } else if ((m.equals("/warp mine") || m.equals("/mine")) && hub.hasMine()) {
            e.setCancelled(true);
            e.getPlayer().teleport(hub.mineWarp());
        } else if (m.equals("/wild") || m.equals("/rtp")) {
            e.setCancelled(true);
            Location t = randomSpot();
            if (t != null) e.getPlayer().teleport(t);
        }
    }

    // ---- protection ----

    @EventHandler(priority = EventPriority.HIGH)
    public void onBreak(BlockBreakEvent e) {
        if (inMine(e.getBlock().getLocation())) return;
        if (guarded(e.getPlayer()) && inLobby(e.getBlock().getLocation())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onPlace(BlockPlaceEvent e) {
        if (guarded(e.getPlayer()) && inLobby(e.getBlock().getLocation())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onUse(PlayerInteractEvent e) {
        // Chests, barrels and doors in the spawn are decoration: no looting or trampling.
        if (e.getClickedBlock() != null && guarded(e.getPlayer()) && inLobby(e.getClickedBlock().getLocation())) {
            Material t = e.getClickedBlock().getType();
            if (t.name().contains("CHEST") || t == Material.BARREL || t == Material.FARMLAND || t.name().contains("SHULKER")
                    || t == Material.CRAFTING_TABLE || t.name().endsWith("_BED")) e.setCancelled(true);
        }
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDamage(EntityDamageEvent e) {
        if (e.getEntity() instanceof Player p && inLobby(p.getLocation())) {
            e.setCancelled(true);
            if (e.getCause() == EntityDamageEvent.DamageCause.VOID) p.teleport(hub.spawn());
        }
    }
}
