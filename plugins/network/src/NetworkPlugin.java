package local.network;

import io.papermc.paper.event.player.AsyncChatEvent;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.File;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.World;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.ArmorStand;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.FoodLevelChangeEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerMoveEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerSwapHandItemsEvent;
import org.bukkit.event.weather.WeatherChangeEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * One plugin for every server behind the proxy; NETWORK_ROLE picks what it does:
 *   lobby  - game menu (compass + /menu) showing which game servers are on, and a protected lobby world
 *   game   - /lobby and /hub, and /lobbyall to move everyone out before the server is switched off
 *   limbo  - the login waiting room: players are frozen, hidden from each other and cannot chat
 */
public final class NetworkPlugin extends JavaPlugin implements Listener {
    private enum Role { LOBBY, GAME, LIMBO }

    private record Game(String id, String name, Material icon, int slot, List<String> description, String host, int port,
                        List<String> instances) {}

    /** A lobby server (LOBBIES in .env, in order of preference): its id is also its proxy name and hostname. */
    private record Lobby(String id, String name, Material icon) {}

    private record Status(boolean online, int players) {}

    private static final String CHANNEL = "BungeeCord";
    private static final Pattern PLAYERS = Pattern.compile("\"players\"\\s*:\\s*\\{[^}]*?\"online\"\\s*:\\s*(\\d+)");

    private Role role;
    private NamespacedKey menuKey;
    private final Map<String, Game> games = new LinkedHashMap<>();
    private final Map<String, Status> status = new ConcurrentHashMap<>();
    private ScheduledExecutorService pinger;
    private int menuSize = 27;
    private final List<Lobby> lobbies = new ArrayList<>();
    private String selfId = "";
    private SpawnLobby spawnLobby;
    private final Map<java.util.UUID, String> npcGame = new ConcurrentHashMap<>();
    private final Map<String, List<ArmorStand>> npcLabels = new LinkedHashMap<>();

    // Lobby: see Hub for the layout. Bump HUB_VERSION to rebuild it on the next start.
    private static final int HUB_Y = Hub.Y, HUB_VERSION = 41;
    private static final Material[] PAD_COLORS = {
        Material.LIME_CONCRETE, Material.RED_CONCRETE, Material.LIGHT_BLUE_CONCRETE, Material.ORANGE_CONCRETE,
        Material.YELLOW_CONCRETE, Material.PURPLE_CONCRETE, Material.MAGENTA_CONCRETE, Material.CYAN_CONCRETE,
        Material.PINK_CONCRETE, Material.BLUE_CONCRETE, Material.GREEN_CONCRETE, Material.WHITE_CONCRETE};
    private World hub;
    private Hub builder;
    private final Map<Long, String> pads = new ConcurrentHashMap<>();
    private final Map<String, ArmorStand> statusLabels = new LinkedHashMap<>();
    private final Map<java.util.UUID, Long> padCooldown = new ConcurrentHashMap<>();
    private int refreshes;

    // Parkour: plates by block position, runs in progress, best times.
    private final Map<Long, Integer> plates = new java.util.HashMap<>();
    private List<Hub.Step> course = List.of();
    private record Run(long start, int checkpoint) {}
    private final Map<java.util.UUID, Run> runs = new ConcurrentHashMap<>();
    private final Map<java.util.UUID, Long> bestTime = new java.util.HashMap<>();
    private final Map<java.util.UUID, String> bestName = new java.util.HashMap<>();
    private final List<ArmorStand> parkourBoard = new ArrayList<>();
    /** Last time each player was seen on the start plate; standing on it keeps it pressed every tick. */
    private final Map<java.util.UUID, Long> onStartPlate = new ConcurrentHashMap<>();

    /** Marks our menu inventory so clicks in it are recognised. */
    private static final class Menu implements InventoryHolder {
        private Inventory inventory;
        private String game;          // set for a game's instance menu
        @Override public Inventory getInventory() { return inventory; }
    }

    @Override
    public void onEnable() {
        String r = System.getenv().getOrDefault("NETWORK_ROLE", "game").trim().toUpperCase(java.util.Locale.ROOT);
        try {
            role = Role.valueOf(r);
        } catch (IllegalArgumentException e) {
            getLogger().warning("Unknown NETWORK_ROLE '" + r + "' (use lobby, game or limbo); acting as a game server");
            role = Role.GAME;
        }
        menuKey = new NamespacedKey(this, "menu");
        getServer().getMessenger().registerOutgoingPluginChannel(this, CHANNEL);
        getServer().getPluginManager().registerEvents(this, this);

        selfId = System.getenv().getOrDefault("NETWORK_SERVER_ID", role == Role.LOBBY ? "lobby" : "").trim();
        for (String part : System.getenv().getOrDefault("LOBBIES", "lobby").split(",")) {
            String id = part.trim();
            if (id.isEmpty()) continue;
            String name = id.equals("lobby") ? "Sky Island Lobby" : id.equals("town") ? "Town Lobby"
                : Character.toUpperCase(id.charAt(0)) + id.substring(1) + " Lobby";
            lobbies.add(new Lobby(id, name, id.equals("town") ? Material.LANTERN : id.equals("lobby") ? Material.FEATHER : Material.BEACON));
        }
        if (role == Role.LOBBY) loadGames();
        pinger = Executors.newSingleThreadScheduledExecutor(t -> {
            Thread th = new Thread(t, "network-status");
            th.setDaemon(true);
            return th;
        });
        pinger.scheduleWithFixedDelay(this::pingAll, 0, 3, TimeUnit.SECONDS);
        if (role == Role.LOBBY) {
            // Worlds are ready one tick after plugins enable.
            getServer().getScheduler().runTask(this, this::setupHub);
        } else if (role == Role.GAME) {
            File dir = new File(System.getenv().getOrDefault("NETWORK_SPAWN_DIR", "/config/network/spawn"));
            if (new File(dir, "layout.json").isFile()) {
                getServer().getScheduler().runTask(this, () -> {
                    World w = getServer().getWorlds().get(0);
                    spawnLobby = new SpawnLobby(this, w, dir);
                    if (!spawnLobby.ready()) { spawnLobby = null; return; }
                    getServer().getPluginManager().registerEvents(spawnLobby, this);
                    spawnLobby.start();
                });
            }
        }
        getLogger().info("Running as the " + role.name().toLowerCase(java.util.Locale.ROOT) + " server"
            + (role == Role.LOBBY ? " with " + games.size() + " games in the menu" : ""));
    }

