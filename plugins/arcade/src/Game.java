package local.arcade;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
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
import org.bukkit.block.Block;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.AbstractArrow;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.entity.Projectile;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.FoodLevelChangeEvent;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerItemDamageEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.weather.WeatherChangeEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;

/**
 * What every minigame shares: a void world with the map built in it, deaths handled without the death screen
 * (with kill credit for the last player to hit you), and protections. Subclasses supply the rules.
 */
abstract class Game implements Listener {
    protected final Arcade plugin;
    protected World world;
    protected Build build;
    /** Blocks placed by players this round, removed when the map resets. */
    protected final Set<Long> placed = new HashSet<>();
    private final Map<UUID, UUID> lastHitBy = new HashMap<>();
    private final Map<UUID, Long> lastHitAt = new HashMap<>();
    private int halfSeconds;

    Game(Arcade plugin) { this.plugin = plugin; }

    abstract String name();

    /** Builds (or repairs) the map. Must be safe to call repeatedly. */
    abstract void buildMap();

    abstract Location spawn();

    /** Called twice a second. */
    abstract void tick(boolean fullSecond);

    abstract void joined(Player p);

    abstract void left(Player p);

    /** The player would have died. Health is already restored; move them somewhere sensible. */
    abstract void died(Player p, Player killer, boolean fell);

    /** Whether the victim can take damage right now (attacker is null for falls, fire, etc.). */
    abstract boolean canHurt(Player victim, Player attacker);

    boolean canBreak(Player p, Block b) { return false; }

    boolean canPlace(Player p, Block b) { return false; }

    boolean canDrop(Player p) { return false; }

    /** A player hit one of the game's NPCs (e.g. the BedWars shopkeeper). */
    void npcClicked(Player p, Entity npc) {}

    abstract void command(CommandSender sender, String command, String[] args);

    void shutdown() {}

    int borderSize() { return 120; }

    void init(World w) {
        world = w;
        build = new Build(w);
        buildMap();
        Location s = spawn();
        world.setSpawnLocation(s.getBlockX(), s.getBlockY(), s.getBlockZ());
        world.getWorldBorder().setCenter(0.5, 0.5);
        world.getWorldBorder().setSize(borderSize());
        world.setStorm(false);
        world.setTime(6000);
    }

    void halfSecond() {
        halfSeconds++;
        if (halfSeconds % 60 == 0) world.setTime(6000);       // always midday
        tick(halfSeconds % 2 == 0);
    }

    // ---- helpers for subclasses ----

    protected List<Player> players() { return world == null ? List.of() : new ArrayList<>(world.getPlayers()); }

    protected void broadcast(Component c) {
        for (Player p : players()) p.sendMessage(c);
        plugin.getServer().getConsoleSender().sendMessage(c);
    }

    protected static void title(Player p, String main, NamedTextColor color, String sub) {
        p.showTitle(Title.title(Component.text(main, color, TextDecoration.BOLD), Component.text(sub, NamedTextColor.GRAY)));
    }

    protected static void sound(Player p, String key, float pitch) {
        p.playSound(Sound.sound(Key.key(key), Sound.Source.MASTER, 1f, pitch));
    }

    protected static void bar(Player p, String text, NamedTextColor color) {
        p.sendActionBar(Component.text(text, color));
    }

    /** Full health, no fire, empty inventory, given game mode. */
    protected static void reset(Player p, GameMode mode) {
        p.getInventory().clear();
        p.getInventory().setArmorContents(new ItemStack[4]);
        p.setHealth(20);
        p.setFoodLevel(20);
        p.setSaturation(5);
        p.setFireTicks(0);
        p.setFallDistance(0);
        p.setGameMode(mode);
    }

    protected static ItemStack item(Material m, int amount, String name, NamedTextColor color, String... lore) {
        ItemStack it = new ItemStack(m, amount);
        ItemMeta meta = it.getItemMeta();
        if (name != null) meta.displayName(Component.text(name, color).decoration(TextDecoration.ITALIC, false));
        if (lore.length > 0) {
            List<Component> l = new ArrayList<>();
            for (String s : lore) l.add(Component.text(s, NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false));
            meta.lore(l);
        }
        it.setItemMeta(meta);
        return it;
    }

