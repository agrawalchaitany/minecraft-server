package local.network;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.entity.Arrow;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.entity.minecart.RideableMinecart;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.EntityDismountEvent;
import org.bukkit.event.entity.ProjectileHitEvent;
import org.bukkit.event.player.PlayerFishEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.vehicle.VehicleDamageEvent;
import org.bukkit.event.vehicle.VehicleDestroyEvent;
import org.bukkit.event.vehicle.VehicleExitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Vector;

/**
 * The things to do round the Sky Island's central plaza (network/lobby/src/quarter.py writes the lists in
 * layout.json): seats you can sit on, barrels that hand out a bow or a rod, the archery range, the timed hedge
 * maze, fishing, launch plates, the scenic railway, explorer progress and the live leaderboards.
 */
final class Activities implements Listener {
    private final JavaPlugin plugin;
    private final World world;
    private final Hub hub;
    private final Set<Long> seats = new HashSet<>();
    private final Map<Long, Map<?, ?>> gives = new HashMap<>();
    private final Map<Long, Double> launchers = new HashMap<>();
    private final Map<UUID, UUID> sitting = new HashMap<>();
    private final Map<UUID, Long> rideCooldown = new HashMap<>();
    private final Map<UUID, Long> mazeStart = new HashMap<>();
    private final Map<UUID, int[]> round = new HashMap<>();
    private final Map<UUID, Set<String>> explored = new HashMap<>();
    private final List<Map<?, ?>> zones;
    private final List<List<ArmorStand>> boardLines = new ArrayList<>();
    private final List<Map<?, ?>> boards;
    private long mazeS, mazeE, ridePlate;
    private Location rideAt;
    private Vector rideVel = new Vector();
    private int ax1, ay1, az1, ax2, ay2, az2, firingLine;
    /** Items lent out, with the zone they must stay in: leave it and they are taken back. */
    private final Map<Material, Map<?, ?>> lent = new HashMap<>();
    private boolean hasArchery;
    private final File file;
    private final YamlConfiguration data;

    Activities(JavaPlugin plugin, World world, Hub hub) {
        this.plugin = plugin;
        this.world = world;
        this.hub = hub;
        for (Map<?, ?> m : hub.list("seats")) seats.add(cell(m, "x", "y", "z"));
        for (Map<?, ?> m : hub.list("gives")) gives.put(cell(m, "x", "y", "z"), m);
        for (Map<?, ?> m : hub.list("launchers")) launchers.put(cell(m, "x", "y", "z"), num(m, "power"));
        for (Map<?, ?> m : hub.list("maze")) {
            mazeS = cell(m, "sx", "sy", "sz");
            mazeE = cell(m, "ex", "ey", "ez");
        }
        for (Map<?, ?> m : hub.list("ride")) {
            ridePlate = cell(m, "px", "py", "pz");
            rideAt = new Location(world, num(m, "x"), num(m, "y"), num(m, "z"));
            rideVel = new Vector(num(m, "vx"), 0, num(m, "vz"));
        }
        for (Map<?, ?> m : hub.list("archery")) {
            ax1 = (int) num(m, "x1"); ay1 = (int) num(m, "y1"); az1 = (int) num(m, "z1");
            ax2 = (int) num(m, "x2"); ay2 = (int) num(m, "y2"); az2 = (int) num(m, "z2");
            firingLine = (int) num(m, "line");
            hasArchery = true;
        }
        zones = hub.list("zones");
        for (Map<?, ?> g : hub.list("gives")) {
            Material mat = Material.matchMaterial(String.valueOf(g.get("item")));
            for (Map<?, ?> z : zones) {
                if (mat != null && String.valueOf(z.get("name")).equals(String.valueOf(g.get("zone")))) lent.put(mat, z);
            }
        }
        boards = hub.list("boards");
        file = new File(plugin.getDataFolder(), "activities.yml");
        data = file.isFile() ? YamlConfiguration.loadConfiguration(file) : new YamlConfiguration();
        if (data.isConfigurationSection("explored")) {
            for (String id : data.getConfigurationSection("explored").getKeys(false)) {
                explored.put(UUID.fromString(id), new HashSet<>(data.getStringList("explored." + id)));
            }
        }
    }