    @Override
    public void onDisable() {
        if (pinger != null) pinger.shutdownNow();
    }

    // ---- games.yml ----

    private void loadGames() {
        File file = new File(System.getenv().getOrDefault("NETWORK_GAMES_FILE", "/config/network/games.yml"));
        if (!file.isFile()) {
            getLogger().warning(file + " not found; the game menu will be empty");
            return;
        }
        ConfigurationSection section = YamlConfiguration.loadConfiguration(file).getConfigurationSection("games");
        if (section == null) {
            getLogger().warning(file + " has no 'games:' section; the game menu will be empty");
            return;
        }
        Set<Integer> used = new HashSet<>();
        int[] defaultSlots = {10, 11, 12, 13, 14, 15, 16, 19, 20, 21, 22, 23, 24, 25, 28, 29, 30, 31, 32, 33, 34};
        int next = 0, maxSlot = 0;
        for (String id : section.getKeys(false)) {
            ConfigurationSection g = section.getConfigurationSection(id);
            if (g == null) continue;
            Material icon = Material.matchMaterial(g.getString("icon", "GRASS_BLOCK"));
            if (icon == null || !icon.isItem()) {
                getLogger().warning("games.yml: " + id + " has an unknown icon '" + g.getString("icon") + "'; using a paper icon");
                icon = Material.PAPER;
            }
            int slot = g.getInt("slot", -1);
            if (slot < 0 || slot >= 54 || used.contains(slot)) {
                while (next < defaultSlots.length && used.contains(defaultSlots[next])) next++;
                if (next >= defaultSlots.length) {
                    getLogger().warning("games.yml: no room left in the menu for " + id);
                    continue;
                }
                slot = defaultSlots[next];
            }
            used.add(slot);
            maxSlot = Math.max(maxSlot, slot);
            String address = g.getString("address", id + ":25565");
            int colon = address.lastIndexOf(':');
            String host = colon > 0 ? address.substring(0, colon) : address;
            int port = colon > 0 ? Integer.parseInt(address.substring(colon + 1)) : 25565;
            List<String> inst = g.contains("instances") ? g.getStringList("instances") : List.of();
            games.put(id, new Game(id, g.getString("name", id), icon, slot, g.getStringList("description"), host, port, inst));
        }
        menuSize = Math.max(36, Math.min(54, (maxSlot / 9 + 3) * 9));     // the bottom row lists the lobbies
    }

    // ---- server status (server-list ping straight to each game server) ----

    private void pingAll() {
        for (Game g : games.values()) {
            status.put(g.id(), ping(g.host(), g.port()));
            for (String i : g.instances()) if (!i.equals(g.id())) status.put(i, ping(i, 25565));
        }
        for (Lobby l : lobbies) status.put("lobby:" + l.id(), l.id().equals(selfId) ? new Status(true, getServer().getOnlinePlayers().size()) : ping(l.id(), 25565));
        if (isEnabled()) {
            try {
                getServer().getScheduler().runTask(this, this::refreshOpenMenus);
            } catch (Exception ignored) {
                // The server is shutting down.
            }
        }
    }

    private static Status ping(String host, int port) {
        try (Socket s = new Socket()) {
            s.connect(new InetSocketAddress(host, port), 1500);
            s.setSoTimeout(1500);
            DataOutputStream out = new DataOutputStream(s.getOutputStream());
            DataInputStream in = new DataInputStream(s.getInputStream());
            ByteArrayOutputStream hs = new ByteArrayOutputStream();
            DataOutputStream h = new DataOutputStream(hs);
            writeVarInt(h, 0x00);
            writeVarInt(h, -1);
            byte[] hb = host.getBytes(StandardCharsets.UTF_8);
            writeVarInt(h, hb.length);
            h.write(hb);
            h.writeShort(port);
            writeVarInt(h, 1);
            writeVarInt(out, hs.size());
            out.write(hs.toByteArray());
            writeVarInt(out, 1);
            writeVarInt(out, 0x00);
            out.flush();
            readVarInt(in);
            if (readVarInt(in) != 0x00) return new Status(false, 0);
            int len = readVarInt(in);
            if (len < 0 || len > 1 << 20) return new Status(false, 0);
            byte[] json = new byte[len];
            in.readFully(json);
            Matcher m = PLAYERS.matcher(new String(json, StandardCharsets.UTF_8));
            return new Status(true, m.find() ? Integer.parseInt(m.group(1)) : 0);
        } catch (IOException | RuntimeException e) {
            return new Status(false, 0);
        }
    }

    private static void writeVarInt(DataOutputStream out, int value) throws IOException {
        while ((value & ~0x7F) != 0) {
            out.writeByte((value & 0x7F) | 0x80);
            value >>>= 7;
        }
        out.writeByte(value);
    }

    private static int readVarInt(DataInputStream in) throws IOException {
        int value = 0, shift = 0;
        byte b;
        do {
            b = in.readByte();
            value |= (b & 0x7F) << shift;
            shift += 7;
            if (shift > 35) throw new IOException("VarInt too big");
        } while ((b & 0x80) != 0);
        return value;
    }

    // ---- menu ----

    /** The lobby to send players to: the first one in LOBBIES that is on (and not this server). */
    private String lobbyTarget() {
        for (Lobby l : lobbies) {
            if (l.id().equals(selfId)) continue;
            Status s = status.get("lobby:" + l.id());
            if (s != null && s.online()) return l.id();
        }
        for (Lobby l : lobbies) if (!l.id().equals(selfId)) return l.id();
        return "lobby";
    }

    private int lobbySlot(int i) { return menuSize - 9 + 1 + i * 2; }

    /** Survival #1, #2...: a second menu for games that list "instances" in games.yml. */
    private void openInstances(Player p, Game g) {
        Menu holder = new Menu();
        holder.game = g.id();
        Inventory inv = getServer().createInventory(holder, 36, Component.text("Choose server: " + g.name()));
        holder.inventory = inv;
        renderInstances(inv, g);
        p.openInventory(inv);
    }

    private void renderInstances(Inventory inv, Game g) {
        inv.clear();
        for (int i = 0; i < g.instances().size(); i++) {
            String id = g.instances().get(i);
            Status s = status.getOrDefault(id, new Status(false, 0));
            ItemStack item = new ItemStack(g.icon());
            ItemMeta meta = item.getItemMeta();
            meta.displayName(plain(g.name() + " #" + (i + 1), s.online() ? NamedTextColor.GREEN : NamedTextColor.RED).decorate(TextDecoration.BOLD));
            meta.lore(List.of(s.online() ? plain("● " + s.players() + " currently playing", NamedTextColor.GREEN) : plain("● Switched off", NamedTextColor.RED),
                plain(s.online() ? "Click to connect" : "Ask the server owner to switch it on", NamedTextColor.GRAY)));
            item.setItemMeta(meta);
            inv.setItem(10 + i, item);
        }
        ItemStack back = new ItemStack(Material.ARROW);
        ItemMeta bm = back.getItemMeta();
        bm.displayName(plain("Back", NamedTextColor.YELLOW));
        back.setItemMeta(bm);
        inv.setItem(35, back);
    }

