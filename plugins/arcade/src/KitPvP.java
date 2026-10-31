package local.arcade;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.AbstractArrow;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.block.Action;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.persistence.PersistentDataType;

/**
 * Free-for-all arena. Players start on a safe platform above it, pick a kit, and drop in at a random spot.
 * A kill heals you and gives a golden apple; kills, deaths and best streaks are saved.
 */
final class KitPvP extends Game {
    private static final int Y = 64, SAFE_Y = 90, ARENA_RADIUS = 24;

    private record Kit(String name, Material icon, NamedTextColor color, String description) {}

    private static final List<Kit> KITS = List.of(
        new Kit("Warrior", Material.IRON_SWORD, NamedTextColor.RED, "Iron sword and iron armour"),
        new Kit("Archer", Material.BOW, NamedTextColor.GREEN, "Bow, 32 arrows, stone sword, light armour"),
        new Kit("Tank", Material.DIAMOND_CHESTPLATE, NamedTextColor.AQUA, "Diamond armour and a stone axe"),
        new Kit("Scout", Material.ENDER_PEARL, NamedTextColor.LIGHT_PURPLE, "Iron sword, 3 ender pearls, 16 snowballs"));

    private static final class Stats { String name; int kills, deaths, best, streak; }

    private static final class Menu implements InventoryHolder {
        Inventory inv;
        @Override public Inventory getInventory() { return inv; }
    }

    private final Map<UUID, Stats> stats = new HashMap<>();
    private final Random random = new Random();
    private File statsFile;
    private boolean dirty;
    private int seconds;
    private ArmorStand leaderboard;
    private NamespacedKey menuKey;

    KitPvP(Arcade plugin) { super(plugin); }

    @Override String name() { return "KitPvP"; }
    @Override int borderSize() { return 2 * ARENA_RADIUS + 30; }
    @Override Location spawn() { return new Location(world, 0.5, SAFE_Y + 1, 0.5); }

    @Override
    void init(org.bukkit.World w) {
        menuKey = new NamespacedKey(plugin, "kit-menu");
        statsFile = new File(plugin.getDataFolder(), "kitpvp-stats.yml");
        loadStats();
        super.init(w);
        for (int cx = -2; cx <= 1; cx++) for (int cz = -2; cz <= 1; cz++) world.setChunkForceLoaded(cx, cz, true);
        leaderboard = world.spawn(new Location(world, 0.5, SAFE_Y + 3.2, 0.5), ArmorStand.class, a -> {
            a.setMarker(true);
            a.setVisible(false);
            a.setGravity(false);
            a.setPersistent(false);
            a.setCustomNameVisible(true);
            a.addScoreboardTag("arcade-npc");
        });
        updateLeaderboard();
    }

    // ---- map ----

    @Override
    void buildMap() {
        int r = ARENA_RADIUS;
        for (int x = -r - 1; x <= r + 1; x++) {
            for (int z = -r - 1; z <= r + 1; z++) {
                double d = Math.hypot(x + 0.5, z + 0.5);
                for (int y = Y + 1; y <= Y + 6; y++) build.set(x, y, z, Material.AIR);
                if (d > r) continue;
                int n = Build.noise(x, z, 7);
                Material top = d > r - 1.2 ? Material.STONE_BRICKS
                    : n < 12 ? Material.COARSE_DIRT : n < 22 ? Material.MOSSY_COBBLESTONE : n < 30 ? Material.STONE : Material.GRASS_BLOCK;
                build.set(x, Y, z, top);
                int depth = 1 + (int) ((r - d) * 0.5);
                for (int k = 1; k <= depth; k++) build.set(x, Y - k, z, k <= 2 ? Material.DIRT : Material.STONE);
            }
        }
        // Cover: six pillars, low walls between them, and a raised middle.
        for (int i = 0; i < 6; i++) {
            double a = i * Math.PI / 3;
            int px = (int) Math.round(12 * Math.cos(a)), pz = (int) Math.round(12 * Math.sin(a));
            build.box(px, Y + 1, pz, px + 1, Y + 4, pz + 1, Material.STONE_BRICKS);
            build.set(px, Y + 5, pz, Material.LANTERN);
            double b = a + Math.PI / 6;
            int wx = (int) Math.round(18 * Math.cos(b)), wz = (int) Math.round(18 * Math.sin(b));
            for (int k = -2; k <= 2; k++) {
                int x = wx + (int) Math.round(k * -Math.sin(b)), z = wz + (int) Math.round(k * Math.cos(b));
                build.set(x, Y + 1, z, Material.COBBLESTONE_WALL);
            }
        }
        build.box(-2, Y + 1, -2, 2, Y + 1, 2, Material.POLISHED_ANDESITE);
        build.box(-1, Y + 2, -1, 1, Y + 2, 1, Material.POLISHED_ANDESITE);
        // The safe platform above the arena.
        build.box(-4, SAFE_Y, -4, 4, SAFE_Y, 4, Material.SMOOTH_QUARTZ);
        build.set(0, SAFE_Y, 0, Material.SEA_LANTERN);
        for (int y = SAFE_Y + 1; y <= SAFE_Y + 3; y++) {
            for (int i = -5; i <= 5; i++) {
                build.set(i, y, -5, Material.BARRIER);
                build.set(i, y, 5, Material.BARRIER);
                build.set(-5, y, i, Material.BARRIER);
                build.set(5, y, i, Material.BARRIER);
            }
        }
    }