    void start() {
        for (Map<?, ?> b : boards) {
            Location at = new Location(world, num(b, "x"), num(b, "y"), num(b, "z"));
            world.setChunkForceLoaded(at.getBlockX() >> 4, at.getBlockZ() >> 4, true);
            List<ArmorStand> lines = new ArrayList<>();
            for (int i = 0; i < 7; i++) {
                lines.add(world.spawn(at.clone().add(0, -i * 0.3, 0), ArmorStand.class, a -> {
                    a.setMarker(true);
                    a.setVisible(false);
                    a.setGravity(false);
                    a.setInvulnerable(true);
                    a.setPersistent(false);
                    a.setCustomNameVisible(true);
                    a.customName(Component.empty());
                    a.addScoreboardTag("network-label");
                }));
            }
            boardLines.add(lines);
        }
        updateBoards();
        plugin.getServer().getScheduler().runTaskTimer(plugin, this::updateBoards, 100, 100);
        plugin.getLogger().info("Spire Quarter: " + seats.size() + " seats, " + zones.size() + " places to explore");
    }

    private static double num(Map<?, ?> m, String k) {
        return m.get(k) instanceof Number n ? n.doubleValue() : 0;
    }

    private static long cell(Map<?, ?> m, String a, String b, String c) {
        return Hub.cell((int) Math.floor(num(m, a)), (int) Math.floor(num(m, b)), (int) Math.floor(num(m, c)));
    }

    // ---- scores ----

    private void score(Player p, String game, double value, boolean lowerIsBetter) {
        String path = "scores." + game + "." + p.getUniqueId();
        double old = data.getDouble(path + ".v", Double.NaN);
        if (Double.isNaN(old) || (lowerIsBetter ? value < old : value > old)) {
            data.set(path + ".v", value);
            data.set(path + ".name", p.getName());
            save();
            p.sendMessage(Component.text("A new personal best!", NamedTextColor.GOLD, TextDecoration.BOLD));
            p.playSound(p.getLocation(), Sound.ENTITY_PLAYER_LEVELUP, 1f, 1.2f);
        }
    }

    private void save() {
        for (var e : explored.entrySet()) data.set("explored." + e.getKey(), new ArrayList<>(e.getValue()));
        try {
            data.save(file);
        } catch (IOException e) {
            plugin.getLogger().warning("Could not save activities: " + e.getMessage());
        }
    }

    private void updateBoards() {
        for (int b = 0; b < boards.size(); b++) {
            Map<?, ?> m = boards.get(b);
            String game = String.valueOf(m.get("game"));
            boolean time = game.equals("maze");
            List<String[]> rows = new ArrayList<>();
            var sec = data.getConfigurationSection("scores." + game);
            if (sec != null) {
                for (String id : sec.getKeys(false)) {
                    rows.add(new String[]{sec.getString(id + ".name", "?"), String.valueOf(sec.getDouble(id + ".v"))});
                }
            }
            rows.sort((x, y) -> time ? Double.compare(Double.parseDouble(x[1]), Double.parseDouble(y[1]))
                : Double.compare(Double.parseDouble(y[1]), Double.parseDouble(x[1])));
            List<ArmorStand> lines = boardLines.get(b);
            lines.get(0).customName(Component.text(String.valueOf(m.get("title")), NamedTextColor.GOLD, TextDecoration.BOLD));
            for (int i = 0; i < 5; i++) {
                Component c = Component.empty();
                if (i < rows.size()) {
                    double v = Double.parseDouble(rows.get(i)[1]);
                    String val = time ? String.format(java.util.Locale.ROOT, "%.1fs", v) : String.valueOf((int) v);
                    c = Component.text((i + 1) + ". " + rows.get(i)[0] + " - " + val, i == 0 ? NamedTextColor.YELLOW : NamedTextColor.WHITE);
                } else if (i == 0) {
                    c = Component.text("Be the first!", NamedTextColor.GRAY);
                }
                lines.get(i + 1).customName(c);
            }
        }
    }