    /** Removes items lying on the ground and arrows; keeps players. */
    protected void clearGroundEntities() {
        for (Entity e : world.getEntities()) {
            if (e instanceof Item || e instanceof AbstractArrow) e.remove();
        }
    }

    protected void removePlacedBlocks() {
        for (long k : placed) build.clear(k);
        placed.clear();
    }

    protected static boolean isAdminBuilding(Player p) {
        return p.hasPermission("arcade.admin") && p.getGameMode() == GameMode.CREATIVE;
    }

    // ---- events ----

    @EventHandler
    public void onJoin(PlayerJoinEvent e) {
        Player p = e.getPlayer();
        plugin.getServer().getScheduler().runTask(plugin, () -> {
            if (world == null || !p.isOnline()) return;
            reset(p, GameMode.ADVENTURE);
            joined(p);
        });
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent e) {
        lastHitBy.remove(e.getPlayer().getUniqueId());
        lastHitAt.remove(e.getPlayer().getUniqueId());
        if (world != null) left(e.getPlayer());
    }

    private static Player attacker(Entity damager) {
        if (damager instanceof Player p) return p;
        if (damager instanceof Projectile pr && pr.getShooter() instanceof Player p) return p;
        return null;
    }

    @EventHandler(priority = EventPriority.LOW, ignoreCancelled = true)
    public void onHit(EntityDamageByEntityEvent e) {
        if (!(e.getEntity() instanceof Player victim)) {
            // Shop villagers and labels can't be hurt; hitting one counts as clicking it.
            if (e.getEntity().getScoreboardTags().contains("arcade-npc")) {
                e.setCancelled(true);
                if (e.getDamager() instanceof Player p) npcClicked(p, e.getEntity());
            }
            return;
        }
        Player by = attacker(e.getDamager());
        if (by == null || by.equals(victim)) return;
        if (!canHurt(victim, by)) {
            e.setCancelled(true);
            return;
        }
        lastHitBy.put(victim.getUniqueId(), by.getUniqueId());
        lastHitAt.put(victim.getUniqueId(), System.currentTimeMillis());
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onDamage(EntityDamageEvent e) {
        if (!(e.getEntity() instanceof Player p)) {
            if (e.getEntity().getScoreboardTags().contains("arcade-npc")) e.setCancelled(true);
            return;
        }
        boolean fell = e.getCause() == EntityDamageEvent.DamageCause.VOID;
        if (!(e instanceof EntityDamageByEntityEvent) && !canHurt(p, null)) {
            e.setCancelled(true);
            if (fell) p.teleport(spawn());
            return;
        }
        if (fell || e.getFinalDamage() >= p.getHealth()) {
            e.setCancelled(true);
            die(p, fell);
        }
    }

    private void die(Player p, boolean fell) {
        Player killer = null;
        UUID by = lastHitBy.remove(p.getUniqueId());
        Long at = lastHitAt.remove(p.getUniqueId());
        if (by != null && at != null && System.currentTimeMillis() - at < 15_000) killer = plugin.getServer().getPlayer(by);
        p.setHealth(20);
        p.setFireTicks(0);
        p.setFallDistance(0);
        died(p, killer, fell);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onBreak(BlockBreakEvent e) {
        if (isAdminBuilding(e.getPlayer())) return;
        if (!canBreak(e.getPlayer(), e.getBlock())) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onPlace(BlockPlaceEvent e) {
        if (isAdminBuilding(e.getPlayer())) return;
        if (!canPlace(e.getPlayer(), e.getBlockPlaced())) e.setCancelled(true);
        else placed.add(Build.key(e.getBlockPlaced()));
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDrop(PlayerDropItemEvent e) {
        if (!canDrop(e.getPlayer())) e.setCancelled(true);
    }

    @EventHandler
    public void onHunger(FoodLevelChangeEvent e) { e.setCancelled(true); }

    @EventHandler
    public void onItemDamage(PlayerItemDamageEvent e) { e.setCancelled(true); }   // kits never wear out

    @EventHandler
    public void onWeather(WeatherChangeEvent e) { if (e.toWeatherState()) e.setCancelled(true); }
}