    private void openMenu(Player p) {
        Menu holder = new Menu();
        Inventory inv = getServer().createInventory(holder, menuSize, Component.text("Choose a game"));
        holder.inventory = inv;
        render(inv);
        p.openInventory(inv);
    }

    private void render(Inventory inv) {
        inv.clear();
        for (Game g : games.values()) {
            Status s = status.getOrDefault(g.id(), new Status(false, 0));
            ItemStack item = new ItemStack(g.icon());
            ItemMeta meta = item.getItemMeta();
            meta.displayName(plain(g.name(), s.online() ? NamedTextColor.GREEN : NamedTextColor.RED).decorate(TextDecoration.BOLD));
            List<Component> lore = new ArrayList<>();
            for (String line : g.description()) lore.add(plain(line, NamedTextColor.GRAY));
            lore.add(Component.empty());
            if (s.online()) {
                lore.add(plain("● Online - " + s.players() + (s.players() == 1 ? " player" : " players"), NamedTextColor.GREEN));
                lore.add(plain("Click to play", NamedTextColor.YELLOW));
            } else {
                lore.add(plain("● Switched off", NamedTextColor.RED));
                lore.add(plain("Ask the server owner to switch it on", NamedTextColor.DARK_GRAY));
            }
            meta.lore(lore);
            item.setItemMeta(meta);
            inv.setItem(g.slot(), item);
        }
        for (int i = 0; i < lobbies.size() && i < 4; i++) {
            Lobby l = lobbies.get(i);
            Status s = status.getOrDefault("lobby:" + l.id(), new Status(false, 0));
            boolean here = l.id().equals(selfId);
            ItemStack item = new ItemStack(l.icon());
            ItemMeta meta = item.getItemMeta();
            meta.displayName(plain(l.name(), here ? NamedTextColor.AQUA : s.online() ? NamedTextColor.GREEN : NamedTextColor.RED).decorate(TextDecoration.BOLD));
            meta.lore(List.of(here ? plain("● You are here", NamedTextColor.AQUA)
                    : s.online() ? plain("● On - " + s.players() + " here", NamedTextColor.GREEN) : plain("● Switched off", NamedTextColor.RED),
                plain(here ? "" : s.online() ? "Click to go there" : "", NamedTextColor.GRAY)));
            item.setItemMeta(meta);
            inv.setItem(lobbySlot(i), item);
        }
    }

    private void refreshOpenMenus() {
        updateLabels();
        if (role == Role.LOBBY && hub != null && builder != null && refreshes++ % 10 == 0) hub.setTime(builder.time());
        for (Player p : getServer().getOnlinePlayers()) {
            Inventory top = p.getOpenInventory().getTopInventory();
            if (top.getHolder() instanceof Menu m) {
                if (m.game != null && games.containsKey(m.game)) renderInstances(top, games.get(m.game));
                else render(top);
            }
        }
        if (role == Role.LOBBY) {
            updateNpcLabels();
            for (Player p : getServer().getOnlinePlayers()) sidebar(p);
        }
    }

    private static Component plain(String text, NamedTextColor color) {
        return Component.text(text, color).decoration(TextDecoration.ITALIC, false);
    }

    private ItemStack menuItem() {
        ItemStack item = new ItemStack(Material.COMPASS);
        ItemMeta meta = item.getItemMeta();
        meta.displayName(plain("Game Menu", NamedTextColor.AQUA).decorate(TextDecoration.BOLD));
        meta.lore(List.of(plain("Right-click to choose a game", NamedTextColor.GRAY)));
        meta.getPersistentDataContainer().set(menuKey, PersistentDataType.BYTE, (byte) 1);
        item.setItemMeta(meta);
        return item;
    }

    private boolean isMenuItem(ItemStack item) {
        if (item == null || !item.hasItemMeta()) return false;
        return item.getItemMeta().getPersistentDataContainer().has(menuKey, PersistentDataType.BYTE);
    }

    // ---- moving players between servers (via the proxy's BungeeCord channel) ----

    private void send(Player p, String server) {
        try {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            DataOutputStream out = new DataOutputStream(b);
            out.writeUTF("Connect");
            out.writeUTF(server);
            p.sendPluginMessage(this, CHANNEL, b.toByteArray());
        } catch (IOException e) {
            p.sendMessage(Component.text("Could not reach the proxy: " + e.getMessage(), NamedTextColor.RED));
        }
    }

    private void join(Player p, Game g) {
        if (!g.instances().isEmpty()) {
            openInstances(p, g);
            return;
        }
        connect(p, g, g.id(), g.name());
    }

    private void connect(Player p, Game g, String server, String label) {
        if (runs.containsKey(p.getUniqueId())) endRun(p);
        Status s = status.get(server);
        if (s == null || !s.online()) {
            p.sendMessage(Component.text(label + " is switched off right now. Ask the server owner to switch it on.", NamedTextColor.RED));
            return;
        }
        p.closeInventory();
        p.sendMessage(Component.text("Sending you to " + label + "...", NamedTextColor.GREEN));
        send(p, server);
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        switch (command.getName().toLowerCase(java.util.Locale.ROOT)) {
            case "lobby" -> {
                if (!(sender instanceof Player p)) {
                    sender.sendMessage("Only players can use /lobby; use /lobbyall to move everyone");
                } else if (role == Role.LOBBY) {
                    p.teleport(spawn(p));
                } else {
                    send(p, lobbyTarget());
                }
                return true;
            }
            case "spawn" -> {
                if (sender instanceof Player p) {
                    if (spawnLobby != null) p.teleport(spawnLobby.spawn());
                    else p.teleport(spawn(p));
                }
                return true;
            }
            case "links" -> {
                sender.sendMessage(Component.text("Our community:", NamedTextColor.GOLD, TextDecoration.BOLD));
                for (String k : List.of("DISCORD", "WEBSITE", "STORE")) {
                    String v = System.getenv().getOrDefault("NETWORK_" + k, "");
                    if (!v.isBlank()) sender.sendMessage(Component.text(" " + k.charAt(0) + k.substring(1).toLowerCase() + ": " + v, NamedTextColor.YELLOW));
                }
                return true;
            }
            case "menu" -> {
                if (!(sender instanceof Player p)) return true;
                if (role == Role.LOBBY) openMenu(p);
                else send(p, lobbyTarget());
                return true;
            }
            case "lobbyall" -> {
                int n = 0;
                for (Player p : getServer().getOnlinePlayers()) {
                    p.sendMessage(Component.text("This server is switching off; taking you back to the lobby.", NamedTextColor.YELLOW));
                    send(p, lobbyTarget());
                    n++;
                }
                sender.sendMessage("Sent " + n + " player(s) to the lobby");
                return true;
            }
            default -> {
                return false;
            }
        }
    }