    // ---- clicks and plates ----

    @EventHandler(priority = EventPriority.LOW)
    public void onInteract(PlayerInteractEvent e) {
        Block b = e.getClickedBlock();
        if (b == null || !b.getWorld().equals(world)) return;
        Player p = e.getPlayer();
        long c = Hub.cell(b.getX(), b.getY(), b.getZ());
        if (e.getAction() == Action.RIGHT_CLICK_BLOCK && e.getHand() == org.bukkit.inventory.EquipmentSlot.HAND) {
            if (seats.contains(c)) {
                e.setCancelled(true);
                sit(p, b);
            } else if (gives.containsKey(c)) {
                e.setCancelled(true);
                give(p, gives.get(c));
            }
        } else if (e.getAction() == Action.PHYSICAL) {
            if (c == mazeS) {
                if (!mazeStart.containsKey(p.getUniqueId())) p.sendMessage(Component.text("The clock is running! Find the centre.", NamedTextColor.GREEN));
                mazeStart.put(p.getUniqueId(), System.currentTimeMillis());
            } else if (c == mazeE) {
                Long t = mazeStart.remove(p.getUniqueId());
                if (t != null) {
                    double s = Math.round((System.currentTimeMillis() - t) / 100.0) / 10.0;
                    p.sendMessage(Component.text("You reached the centre in " + s + " seconds!", NamedTextColor.GOLD));
                    score(p, "maze", s, true);
                }
            } else if (launchers.containsKey(c)) {
                p.setVelocity(p.getLocation().getDirection().setY(0).multiply(0.5).setY(launchers.get(c)));
                p.playSound(p.getLocation(), Sound.BLOCK_SLIME_BLOCK_BREAK, 1f, 0.7f);
            } else if (c == ridePlate && rideAt != null) {
                ride(p);
            }
        }
    }

    private void sit(Player p, Block b) {
        if (p.isInsideVehicle()) return;
        ArmorStand seat = world.spawn(b.getLocation().add(0.5, 0.35, 0.5), ArmorStand.class, a -> {
            a.setMarker(true);
            a.setInvisible(true);
            a.setGravity(false);
            a.setInvulnerable(true);
            a.setPersistent(false);
            a.setSilent(true);
            a.addScoreboardTag("network-seat");
        });
        seat.addPassenger(p);
        sitting.put(p.getUniqueId(), seat.getUniqueId());
        p.sendActionBar(Component.text("Sneak to stand up", NamedTextColor.GRAY));
    }

    @EventHandler
    public void onDismount(EntityDismountEvent e) {
        if (e.getEntity() instanceof Player p && e.getDismounted().getScoreboardTags().contains("network-seat")) {
            sitting.remove(p.getUniqueId());
            Entity seat = e.getDismounted();
            Location up = seat.getLocation().add(0, 1, 0);
            up.setYaw(p.getLocation().getYaw());
            up.setPitch(p.getLocation().getPitch());
            plugin.getServer().getScheduler().runTask(plugin, () -> {
                seat.remove();
                if (p.isOnline()) p.teleport(up);
            });
        }
    }

    private void give(Player p, Map<?, ?> m) {
        Material mat = Material.matchMaterial(String.valueOf(m.get("item")));
        if (mat == null || p.getInventory().contains(mat)) {
            p.sendActionBar(Component.text("You already have one", NamedTextColor.GRAY));
            return;
        }
        ItemStack it = new ItemStack(mat);
        ItemMeta meta = it.getItemMeta();
        meta.displayName(Component.text(String.valueOf(m.get("name")), NamedTextColor.AQUA).decoration(TextDecoration.ITALIC, false));
        meta.setUnbreakable(true);
        if (mat == Material.BOW) meta.addEnchant(Enchantment.INFINITY, 1, true);
        it.setItemMeta(meta);
        p.getInventory().addItem(it);
        if (mat == Material.BOW && !p.getInventory().contains(Material.ARROW)) {
            p.getInventory().setItem(35, new ItemStack(Material.ARROW));
        }
        p.sendMessage(Component.text("You took a " + m.get("name") + ".", NamedTextColor.GREEN));
        p.playSound(p.getLocation(), Sound.ENTITY_ITEM_PICKUP, 1f, 1f);
    }

