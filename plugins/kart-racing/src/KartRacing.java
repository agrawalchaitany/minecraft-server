package local.kartracing;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.sound.Sound;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.title.Title;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.EntityType;
import org.bukkit.entity.Player;
import org.bukkit.entity.Vehicle;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.FoodLevelChangeEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.vehicle.VehicleDamageEvent;
import org.bukkit.event.vehicle.VehicleDestroyEvent;
import org.bukkit.event.vehicle.VehicleEnterEvent;
import org.bukkit.event.vehicle.VehicleExitEvent;
import org.bukkit.event.weather.WeatherChangeEvent;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * Kart racing in ice boats. On first start an ice track is built around (0, 64, 0) in the main world.
 * Players who join wait on the infield; a race starts automatically, everyone is put in a boat on the grid,
 * lights count down, and the first to finish the laps wins. Then the next race starts by itself.
 */
public final class KartRacing extends JavaPlugin implements Listener {
    private static final int Y = 64;                  // track floor
    private static final int BUILD_VERSION = 1;
    private static final int TICK = 2;                // game ticks between updates
    private static final int PER_SECOND = 20 / TICK;
    private static final int MAX_RACERS = 12;        // the grid fits 6 rows of 2 on the start straight

    private enum State { WAITING, COUNTDOWN, GRID, RACING, RESULTS }

    private static final class Racer {
        final UUID id;
        final String name;
        final Track.Laps laps = new Track.Laps();
        Entity boat;
        double distance;
        long finishMillis = -1;

        Racer(Player p) { id = p.getUniqueId(); name = p.getName(); }
    }

    private final Track track = new Track(48, 18, 9);
    private final Map<UUID, Racer> racers = new LinkedHashMap<>();
    private final List<Racer> finishers = new ArrayList<>();
    private World world;
    private State state = State.WAITING;
    private int timer;
    private int laps;
    private int lobbySeconds;
    private long raceStart, firstFinish;

    @Override
    public void onEnable() {
        laps = intEnv("KART_LAPS", 3, 1, 20);
        lobbySeconds = intEnv("KART_LOBBY_SECONDS", 15, 3, 300);
        getServer().getPluginManager().registerEvents(this, this);
        // Worlds are ready one tick after plugins enable.
        getServer().getScheduler().runTask(this, () -> {
            world = getServer().getWorlds().get(0);
            File marker = new File(getDataFolder(), "track-built-v" + BUILD_VERSION);
            if (!marker.exists()) {
                buildTrack();
                try {
                    getDataFolder().mkdirs();
                    marker.createNewFile();
                } catch (IOException e) {
                    getLogger().warning("Could not record that the track was built: " + e.getMessage());
                }
            }
            world.setSpawnLocation(0, Y + 1, 0);
            world.getWorldBorder().setCenter(0.5, 0.5);
            world.getWorldBorder().setSize(track.length + 2 * track.radius + track.width + 40);
            world.setStorm(false);
            getServer().getScheduler().runTaskTimer(this, this::tick, 20, TICK);
            getLogger().info("Kart racing ready: " + laps + " laps on a " + Math.round(track.perimeter()) + "-block track");
        });
    }

    @Override
    public void onDisable() {
        for (Racer r : racers.values()) removeBoat(r);
    }

    private static int intEnv(String name, int def, int min, int max) {
        try {
            return Math.max(min, Math.min(max, Integer.parseInt(System.getenv().getOrDefault(name, String.valueOf(def)).trim())));
        } catch (NumberFormatException e) {
            return def;
        }
    }

    // ---- building ----