    // ---- lobby hub ----

    private static long key(int x, int z) { return ((long) x << 32) ^ (z & 0xffffffffL); }

    private static long key3(int x, int y, int z) { return key(x, z) * 31 + y; }

    private void setupHub() {
        hub = getServer().getWorlds().get(0);
        builder = new Hub(hub, new File(System.getenv().getOrDefault("NETWORK_LOBBY_DIR", "/config/network/lobby")));
        if (!builder.loaded) {
            getLogger().warning("No lobby island found (layout.json missing in NETWORK_LOBBY_DIR); the lobby stays empty");
            return;
        }
        File marker = new File(getDataFolder(), "hub-built-v" + HUB_VERSION + "-" + builder.version());
        if (!marker.exists()) {
            builder.build(getLogger());
            try {
                getDataFolder().mkdirs();
                marker.createNewFile();
            } catch (IOException e) {
                getLogger().warning("Could not record that the lobby was built: " + e.getMessage());
            }
        }
        // Only the arrival area stays loaded (portals, spawn, welcome board, parkour board). Floating labels are
        // not saved with the world: each one is spawned whenever its chunk loads, so no chunk has to be held in
        // memory just for a label (the big island had 1,200 force-loaded chunks and ran out of memory).
        for (org.bukkit.Chunk c : hub.getForceLoadedChunks()) c.setForceLoaded(false);
        java.util.Set<Long> chunks = new java.util.HashSet<>();
        for (Hub.Portal pt : builder.portals()) chunks.add(key(pt.x() >> 4, pt.z() >> 4));
        for (Location l : List.of(builder.spawn(), builder.welcome(), builder.parkourBoard())) chunks.add(key(l.getBlockX() >> 4, l.getBlockZ() >> 4));
        for (long c : chunks) hub.setChunkForceLoaded((int) (c >> 32), (int) c, true);
        placePortals();
        setupParkour();
        Npcs npcs = new Npcs(hub, builder.mobs(), getLogger());
        getServer().getPluginManager().registerEvents(npcs, this);
        npcs.start();
        if (!builder.list("zones").isEmpty()) {
            Activities activities = new Activities(this, hub, builder);
            getServer().getPluginManager().registerEvents(activities, this);
            activities.start();
        }
        for (Hub.Label l : builder.labels()) {
            long k = key((int) Math.floor(l.x()) >> 4, (int) Math.floor(l.z()) >> 4);
            chunkLabels.computeIfAbsent(k, x -> new ArrayList<>()).add(l);
        }
        for (org.bukkit.Chunk c : hub.getLoadedChunks()) spawnLabels(c.getX(), c.getZ());
        Location s = builder.spawn();
        hub.setSpawnLocation(s.getBlockX(), s.getBlockY(), s.getBlockZ());
        hub.getWorldBorder().setCenter(0.5, 0.5);
        hub.getWorldBorder().setSize(builder.border());
        hub.setStorm(false);
        hub.setTime(builder.time());
        spawnGameNpcs();
        Location w = builder.welcome();
        label(w.clone().add(0, 0.6, 0), Component.text("Welcome!", NamedTextColor.AQUA, TextDecoration.BOLD));
        label(w.clone().add(0, 0.3, 0), Component.text("Walk through a portal at the Sky Spire, or use the compass", NamedTextColor.GRAY));
        label(w, Component.text("Explore: the Spire Quarter, York, the Citadel, the Arena, Silverstone - and climb the Spire", NamedTextColor.DARK_GRAY));
        updateLabels();
    }

    /** Each game gets one of the portal arches round the Spire; spare arches say "Coming soon". */
    private void placePortals() {
        pads.clear();
        List<Hub.Portal> slots = builder.portals();
        List<Game> list = new ArrayList<>(games.values());
        if (list.size() > slots.size()) getLogger().warning(list.size() + " games but only " + slots.size() + " portal arches; the rest are in the compass menu only");
        for (int i = 0; i < slots.size(); i++) {
            Hub.Portal portal = slots.get(i);
            if (i < list.size()) {
                Game g = list.get(i);
                for (int[] cell : builder.paintPortal(portal, PAD_COLORS[i % PAD_COLORS.length])) pads.put(key(cell[0], cell[1]), g.id());
                label(builder.portalLabel(portal, 12.2), Component.text(g.name(), NamedTextColor.WHITE, TextDecoration.BOLD));
                statusLabels.put(g.id(), label(builder.portalLabel(portal, 11.9), Component.text("...", NamedTextColor.GRAY)));
            } else {
                builder.paintPortal(portal, Material.WHITE_CONCRETE);
                label(builder.portalLabel(portal, 12.2), Component.text("Coming soon", NamedTextColor.GRAY, TextDecoration.BOLD));
            }
        }
    }

    // ---- parkour ----

    private void setupParkour() {
        course = builder.parkour();
        for (int i = 0; i < course.size(); i++) {
            Hub.Step s = course.get(i);
            if (s.kind() != Hub.Kind.JUMP) plates.put(key3(s.x(), s.y() + 1, s.z()), i);
        }
        File f = new File(getDataFolder(), "parkour.yml");
        if (f.isFile()) {
            YamlConfiguration y = YamlConfiguration.loadConfiguration(f);
            for (String id : y.getKeys(false)) {
                try {
                    java.util.UUID u = java.util.UUID.fromString(id);
                    bestTime.put(u, y.getLong(id + ".ms"));
                    bestName.put(u, y.getString(id + ".name", "?"));
                } catch (IllegalArgumentException ignored) {
                    // Not a player id.
                }
            }
        }
        if (course.isEmpty()) return;                      // this lobby has no parkour
        Location board = builder.parkourBoard();
        for (int line = 0; line < 7; line++) {
            parkourBoard.add(label(board.clone().add(0, -line * 0.3, 0), Component.empty()));
        }
        updateParkourBoard();
        getServer().getScheduler().runTaskTimer(this, this::parkourTimers, 20, 2);
    }