    private static boolean inZone(Location l, Map<?, ?> z) {
        return l.getX() >= num(z, "x1") && l.getX() <= num(z, "x2") + 1 && l.getZ() >= num(z, "z1") && l.getZ() <= num(z, "z2") + 1;
    }

    /** Take a lent item back, with its arrows, and end the round it was for. */
    private void takeBack(Player p, Material mat) {
        p.getInventory().remove(mat);
        if (mat == Material.BOW) {
            p.getInventory().remove(Material.ARROW);
            round.remove(p.getUniqueId());
        }
    }

    // ---- the railway ----

    private void ride(Player p) {
        long now = System.currentTimeMillis();
        Long last = rideCooldown.get(p.getUniqueId());
        if (p.isInsideVehicle() || (last != null && now - last < 3000)) return;
        rideCooldown.put(p.getUniqueId(), now);
        RideableMinecart cart = world.spawn(rideAt, RideableMinecart.class, m -> {
            m.addScoreboardTag("network-ride");
            m.setPersistent(false);
        });
        cart.addPassenger(p);
        cart.setVelocity(rideVel);
        p.sendActionBar(Component.text("All aboard! Sneak to get off", NamedTextColor.GOLD));
    }

    @EventHandler
    public void onExit(VehicleExitEvent e) {
        if (e.getVehicle().getScoreboardTags().contains("network-ride")) {
            Entity cart = e.getVehicle();
            plugin.getServer().getScheduler().runTask(plugin, cart::remove);
        }
    }

    @EventHandler
    public void onCartHit(VehicleDamageEvent e) {
        if (e.getVehicle().getScoreboardTags().contains("network-ride")) e.setCancelled(true);
    }

    @EventHandler
    public void onCartBreak(VehicleDestroyEvent e) {
        if (e.getVehicle().getScoreboardTags().contains("network-ride")) e.setCancelled(true);
    }

    // ---- archery ----

    /** Only arrows loosed from behind the firing line count: walking up to the target scores nothing. */
    @EventHandler
    public void onShoot(org.bukkit.event.entity.ProjectileLaunchEvent e) {
        if (!hasArchery || !(e.getEntity() instanceof Arrow a) || !(a.getShooter() instanceof Player p)) return;
        if (p.getLocation().getX() > firingLine) {
            a.addScoreboardTag("network-foul");
            p.sendActionBar(Component.text("Shoot from behind the fence, or it won't count", NamedTextColor.RED));
        }
    }

    @EventHandler
    public void onHit(ProjectileHitEvent e) {
        if (!(e.getEntity() instanceof Arrow a) || !hasArchery) return;
        plugin.getServer().getScheduler().runTaskLater(plugin, a::remove, 40);
        if (!(a.getShooter() instanceof Player p) || e.getHitBlock() == null) return;
        Block b = e.getHitBlock();
        if (b.getX() < ax1 || b.getX() > ax2 || b.getY() < ay1 || b.getY() > ay2 || b.getZ() < az1 || b.getZ() > az2) return;
        if (a.getScoreboardTags().contains("network-foul")) return;
        int pts = switch (b.getType()) {
            case GOLD_BLOCK -> 10;
            case RED_CONCRETE -> 5;
            case BLUE_CONCRETE -> 3;
            default -> 0;
        };
        int[] r = round.computeIfAbsent(p.getUniqueId(), k -> new int[2]);
        r[0]++;
        r[1] += pts;
        p.sendActionBar(Component.text("+" + pts + "   arrow " + r[0] + "/10   total " + r[1], pts >= 5 ? NamedTextColor.GOLD : NamedTextColor.WHITE));
        p.playSound(p.getLocation(), Sound.ENTITY_ARROW_HIT_PLAYER, 1f, pts >= 10 ? 1.6f : 1f);
        if (r[0] >= 10) {
            p.sendMessage(Component.text("Round over: " + r[1] + " points.", NamedTextColor.GOLD));
            score(p, "archery", r[1], false);
            takeBack(p, Material.BOW);
            p.sendMessage(Component.text("The bow goes back in the barrel. Take it again for another round.", NamedTextColor.GRAY));
        }
    }