    private boolean onPlatform(Player p) { return p.getLocation().getY() > SAFE_Y - 2; }

    private Location arenaSpot() {
        double a = random.nextDouble() * 2 * Math.PI;
        double x = 16 * Math.cos(a) + 0.5, z = 16 * Math.sin(a) + 0.5;
        float yaw = (float) Math.toDegrees(Math.atan2(x, -z));
        return new Location(world, x, Y + 1, z, yaw, 0);
    }

    // ---- kits ----

    private void toPlatform(Player p) {
        reset(p, GameMode.ADVENTURE);
        p.teleport(spawn());
        ItemStack chooser = item(Material.COMPASS, 1, "Choose a kit", NamedTextColor.AQUA, "Right-click to pick a kit and fight");
        var meta = chooser.getItemMeta();
        meta.getPersistentDataContainer().set(menuKey, PersistentDataType.BYTE, (byte) 1);
        chooser.setItemMeta(meta);
        p.getInventory().setItem(4, chooser);
        p.getInventory().setHeldItemSlot(4);
    }

    private void openKits(Player p) {
        Menu holder = new Menu();
        Inventory inv = Bukkit.createInventory(holder, 9, Component.text("Choose a kit"));
        holder.inv = inv;
        for (int n = 0; n < KITS.size(); n++) {
            Kit k = KITS.get(n);
            inv.setItem(1 + 2 * n, item(k.icon(), 1, k.name(), k.color(), k.description(), "Click to fight"));
        }
        p.openInventory(inv);
    }