    private void updateParkourBoard() {
        if (parkourBoard.isEmpty()) return;
        List<Map.Entry<java.util.UUID, Long>> top = new ArrayList<>(bestTime.entrySet());
        top.sort(Map.Entry.comparingByValue());
        List<Component> lines = new ArrayList<>();
        lines.add(Component.text("Parkour", NamedTextColor.GOLD, TextDecoration.BOLD));
        lines.add(Component.text("Step on the gold plate to start", NamedTextColor.GRAY));
        for (int i = 0; i < 5; i++) {
            lines.add(i < top.size()
                ? Component.text((i + 1) + ". " + bestName.get(top.get(i).getKey()) + "  " + time(top.get(i).getValue()), i == 0 ? NamedTextColor.YELLOW : NamedTextColor.WHITE)
                : Component.text((i + 1) + ". -", NamedTextColor.DARK_GRAY));
        }
        for (int i = 0; i < parkourBoard.size() && i < lines.size(); i++) {
            if (parkourBoard.get(i).isValid()) parkourBoard.get(i).customName(lines.get(i));
        }
    }

    private static String time(long ms) { return String.format("%d:%02d.%02d", ms / 60000, (ms / 1000) % 60, (ms / 10) % 100); }

    private void parkourTimers() {
        long now = System.currentTimeMillis();
        for (var e : runs.entrySet()) {
            Player p = getServer().getPlayer(e.getKey());
            if (p == null) continue;
            checkParkourFall(p, p.getLocation());   // also catches players standing still after a fall
            if (!runs.containsKey(e.getKey())) continue;
            int cps = 0;
            for (Hub.Step s : course) if (s.kind() == Hub.Kind.CHECKPOINT) cps++;
            int reached = 0;
            for (int i = 1; i <= e.getValue().checkpoint() && i < course.size(); i++) if (course.get(i).kind() == Hub.Kind.CHECKPOINT) reached++;
            p.sendActionBar(Component.text("Parkour  " + time(now - e.getValue().start()) + "   checkpoint " + reached + "/" + cps, NamedTextColor.GOLD));
        }
    }

    private void plate(Player p, int index) {
        Hub.Step s = course.get(index);
        java.util.UUID id = p.getUniqueId();
        long now = System.currentTimeMillis();
        Run run = runs.get(id);
        switch (s.kind()) {
            case START -> {
                Long last = onStartPlate.put(id, now);
                if (last != null && now - last < 1000) return;   // still standing on the plate, not a new step
                runs.put(id, new Run(now, 0));
                giveParkourItems(p);
                p.sendMessage(Component.text("Parkour started! Fall and you go back to your last checkpoint. Use the items to restart or leave.", NamedTextColor.GOLD));
                p.playSound(net.kyori.adventure.sound.Sound.sound(net.kyori.adventure.key.Key.key("block.note_block.pling"),
                    net.kyori.adventure.sound.Sound.Source.MASTER, 1f, 1.5f));
            }
            case CHECKPOINT -> {
                if (run == null || run.checkpoint() >= index) return;
                runs.put(id, new Run(run.start(), index));
                p.sendMessage(Component.text("Checkpoint! " + time(now - run.start()), NamedTextColor.GREEN));
                p.playSound(net.kyori.adventure.sound.Sound.sound(net.kyori.adventure.key.Key.key("entity.experience_orb.pickup"),
                    net.kyori.adventure.sound.Sound.Source.MASTER, 1f, 1.2f));
            }
            case FINISH -> {
                if (run == null) return;
                endRun(p);
                long t = now - run.start();
                Long best = bestTime.get(id);
                boolean record = best == null || t < best;
                if (record) {
                    bestTime.put(id, t);
                    bestName.put(id, p.getName());
                    saveParkour();
                    updateParkourBoard();
                }
                p.showTitle(net.kyori.adventure.title.Title.title(Component.text(time(t), NamedTextColor.GOLD, TextDecoration.BOLD),
                    Component.text(record ? "New personal best!" : "Your best: " + time(best), NamedTextColor.GRAY)));
                p.playSound(net.kyori.adventure.sound.Sound.sound(net.kyori.adventure.key.Key.key("ui.toast.challenge_complete"),
                    net.kyori.adventure.sound.Sound.Source.MASTER, 1f, 1f));
                for (Player o : getServer().getOnlinePlayers()) {
                    o.sendMessage(Component.text(p.getName() + " finished the parkour in " + time(t) + (record ? " (personal best)" : ""), NamedTextColor.GOLD));
                }
            }
            default -> {}
        }
    }

    /**
     * Fell more than 4 blocks below the last checkpoint: back onto it. At the start nothing pulls you back, and
     * walking more than 25 blocks away from the course ends the run, so nobody is ever stuck in it.
     */
    private void checkParkourFall(Player p, Location to) {
        Run run = runs.get(p.getUniqueId());
        if (run == null) return;
        Hub.Step at = course.get(run.checkpoint());
        if (Math.hypot(to.getX() - at.x() - 0.5, to.getZ() - at.z() - 0.5) > 25 && to.getY() < at.y() + 3) {
            endRun(p);
            p.sendMessage(Component.text("You left the parkour.", NamedTextColor.GRAY));
            return;
        }
        if (to.getY() < at.y() + 1 - 4) toCheckpoint(p, run);
    }

    private void toCheckpoint(Player p, Run run) {
        Hub.Step at = course.get(run.checkpoint());
        Hub.Step next = course.get(Math.min(course.size() - 1, run.checkpoint() + 1));
        float yaw = (float) Math.toDegrees(Math.atan2(-(next.x() - at.x()), next.z() - at.z()));
        p.teleport(new Location(hub, at.x() + 0.5, at.y() + 1, at.z() + 0.5, yaw, 0));
        p.setFallDistance(0);
    }

    // Hotbar items during a run: back to checkpoint, restart, leave.
    private static final int PK_CHECKPOINT = 1, PK_RESTART = 2, PK_LEAVE = 3;

    private ItemStack parkourItem(Material m, String name, int action) {
        ItemStack item = new ItemStack(m);
        ItemMeta meta = item.getItemMeta();
        meta.displayName(plain(name, NamedTextColor.GOLD).decorate(TextDecoration.BOLD));
        meta.getPersistentDataContainer().set(new NamespacedKey(this, "parkour"), PersistentDataType.BYTE, (byte) action);
        item.setItemMeta(meta);
        return item;
    }