    private void buildTrack() {
        getLogger().info("Building the race track...");
        double h = track.length / 2, outer = track.radius + track.width / 2 + 3;
        int minX = (int) Math.floor(-h - outer), maxX = (int) Math.ceil(h + outer);
        int minZ = (int) Math.floor(-outer), maxZ = (int) Math.ceil(outer);
        double half = track.width / 2;
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                double cx = x + 0.5, cz = z + 0.5;
                double radial = track.radial(cx, cz);
                for (int y = Y + 1; y <= Y + 6; y++) set(x, y, z, Material.AIR);
                if (Math.abs(radial) <= half) {
                    set(x, Y, z, Material.PACKED_ICE);
                } else if (Math.abs(radial) <= half + 1) {
                    // Kerb wall, red and white in 3-block stripes, with a light every 12 blocks.
                    int stripe = (int) (track.progress(cx, cz) / 3);
                    Material wall = stripe % 4 == 0 && radial > 0 ? Material.SEA_LANTERN
                        : stripe % 2 == 0 ? Material.RED_CONCRETE : Material.WHITE_CONCRETE;
                    set(x, Y, z, Material.STONE_BRICKS);
                    set(x, Y + 1, z, wall);
                } else if (radial < 0) {
                    // Infield: grass with a quartz waiting area in the middle.
                    boolean pad = Math.abs(cx) <= 4 && Math.abs(cz) <= 4;
                    set(x, Y, z, pad ? Material.SMOOTH_QUARTZ : Material.GRASS_BLOCK);
                } else {
                    set(x, Y, z, Material.AIR);
                }
                if (Math.abs(radial) <= half + 1 || radial < 0) set(x, Y - 1, z, Material.STONE);
            }
        }
        // Start/finish arch at x = 0, chequered.
        int inner = (int) Math.floor(track.radius - half - 1), outerZ = (int) Math.ceil(track.radius + half);
        for (int y = Y + 1; y <= Y + 5; y++) {
            set(0, y, inner, (y % 2 == 0) ? Material.BLACK_CONCRETE : Material.WHITE_CONCRETE);
            set(0, y, outerZ, (y % 2 == 0) ? Material.WHITE_CONCRETE : Material.BLACK_CONCRETE);
        }
        for (int z = inner; z <= outerZ; z++) set(0, Y + 6, z, (z % 2 == 0) ? Material.BLACK_CONCRETE : Material.WHITE_CONCRETE);
        getLogger().info("Race track built");
    }

    private void set(int x, int y, int z, Material m) {
        if (world.getBlockAt(x, y, z).getType() != m) world.getBlockAt(x, y, z).setType(m, false);
    }

    /** Barrier gate across the track just past the start line, holding the grid until the lights go out. */
    private void gate(boolean closed) {
        double half = track.width / 2;
        for (int z = (int) Math.floor(track.radius - half); z <= (int) Math.ceil(track.radius + half) - 1; z++) {
            for (int y = Y + 1; y <= Y + 2; y++) set(1, y, z, closed ? Material.BARRIER : Material.AIR);
        }
    }

    // ---- race loop ----

    private List<Player> players() {
        return world == null ? List.of() : new ArrayList<>(world.getPlayers());
    }

    private int clock;

    private void tick() {
        if (++clock % (30 * PER_SECOND) == 1) world.setTime(6000);   // always midday
        List<Player> online = players();
        switch (state) {
            case WAITING -> {
                if (!online.isEmpty()) {
                    state = State.COUNTDOWN;
                    timer = lobbySeconds * PER_SECOND;
                }
            }
            case COUNTDOWN -> {
                if (online.isEmpty()) {
                    state = State.WAITING;
                    return;
                }
                if (timer % PER_SECOND == 0) {
                    int s = timer / PER_SECOND;
                    for (Player p : online) {
                        p.sendActionBar(Component.text("Next race starts in " + s + "s  -  " + online.size()
                            + (online.size() == 1 ? " racer (time trial)" : " racers"), NamedTextColor.YELLOW));
                    }
                }
                if (--timer <= 0) startGrid(online);
            }
            case GRID -> {
                if (timer % PER_SECOND == 0) {
                    int s = timer / PER_SECOND;
                    for (Racer r : racers.values()) {
                        Player p = getServer().getPlayer(r.id);
                        if (p == null) continue;
                        p.showTitle(Title.title(Component.text(String.valueOf(s), NamedTextColor.RED, TextDecoration.BOLD),
                            Component.text("Get ready", NamedTextColor.GRAY)));
                        p.playSound(Sound.sound(Key.key("block.note_block.bass"), Sound.Source.MASTER, 1f, 1f));
                    }
                }
                if (--timer <= 0) go();
            }
            case RACING -> raceTick();
            case RESULTS -> {
                if (--timer <= 0) state = State.WAITING;
            }
        }
    }

    private void startGrid(List<Player> online) {
        racers.clear();
        finishers.clear();
        gate(true);
        int slot = 0;
        for (Player p : online) {
            if (slot >= MAX_RACERS) {
                p.sendMessage(Component.text("The grid is full; you're in the next race.", NamedTextColor.YELLOW));
                continue;
            }
            Racer r = new Racer(p);
            racers.put(r.id, r);
            // Two lanes, rows 4 blocks apart, behind the line (driving towards +x).
            int row = slot / 2, lane = slot % 2;
            double x = -2.5 - 4 * row, z = track.radius + (lane == 0 ? -2 : 2);
            Location at = new Location(world, x, Y + 1, z, -90, 0);
            putInBoat(p, r, at);
            slot++;
        }
        state = State.GRID;
        timer = 3 * PER_SECOND;
    }

    private void go() {
        gate(false);
        raceStart = System.currentTimeMillis();
        firstFinish = 0;
        state = State.RACING;
        for (Racer r : racers.values()) {
            Player p = getServer().getPlayer(r.id);
            if (p == null) continue;
            p.showTitle(Title.title(Component.text("GO!", NamedTextColor.GREEN, TextDecoration.BOLD),
                Component.text(laps + (laps == 1 ? " lap" : " laps"), NamedTextColor.GRAY)));
            p.playSound(Sound.sound(Key.key("block.note_block.pling"), Sound.Source.MASTER, 1f, 2f));
        }
    }

    private void raceTick() {
        long now = System.currentTimeMillis();
        double perimeter = track.perimeter();
        int active = 0;
        for (Racer r : racers.values()) {
            if (r.finishMillis >= 0) continue;
            Player p = getServer().getPlayer(r.id);
            if (p == null || !p.getWorld().equals(world)) continue;
            active++;
            Location loc = p.getLocation();
            // Fell off, or lost the boat: back on track at the start of the current quarter.
            if (loc.getY() < Y - 4 || r.boat == null || !r.boat.isValid() || !r.boat.getPassengers().contains(p)) {
                double s = track.startLine() + r.laps.lastSector * perimeter / 4 + 2;
                double[] pt = track.point(s);
                putInBoat(p, r, new Location(world, pt[0], Y + 1, pt[1], (float) pt[2], 0));
                continue;
            }
            boolean crossed = r.laps.update(track.sector(loc.getX(), loc.getZ()));
            r.distance = r.laps.distance(track.lapProgress(loc.getX(), loc.getZ()), perimeter);
            if (crossed && r.laps.crossings > laps) {
                finish(r, p, now);
                continue;
            }
            if (crossed && r.laps.crossings > 1) {
                p.playSound(Sound.sound(Key.key("entity.experience_orb.pickup"), Sound.Source.MASTER, 1f, 1f));
                if (r.laps.crossings == laps) p.showTitle(Title.title(Component.empty(),
                    Component.text("Final lap!", NamedTextColor.GOLD)));
            }
        }
        // Positions and the lap/time read-out.
        List<Racer> order = standings();
        for (int i = 0; i < order.size(); i++) {
            Racer r = order.get(i);
            Player p = getServer().getPlayer(r.id);
            if (p == null || r.finishMillis >= 0) continue;
            int lap = Math.max(1, Math.min(laps, r.laps.crossings));
            p.sendActionBar(Component.text("Lap " + lap + "/" + laps + "   P" + (i + 1) + "/" + order.size()
                + "   " + time(now - raceStart), NamedTextColor.AQUA));
        }
        boolean timeUp = now - raceStart > 6 * 60_000L || (firstFinish > 0 && now - firstFinish > 45_000L);
        if (active == 0 || timeUp) endRace();
    }

    private List<Racer> standings() {
        List<Racer> order = new ArrayList<>(finishers);
        List<Racer> running = new ArrayList<>();
        for (Racer r : racers.values()) if (r.finishMillis < 0) running.add(r);
        running.sort(Comparator.comparingDouble((Racer r) -> r.distance).reversed());
        order.addAll(running);
        return order;
    }

    private void finish(Racer r, Player p, long now) {
        r.finishMillis = now - raceStart;
        finishers.add(r);
        if (firstFinish == 0) firstFinish = now;
        removeBoat(r);
        toInfield(p);
        int place = finishers.size();
        p.showTitle(Title.title(Component.text(ordinal(place) + " place!", NamedTextColor.GOLD, TextDecoration.BOLD),
            Component.text(time(r.finishMillis), NamedTextColor.WHITE)));
        p.playSound(Sound.sound(Key.key("ui.toast.challenge_complete"), Sound.Source.MASTER, 1f, 1f));
        broadcast(Component.text(r.name + " finished " + ordinal(place) + " in " + time(r.finishMillis), NamedTextColor.GOLD));
    }

    private void endRace() {
        List<Racer> order = standings();
        broadcast(Component.text("---- Race results ----", NamedTextColor.YELLOW, TextDecoration.BOLD));
        for (int i = 0; i < order.size(); i++) {
            Racer r = order.get(i);
            broadcast(Component.text((i + 1) + ". " + r.name + "  " + (r.finishMillis >= 0 ? time(r.finishMillis) : "did not finish"),
                i == 0 && r.finishMillis >= 0 ? NamedTextColor.GOLD : NamedTextColor.WHITE));
        }
        for (Racer r : racers.values()) {
            removeBoat(r);
            Player p = getServer().getPlayer(r.id);
            if (p != null && p.getWorld().equals(world)) toInfield(p);
        }
        racers.clear();
        gate(false);
        state = State.RESULTS;
        timer = 8 * PER_SECOND;
    }

    // ---- boats and players ----

    private static EntityType boatType() {
        try {
            return EntityType.valueOf("OAK_BOAT");      // 1.21.2+
        } catch (IllegalArgumentException e) {
            return EntityType.valueOf("BOAT");
        }
    }

    private void putInBoat(Player p, Racer r, Location at) {
        removeBoat(r);
        p.teleport(at);
        Entity boat = world.spawnEntity(at, boatType());
        boat.setPersistent(false);
        r.boat = boat;              // before boarding, so onEnter recognises the racer's own boat
        boat.addPassenger(p);
    }

    private void removeBoat(Racer r) {
        if (r.boat == null) return;
        Entity b = r.boat;
        r.boat = null;
        b.eject();
        b.remove();
    }

    private Location infield() {
        return new Location(world, 0.5, Y + 1, 0.5, -90, 0);
    }

    private void toInfield(Player p) {
        p.teleport(infield());
        p.setFallDistance(0);
    }

    private boolean racing(Player p) {
        Racer r = racers.get(p.getUniqueId());
        return r != null && r.finishMillis < 0 && (state == State.GRID || state == State.RACING);
    }

    private void broadcast(Component c) {
        for (Player p : players()) p.sendMessage(c);
        getServer().getConsoleSender().sendMessage(c);
    }

    private static String time(long ms) {
        return String.format("%d:%02d.%d", ms / 60000, (ms / 1000) % 60, (ms / 100) % 10);
    }

    private static String ordinal(int n) {
        int t = n % 100;
        String suffix = t >= 11 && t <= 13 ? "th" : switch (n % 10) { case 1 -> "st"; case 2 -> "nd"; case 3 -> "rd"; default -> "th"; };
        return n + suffix;
    }

    // ---- commands ----

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        String sub = args.length > 0 ? args[0].toLowerCase(java.util.Locale.ROOT) : "";
        if (!sub.isEmpty() && !sender.hasPermission("kartracing.admin")) {
            sender.sendMessage(Component.text("Only operators can do that", NamedTextColor.RED));
            return true;
        }
        switch (sub) {
            case "start" -> {
                if (state == State.WAITING || state == State.COUNTDOWN) timer = 1;
                if (state == State.WAITING && !players().isEmpty()) { state = State.COUNTDOWN; timer = 1; }
                sender.sendMessage("Starting the race now");
            }
            case "stop" -> {
                if (state == State.GRID || state == State.RACING) endRace();
                sender.sendMessage("Race stopped");
            }
            case "rebuild" -> {
                if (state == State.GRID || state == State.RACING) endRace();
                buildTrack();
                sender.sendMessage("Track rebuilt");
            }
            default -> sender.sendMessage(Component.text("Race: " + state.name().toLowerCase(java.util.Locale.ROOT)
                + ", " + laps + " laps. A race starts by itself when players are here. Ops: /race start | stop | rebuild",
                NamedTextColor.AQUA));
        }
        return true;
    }

    // ---- world rules ----

    @EventHandler
    public void onJoin(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        getServer().getScheduler().runTask(this, () -> {
            if (world == null || !p.isOnline()) return;
            toInfield(p);
            p.getInventory().clear();
            p.setFoodLevel(20);
            if (!p.hasPermission("kartracing.admin")) p.setGameMode(GameMode.ADVENTURE);
            p.sendMessage(Component.text("Welcome to Kart Racing! ", NamedTextColor.AQUA, TextDecoration.BOLD)
                .append(Component.text(state == State.RACING || state == State.GRID
                    ? "A race is running; you're in the next one."
                    : "Races start by themselves: wait on the infield. Steer with WASD. /lobby to leave.", NamedTextColor.GRAY)));
        });
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        Racer r = racers.remove(e.getPlayer().getUniqueId());
        if (r != null) removeBoat(r);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onExit(VehicleExitEvent e) {
        if (e.getExited() instanceof Player p && racing(p)) {
            Racer r = racers.get(p.getUniqueId());
            if (r != null && e.getVehicle().equals(r.boat)) e.setCancelled(true);
        }
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onEnter(VehicleEnterEvent e) {
        if (!(e.getEntered() instanceof Player p)) return;
        Racer r = racers.get(p.getUniqueId());
        if (r == null || !e.getVehicle().equals(r.boat)) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onVehicleDamage(VehicleDamageEvent e) { e.setCancelled(true); }

    @EventHandler(priority = EventPriority.HIGH)
    public void onVehicleDestroy(VehicleDestroyEvent e) {
        Vehicle v = e.getVehicle();
        for (Racer r : racers.values()) if (v.equals(r.boat)) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDamage(EntityDamageEvent e) {
        if (!(e.getEntity() instanceof Player p)) return;
        e.setCancelled(true);
        if (e.getCause() == EntityDamageEvent.DamageCause.VOID && !racing(p)) toInfield(p);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onHunger(FoodLevelChangeEvent e) { e.setCancelled(true); }

    @EventHandler(priority = EventPriority.HIGH)
    public void onBreak(BlockBreakEvent e) { if (!e.getPlayer().hasPermission("kartracing.admin")) e.setCancelled(true); }

    @EventHandler(priority = EventPriority.HIGH)
    public void onPlace(BlockPlaceEvent e) { if (!e.getPlayer().hasPermission("kartracing.admin")) e.setCancelled(true); }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDrop(PlayerDropItemEvent e) { if (!e.getPlayer().hasPermission("kartracing.admin")) e.setCancelled(true); }

    @EventHandler
    public void onWeather(WeatherChangeEvent e) { if (e.toWeatherState()) e.setCancelled(true); }
}