    private void giveKit(Player p, Kit k) {
        reset(p, GameMode.ADVENTURE);
        PlayerInventory inv = p.getInventory();
        switch (k.name()) {
            case "Warrior" -> {
                inv.addItem(new ItemStack(Material.IRON_SWORD));
                inv.setArmorContents(new ItemStack[] {new ItemStack(Material.IRON_BOOTS), new ItemStack(Material.IRON_LEGGINGS),
                    new ItemStack(Material.IRON_CHESTPLATE), new ItemStack(Material.IRON_HELMET)});
            }
            case "Archer" -> {
                inv.addItem(new ItemStack(Material.STONE_SWORD), new ItemStack(Material.BOW), new ItemStack(Material.ARROW, 32));
                inv.setArmorContents(new ItemStack[] {new ItemStack(Material.LEATHER_BOOTS), new ItemStack(Material.CHAINMAIL_LEGGINGS),
                    new ItemStack(Material.CHAINMAIL_CHESTPLATE), new ItemStack(Material.LEATHER_HELMET)});
            }
            case "Tank" -> {
                inv.addItem(new ItemStack(Material.STONE_AXE));
                inv.setArmorContents(new ItemStack[] {new ItemStack(Material.DIAMOND_BOOTS), new ItemStack(Material.DIAMOND_LEGGINGS),
                    new ItemStack(Material.DIAMOND_CHESTPLATE), new ItemStack(Material.DIAMOND_HELMET)});
            }
            default -> {
                inv.addItem(new ItemStack(Material.IRON_SWORD), new ItemStack(Material.ENDER_PEARL, 3), new ItemStack(Material.SNOWBALL, 16));
                inv.setArmorContents(new ItemStack[] {new ItemStack(Material.CHAINMAIL_BOOTS), new ItemStack(Material.LEATHER_LEGGINGS),
                    new ItemStack(Material.CHAINMAIL_CHESTPLATE), new ItemStack(Material.LEATHER_HELMET)});
            }
        }
        inv.addItem(new ItemStack(Material.GOLDEN_APPLE));
        p.teleport(arenaSpot());
        title(p, k.name(), k.color(), "Fight!");
        sound(p, "item.armor.equip_iron", 1f);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onUse(PlayerInteractEvent e) {
        if (e.getHand() != EquipmentSlot.HAND || e.getAction() == Action.PHYSICAL) return;
        ItemStack it = e.getItem();
        if (it == null || !it.hasItemMeta() || !it.getItemMeta().getPersistentDataContainer().has(menuKey, PersistentDataType.BYTE)) return;
        e.setCancelled(true);
        openKits(e.getPlayer());
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onClick(InventoryClickEvent e) {
        if (!(e.getView().getTopInventory().getHolder() instanceof Menu)) {
            // Keep the kit chooser in place on the platform.
            if (e.getWhoClicked() instanceof Player p && onPlatform(p) && !isAdminBuilding(p)) e.setCancelled(true);
            return;
        }
        e.setCancelled(true);
        if (!(e.getWhoClicked() instanceof Player p) || e.getClickedInventory() != e.getView().getTopInventory()) return;
        int slot = e.getSlot();
        if (slot % 2 == 1 && (slot - 1) / 2 < KITS.size()) {
            p.closeInventory();
            if (onPlatform(p)) giveKit(p, KITS.get((slot - 1) / 2));
        }
    }

    @EventHandler
    public void onDrag(InventoryDragEvent e) {
        if (e.getView().getTopInventory().getHolder() instanceof Menu) e.setCancelled(true);
    }

    // ---- rules ----

    @Override
    void joined(Player p) {
        stats(p);
        toPlatform(p);
        p.sendMessage(Component.text("Welcome to KitPvP! ", NamedTextColor.AQUA, TextDecoration.BOLD)
            .append(Component.text("Right-click the compass to pick a kit. Kills heal you. /stats, /top, /lobby to leave.", NamedTextColor.GRAY)));
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> { if (p.isOnline() && onPlatform(p)) openKits(p); }, 10);
    }

    @Override
    void left(Player p) {}

    @Override
    boolean canHurt(Player victim, Player attacker) {
        if (onPlatform(victim)) return false;
        return attacker == null || !onPlatform(attacker);
    }

    @Override
    void died(Player p, Player killer, boolean fell) {
        Stats s = stats(p);
        if (onPlatform(p)) {
            toPlatform(p);
            return;
        }
        s.deaths++;
        s.streak = 0;
        dirty = true;
        if (killer != null && !killer.equals(p)) {
            Stats k = stats(killer);
            k.kills++;
            k.streak++;
            k.best = Math.max(k.best, k.streak);
            killer.setHealth(20);
            killer.getInventory().addItem(new ItemStack(Material.GOLDEN_APPLE));
            sound(killer, "entity.player.levelup", 1.5f);
            broadcast(Component.text(p.getName() + (fell ? " was knocked off by " : " was killed by ") + killer.getName(), NamedTextColor.GRAY));
            if (k.streak == 3 || k.streak == 5 || k.streak % 10 == 0) {
                broadcast(Component.text(killer.getName() + " is on a " + k.streak + " kill streak!", NamedTextColor.GOLD, TextDecoration.BOLD));
            }
        } else {
            broadcast(Component.text(p.getName() + (fell ? " fell off the arena" : " died"), NamedTextColor.GRAY));
        }
        toPlatform(p);
        title(p, "You died", NamedTextColor.RED, killer != null ? "Killed by " + killer.getName() : "Pick a kit and go again");
        plugin.getServer().getScheduler().runTaskLater(plugin, () -> { if (p.isOnline() && onPlatform(p)) openKits(p); }, 20);
    }

    @Override
    void tick(boolean fullSecond) {
        if (!fullSecond) return;
        seconds++;
        for (Player p : players()) {
            Stats s = stats(p);
            if (onPlatform(p)) bar(p, "Right-click the compass to pick a kit", NamedTextColor.YELLOW);
            else bar(p, "Kills " + s.kills + "   Deaths " + s.deaths + "   Streak " + s.streak, NamedTextColor.AQUA);
        }
        if (seconds % 10 == 0) updateLeaderboard();
        if (seconds % 30 == 0) {
            for (Entity e : world.getEntities()) if (e instanceof AbstractArrow a && a.isInBlock()) a.remove();
            if (dirty) saveStats();
        }
    }

    // ---- stats ----

    private Stats stats(Player p) {
        Stats s = stats.computeIfAbsent(p.getUniqueId(), id -> new Stats());
        s.name = p.getName();
        return s;
    }

    private List<Stats> top(int n) {
        List<Stats> all = new ArrayList<>(stats.values());
        all.sort((a, b) -> b.kills != a.kills ? b.kills - a.kills : a.deaths - b.deaths);
        return all.subList(0, Math.min(n, all.size()));
    }

    private void updateLeaderboard() {
        if (leaderboard == null || !leaderboard.isValid()) return;
        StringBuilder b = new StringBuilder("Top killers: ");
        List<Stats> t = top(3);
        if (t.isEmpty()) b.append("nobody yet");
        for (int i = 0; i < t.size(); i++) b.append(i > 0 ? "   " : "").append(i + 1).append(". ").append(t.get(i).name).append(" (").append(t.get(i).kills).append(")");
        leaderboard.customName(Component.text(b.toString(), NamedTextColor.GOLD));
    }

    private void loadStats() {
        if (!statsFile.isFile()) return;
        YamlConfiguration y = YamlConfiguration.loadConfiguration(statsFile);
        for (String id : y.getKeys(false)) {
            try {
                Stats s = new Stats();
                s.name = y.getString(id + ".name", "?");
                s.kills = y.getInt(id + ".kills");
                s.deaths = y.getInt(id + ".deaths");
                s.best = y.getInt(id + ".best-streak");
                stats.put(UUID.fromString(id), s);
            } catch (IllegalArgumentException ignored) {
                // Not a player id.
            }
        }
    }

    private void saveStats() {
        YamlConfiguration y = new YamlConfiguration();
        for (var e : stats.entrySet()) {
            String id = e.getKey().toString();
            y.set(id + ".name", e.getValue().name);
            y.set(id + ".kills", e.getValue().kills);
            y.set(id + ".deaths", e.getValue().deaths);
            y.set(id + ".best-streak", e.getValue().best);
        }
        try {
            plugin.getDataFolder().mkdirs();
            y.save(statsFile);
            dirty = false;
        } catch (IOException ex) {
            plugin.getLogger().warning("Could not save KitPvP stats: " + ex.getMessage());
        }
    }

    @Override
    void shutdown() {
        if (dirty) saveStats();
        if (leaderboard != null) leaderboard.remove();
    }

    @Override
    void command(CommandSender sender, String command, String[] args) {
        switch (command) {
            case "kit" -> {
                if (sender instanceof Player p) {
                    if (onPlatform(p)) openKits(p);
                    else p.sendMessage(Component.text("You can change kit after you die (or from the platform).", NamedTextColor.RED));
                }
            }
            case "stats" -> {
                Stats s = null;
                if (args.length > 0) {
                    for (Stats x : stats.values()) if (args[0].equalsIgnoreCase(x.name)) s = x;
                } else if (sender instanceof Player p) {
                    s = stats(p);
                }
                if (s == null) {
                    sender.sendMessage(Component.text("No stats for that player yet.", NamedTextColor.RED));
                    return;
                }
                double kd = s.deaths == 0 ? s.kills : (double) s.kills / s.deaths;
                sender.sendMessage(Component.text(s.name + ": " + s.kills + " kills, " + s.deaths + " deaths, K/D "
                    + String.format("%.2f", kd) + ", best streak " + s.best, NamedTextColor.AQUA));
            }
            case "top" -> {
                sender.sendMessage(Component.text("---- Top KitPvP players ----", NamedTextColor.GOLD, TextDecoration.BOLD));
                List<Stats> t = top(10);
                for (int i = 0; i < t.size(); i++) {
                    sender.sendMessage(Component.text((i + 1) + ". " + t.get(i).name + " - " + t.get(i).kills + " kills, "
                        + t.get(i).deaths + " deaths", i == 0 ? NamedTextColor.GOLD : NamedTextColor.WHITE));
                }
            }
            default -> {
                if (args.length > 0 && args[0].equalsIgnoreCase("rebuild") && sender.hasPermission("arcade.admin")) {
                    buildMap();
                    sender.sendMessage("Arena rebuilt");
                } else {
                    sender.sendMessage(Component.text("KitPvP: " + players().size() + " playing. /kit, /stats, /top. Ops: /game rebuild", NamedTextColor.AQUA));
                }
            }
        }
    }
}