    private int parkourAction(ItemStack item) {
        if (item == null || !item.hasItemMeta()) return 0;
        Byte b = item.getItemMeta().getPersistentDataContainer().get(new NamespacedKey(this, "parkour"), PersistentDataType.BYTE);
        return b == null ? 0 : b;
    }

    private void giveParkourItems(Player p) {
        p.getInventory().setItem(2, parkourItem(Material.HEAVY_WEIGHTED_PRESSURE_PLATE, "Back to checkpoint", PK_CHECKPOINT));
        p.getInventory().setItem(3, parkourItem(Material.LIGHT_WEIGHTED_PRESSURE_PLATE, "Restart", PK_RESTART));
        p.getInventory().setItem(6, parkourItem(Material.RED_BED, "Leave parkour", PK_LEAVE));
    }

    /** Ends a run (finished, left or cancelled) and takes the parkour items away. */
    private void endRun(Player p) {
        runs.remove(p.getUniqueId());
        for (int slot = 0; slot < p.getInventory().getSize(); slot++) {
            if (parkourAction(p.getInventory().getItem(slot)) != 0) p.getInventory().setItem(slot, null);
        }
    }

    private void useParkourItem(Player p, int action) {
        Run run = runs.get(p.getUniqueId());
        if (run == null) {
            endRun(p);
            return;
        }
        Hub.Step start = course.get(0);
        switch (action) {
            case PK_CHECKPOINT -> toCheckpoint(p, run);
            case PK_RESTART -> {
                endRun(p);
                p.teleport(new Location(hub, start.x() + 0.5, start.y() + 1, start.z() + 2.5, 180, 0));
                p.sendMessage(Component.text("Step on the gold plate to start again.", NamedTextColor.GOLD));
            }
            default -> {
                endRun(p);
                p.teleport(new Location(hub, start.x() + 0.5, start.y() + 1, start.z() + 2.5, 0, 0));
                p.sendMessage(Component.text("You left the parkour.", NamedTextColor.GRAY));
            }
        }
    }

    // ---- the game people (game_npcs in the layout): click one to play its game ----

    private static final String[] NPC_SKINS = {"steve", "alex", "kai", "zuri", "efe", "noor", "sunny", "ari", "makena"};
    private static final NamedTextColor[] NPC_COLOURS = {NamedTextColor.GREEN, NamedTextColor.RED, NamedTextColor.AQUA,
        NamedTextColor.GOLD, NamedTextColor.YELLOW, NamedTextColor.DARK_RED, NamedTextColor.LIGHT_PURPLE, NamedTextColor.BLUE};

    private void spawnGameNpcs() {
        org.bukkit.scoreboard.Scoreboard board = getServer().getScoreboardManager().getMainScoreboard();
        int i = 0;
        for (Map<?, ?> m : builder.gameNpcs()) {
            String id = String.valueOf(m.get("game"));
            Game g = games.get(id);
            if (g == null) continue;
            double x = ((Number) m.get("x")).doubleValue(), y = ((Number) m.get("y")).doubleValue(), z = ((Number) m.get("z")).doubleValue();
            float yaw = ((Number) m.get("yaw")).floatValue();
            NamedTextColor colour = NPC_COLOURS[i % NPC_COLOURS.length];
            String skin = NPC_SKINS[i % NPC_SKINS.length];
            String teamName = "npc_" + colour.toString();
            org.bukkit.scoreboard.Team team = board.getTeam(teamName);
            if (team == null) team = board.registerNewTeam(teamName);
            team.color(colour);
            team.setOption(org.bukkit.scoreboard.Team.Option.NAME_TAG_VISIBILITY, org.bukkit.scoreboard.Team.OptionStatus.NEVER);
            final org.bukkit.scoreboard.Team t = team;
            org.bukkit.entity.Mannequin mq = hub.spawn(new Location(hub, x, y, z, yaw, 0), org.bukkit.entity.Mannequin.class, e -> {
                e.addScoreboardTag("network-game-npc");
                e.setPersistent(false);
                e.setInvulnerable(true);
                e.setImmovable(true);
                e.setGlowing(true);
                e.setRotation(yaw, 0);
                e.setDescription(null);
                e.setProfile(io.papermc.paper.datacomponent.item.ResolvableProfile.resolvableProfile()
                    .skinPatch(p -> p.body(net.kyori.adventure.key.Key.key("minecraft", "entity/player/wide/" + skin))
                        .model(org.bukkit.profile.PlayerTextures.SkinModel.CLASSIC)).build());
                e.getEquipment().setItemInMainHand(new ItemStack(g.icon()));
            });
            t.addEntity(mq);
            npcGame.put(mq.getUniqueId(), id);
            List<ArmorStand> ls = new ArrayList<>();
            ls.add(label(new Location(hub, x, y + 2.75, z), Component.text(g.name(), colour, TextDecoration.BOLD)));
            ls.add(label(new Location(hub, x, y + 2.45, z), Component.text("...", NamedTextColor.GRAY)));
            ls.add(label(new Location(hub, x, y + 2.15, z), Component.text("Click to connect", NamedTextColor.GRAY)));
            npcLabels.put(id, ls);
            hub.setChunkForceLoaded((int) Math.floor(x) >> 4, (int) Math.floor(z) >> 4, true);
            i++;
        }
    }