    // ---- fishing ----

    @EventHandler
    public void onFish(PlayerFishEvent e) {
        if (e.getState() != PlayerFishEvent.State.CAUGHT_FISH || !e.getPlayer().getWorld().equals(world)) return;
        e.setExpToDrop(0);
        String name = e.getCaught() instanceof org.bukkit.entity.Item i ? i.getItemStack().getType().name().toLowerCase(java.util.Locale.ROOT).replace('_', ' ') : "something";
        if (e.getCaught() != null) e.getCaught().remove();
        Player p = e.getPlayer();
        String path = "scores.fishing." + p.getUniqueId();
        double n = data.getDouble(path + ".v", 0) + 1;
        data.set(path + ".v", n);
        data.set(path + ".name", p.getName());
        save();
        p.sendMessage(Component.text("You caught " + name + "! That makes " + (int) n + ".", NamedTextColor.AQUA));
    }

    // ---- exploring ----

    @EventHandler
    public void onMove(PlayerMoveEvent e) {
        Location to = e.getTo();
        if (to == null || (to.getBlockX() == e.getFrom().getBlockX() && to.getBlockZ() == e.getFrom().getBlockZ())) return;
        if (!to.getWorld().equals(world)) return;
        for (var lend : lent.entrySet()) {
            if (e.getPlayer().getInventory().contains(lend.getKey()) && !inZone(to, lend.getValue())) {
                takeBack(e.getPlayer(), lend.getKey());
                e.getPlayer().sendMessage(Component.text("You left the " + lend.getValue().get("name") + ", so your "
                    + lend.getKey().name().toLowerCase(java.util.Locale.ROOT).replace('_', ' ') + " stays there.", NamedTextColor.GRAY));
            }
        }
        for (Map<?, ?> z : zones) {
            if (to.getX() < num(z, "x1") || to.getX() > num(z, "x2") + 1 || to.getZ() < num(z, "z1") || to.getZ() > num(z, "z2") + 1) continue;
            String name = String.valueOf(z.get("name"));
            Set<String> seen = explored.computeIfAbsent(e.getPlayer().getUniqueId(), k -> new HashSet<>());
            if (seen.add(name)) {
                Player p = e.getPlayer();
                p.showTitle(net.kyori.adventure.title.Title.title(Component.text(name, NamedTextColor.GOLD),
                    Component.text("Discovered " + seen.size() + " of " + zones.size(), NamedTextColor.GRAY)));
                p.playSound(p.getLocation(), Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 1f, 1f);
                if (seen.size() == zones.size()) {
                    p.sendMessage(Component.text("You have found every place in the Spire Quarter!", NamedTextColor.GOLD, TextDecoration.BOLD));
                    p.playSound(p.getLocation(), Sound.UI_TOAST_CHALLENGE_COMPLETE, 1f, 1f);
                }
                save();
            }
            return;
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        UUID id = e.getPlayer().getUniqueId();
        UUID seat = sitting.remove(id);
        if (seat != null && world.getEntity(seat) != null) world.getEntity(seat).remove();
        Entity v = e.getPlayer().getVehicle();
        if (v != null && v.getScoreboardTags().contains("network-ride")) v.remove();
        mazeStart.remove(id);
        round.remove(id);
    }
}