    private void updateNpcLabels() {
        for (var e : npcLabels.entrySet()) {
            Status s = status.getOrDefault(e.getKey(), new Status(false, 0));
            Component text = s.online() ? Component.text(s.players() + " currently playing", NamedTextColor.GREEN)
                : Component.text("Switched off", NamedTextColor.RED);
            if (e.getValue().get(1).isValid()) e.getValue().get(1).customName(text);
        }
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onNpcClick(org.bukkit.event.player.PlayerInteractEntityEvent e) {
        String id = npcGame.get(e.getRightClicked().getUniqueId());
        if (id == null) return;
        e.setCancelled(true);
        if (e.getHand() != EquipmentSlot.HAND) return;
        Game g = games.get(id);
        if (g != null) join(e.getPlayer(), g);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onNpcHit(org.bukkit.event.entity.EntityDamageByEntityEvent e) {
        String id = npcGame.get(e.getEntity().getUniqueId());
        if (id == null) return;
        e.setCancelled(true);
        if (e.getDamager() instanceof Player p && games.get(id) != null) join(p, games.get(id));
    }

    // ---- the sidebar ----

    private void sidebar(Player p) {
        org.bukkit.scoreboard.Scoreboard sb = p.getScoreboard();
        if (sb == getServer().getScoreboardManager().getMainScoreboard()) {
            sb = getServer().getScoreboardManager().getNewScoreboard();
            // keep the glowing NPC colours: copy the npc teams
            for (org.bukkit.scoreboard.Team t : getServer().getScoreboardManager().getMainScoreboard().getTeams()) {
                if (!t.getName().startsWith("npc_")) continue;
                org.bukkit.scoreboard.Team c = sb.registerNewTeam(t.getName());
                if (t.color() instanceof NamedTextColor nc) c.color(nc);
                c.setOption(org.bukkit.scoreboard.Team.Option.NAME_TAG_VISIBILITY, org.bukkit.scoreboard.Team.OptionStatus.NEVER);
                for (String en : t.getEntries()) c.addEntry(en);
            }
            p.setScoreboard(sb);
        }
        org.bukkit.scoreboard.Objective o = sb.getObjective("side");
        if (o != null) o.unregister();
        String title = builder != null ? builder.name() : "Network";
        o = sb.registerNewObjective("side", org.bukkit.scoreboard.Criteria.DUMMY, Component.text(title, NamedTextColor.GOLD, TextDecoration.BOLD));
        o.setDisplaySlot(org.bukkit.scoreboard.DisplaySlot.SIDEBAR);
        o.numberFormat(io.papermc.paper.scoreboard.numbers.NumberFormat.blank());
        int total = 0;
        for (var e : status.entrySet()) if (e.getValue().online()) total += e.getValue().players();
        String here = lobbies.stream().filter(l -> l.id().equals(selfId)).map(Lobby::name).findFirst().orElse("Lobby");
        List<String> lines = new ArrayList<>(List.of(" ", "§7Lobby: §f" + here, "§7Online: §a" + total, "  "));
        for (String k : List.of("DISCORD", "WEBSITE", "STORE")) {
            String v = System.getenv().getOrDefault("NETWORK_" + k, "");
            if (!v.isBlank()) lines.add("§e" + k.charAt(0) + k.substring(1).toLowerCase() + ": §f" + v);
        }
        lines.add("   ");
        lines.add("§bCompass §7or §b/menu §7to play");
        int score = lines.size();
        for (String l : lines) o.getScore(l).setScore(score--);
    }

    private void saveParkour() {
        YamlConfiguration y = new YamlConfiguration();
        for (var e : bestTime.entrySet()) {
            y.set(e.getKey() + ".ms", e.getValue());
            y.set(e.getKey() + ".name", bestName.get(e.getKey()));
        }
        try {
            y.save(new File(getDataFolder(), "parkour.yml"));
        } catch (IOException e) {
            getLogger().warning("Could not save parkour times: " + e.getMessage());
        }
    }

    private final Map<Long, List<Hub.Label>> chunkLabels = new java.util.HashMap<>();

    private void spawnLabels(int cx, int cz) {
        List<Hub.Label> here = chunkLabels.get(key(cx, cz));
        if (here == null) return;
        org.bukkit.Chunk chunk = hub.getChunkAt(cx, cz);
        for (org.bukkit.entity.Entity old : chunk.getEntities()) {
            if (old.getScoreboardTags().contains("network-static-label")) old.remove();
        }
        for (Hub.Label l : here) {
            NamedTextColor colour = NamedTextColor.NAMES.value(l.colour());
            ArmorStand a = label(new Location(hub, l.x(), l.y(), l.z()), Component.text(l.text(), colour == null ? NamedTextColor.WHITE : colour, TextDecoration.BOLD));
            a.addScoreboardTag("network-static-label");
        }
    }

    @EventHandler
    public void onChunkLoad(org.bukkit.event.world.ChunkLoadEvent e) {
        if (role == Role.LOBBY && hub != null && e.getWorld().equals(hub)) spawnLabels(e.getChunk().getX(), e.getChunk().getZ());
    }

    /** A floating line of text. Not saved with the world, so labels never pile up across restarts. */
    private ArmorStand label(Location at, Component text) {
        return hub.spawn(at, ArmorStand.class, a -> {
            a.setMarker(true);
            a.setVisible(false);
            a.setGravity(false);
            a.setInvulnerable(true);
            a.setPersistent(false);
            a.setCustomNameVisible(true);
            a.customName(text);
            a.addScoreboardTag("network-label");
        });
    }

    private void updateLabels() {
        for (var e : statusLabels.entrySet()) {
            Status s = status.getOrDefault(e.getKey(), new Status(false, 0));
            Component text = s.online()
                ? Component.text("● Online - " + s.players() + (s.players() == 1 ? " player" : " players"), NamedTextColor.GREEN)
                : Component.text("● Switched off", NamedTextColor.RED);
            if (e.getValue().isValid()) e.getValue().customName(text);
        }
    }

    // ---- lobby and limbo behaviour ----

    private boolean protectedWorld() { return role != Role.GAME; }

    private boolean canBuild(Player p) { return role == Role.LOBBY && p.hasPermission("network.build"); }

    private Location spawn(Player p) {
        if (role == Role.LOBBY && builder != null) return builder.spawn();
        return p.getWorld().getSpawnLocation().add(0.5, 0, 0.5);
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        if (role == Role.LIMBO) {
            e.joinMessage(null);
            for (Player other : getServer().getOnlinePlayers()) {
                if (other.equals(p)) continue;
                other.hidePlayer(this, p);
                p.hidePlayer(this, other);
            }
        }
        if (!protectedWorld()) return;
        p.teleport(spawn(p));
        p.setFoodLevel(20);
        p.setFireTicks(0);
        if (!canBuild(p)) p.setGameMode(GameMode.ADVENTURE);
        if (role == Role.LOBBY) {
            p.getInventory().clear();
            p.getInventory().setItem(4, menuItem());
            p.getInventory().setHeldItemSlot(4);
        } else {
            p.getInventory().clear();
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        padCooldown.remove(e.getPlayer().getUniqueId());
        runs.remove(e.getPlayer().getUniqueId());
        onStartPlate.remove(e.getPlayer().getUniqueId());
        if (role == Role.LIMBO) e.quitMessage(null);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEvent e) {
        if (role != Role.LOBBY) return;
        int pk = parkourAction(e.getItem());
        if (e.getHand() == EquipmentSlot.HAND && pk != 0 && e.getAction() != Action.PHYSICAL) {
            e.setCancelled(true);
            useParkourItem(e.getPlayer(), pk);
            return;
        }
        // Right-clicking a door, chest, bell, lectern... with the menu item uses the block, not the menu.
        boolean usesBlock = e.getAction() == Action.RIGHT_CLICK_BLOCK && e.getClickedBlock() != null
                && e.getClickedBlock().getType().isInteractable() && !e.getPlayer().isSneaking();
        if (e.getHand() == EquipmentSlot.HAND && isMenuItem(e.getItem())
                && e.getAction() != Action.PHYSICAL && !usesBlock) {
            if (e.useInteractedBlock() == org.bukkit.event.Event.Result.DENY && e.getAction() == Action.RIGHT_CLICK_BLOCK) return;   // a seat or a barrel took the click
            e.setCancelled(true);
            openMenu(e.getPlayer());
        } else if (e.getAction() == Action.PHYSICAL && e.getClickedBlock() != null) {
            org.bukkit.block.Block b = e.getClickedBlock();
            Integer plate = plates.get(key3(b.getX(), b.getY(), b.getZ()));
            if (plate != null) plate(e.getPlayer(), plate);
            // Stop trampling; other pressure plates (like the treasury's door plates) work as usual.
            Material t = b.getType();
            if (!canBuild(e.getPlayer()) && (t == Material.FARMLAND || t == Material.TURTLE_EGG)) e.setCancelled(true);
        }
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onClick(InventoryClickEvent e) {
        if (e.getView().getTopInventory().getHolder() instanceof Menu) {
            e.setCancelled(true);
            if (e.getClickedInventory() != e.getView().getTopInventory() || !(e.getWhoClicked() instanceof Player p)) return;
            Menu m = (Menu) e.getView().getTopInventory().getHolder();
            if (m.game != null) {
                Game g = games.get(m.game);
                if (e.getSlot() == 35) { openMenu(p); return; }
                int i = e.getSlot() - 10;
                if (g != null && i >= 0 && i < g.instances().size()) connect(p, g, g.instances().get(i), g.name() + " #" + (i + 1));
                return;
            }
            for (int i = 0; i < lobbies.size() && i < 4; i++) {
                if (e.getSlot() != lobbySlot(i)) continue;
                Lobby l = lobbies.get(i);
                if (l.id().equals(selfId)) { p.closeInventory(); p.teleport(spawn(p)); return; }
                Status s = status.get("lobby:" + l.id());
                if (s == null || !s.online()) {
                    p.sendMessage(Component.text(l.name() + " is switched off right now.", NamedTextColor.RED));
                    return;
                }
                p.closeInventory();
                p.sendMessage(Component.text("Taking you to the " + l.name() + "...", NamedTextColor.GREEN));
                send(p, l.id());
                return;
            }
            for (Game g : games.values()) {
                if (g.slot() == e.getSlot()) {
                    join(p, g);
                    return;
                }
            }
            return;
        }
        if (role == Role.LOBBY && e.getWhoClicked() instanceof Player p && !canBuild(p)) {
            if (isMenuItem(e.getCurrentItem()) || isMenuItem(e.getCursor()) || parkourAction(e.getCurrentItem()) != 0
                || parkourAction(e.getCursor()) != 0 || e.getClick().isKeyboardClick()) e.setCancelled(true);
        }
    }

    @EventHandler
    public void onDrag(InventoryDragEvent e) {
        if (e.getView().getTopInventory().getHolder() instanceof Menu) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onBreak(BlockBreakEvent e) {
        if (protectedWorld() && !canBuild(e.getPlayer())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onPlace(BlockPlaceEvent e) {
        if (protectedWorld() && !canBuild(e.getPlayer())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDrop(PlayerDropItemEvent e) {
        if (protectedWorld() && (!canBuild(e.getPlayer()) || isMenuItem(e.getItemDrop().getItemStack()))) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onSwap(PlayerSwapHandItemsEvent e) {
        if (protectedWorld() && !canBuild(e.getPlayer())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDamage(EntityDamageEvent e) {
        if (!protectedWorld() || !(e.getEntity() instanceof Player p)) return;
        e.setCancelled(true);
        if (e.getCause() == EntityDamageEvent.DamageCause.VOID) p.teleport(spawn(p));
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onHunger(FoodLevelChangeEvent e) {
        if (protectedWorld()) e.setCancelled(true);
    }

    @EventHandler
    public void onWeather(WeatherChangeEvent e) {
        if (protectedWorld() && e.toWeatherState()) e.setCancelled(true);
    }

    // Limbo: stand still until the proxy finishes the login, then the proxy moves the player on.
    @EventHandler(priority = EventPriority.HIGH)
    public void onMove(PlayerMoveEvent e) {
        if (role == Role.LOBBY) {
            stepOnPad(e);
            return;
        }
        if (role != Role.LIMBO || e.getTo() == null) return;
        Location from = e.getFrom(), to = e.getTo();
        if (from.getBlockX() != to.getBlockX() || from.getBlockZ() != to.getBlockZ() || to.getY() > from.getY()) {
            Location stay = from.clone();
            stay.setYaw(to.getYaw());
            stay.setPitch(to.getPitch());
            e.setTo(stay);
        }
    }

    private void stepOnPad(PlayerMoveEvent e) {
        Location from = e.getFrom(), to = e.getTo();
        if (to == null || hub == null || !to.getWorld().equals(hub)) return;
        if (from.getBlockX() == to.getBlockX() && from.getBlockZ() == to.getBlockZ()) return;
        if (to.getY() < HUB_Y + 0.9 || to.getY() > HUB_Y + 2) return;
        String id = pads.get(key(to.getBlockX(), to.getBlockZ()));
        if (id == null) return;
        Player p = e.getPlayer();
        long now = System.currentTimeMillis();
        Long last = padCooldown.get(p.getUniqueId());
        if (last != null && now - last < 3000) return;
        padCooldown.put(p.getUniqueId(), now);
        Game g = games.get(id);
        if (g != null) join(p, g);
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onChat(AsyncChatEvent e) {
        if (role != Role.LIMBO) return;
        e.setCancelled(true);
        e.getPlayer().sendMessage(loginHint());
    }

    @EventHandler(priority = EventPriority.LOWEST)
    public void onCommand(PlayerCommandPreprocessEvent e) {
        if (role != Role.LIMBO || e.getPlayer().isOp()) return;
        e.setCancelled(true);
        e.getPlayer().sendMessage(loginHint());
    }

    private static Component loginHint() {
        return Component.text("Log in first: /login <password>, or if you are new: /register <password> <password>", NamedTextColor.YELLOW);
    }
}
