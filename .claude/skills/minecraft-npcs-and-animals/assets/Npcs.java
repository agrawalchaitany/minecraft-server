// Paper plugin class: spawns the townsfolk and animals listed in a layout file. Register it as a listener
// and call start() after the world is loaded:
//     Npcs npcs = new Npcs(world, listOfMaps, getLogger());
//     getServer().getPluginManager().registerEvents(npcs, this);
//     npcs.start();
// listOfMaps is e.g. YamlConfiguration.loadConfiguration(layoutJson).getMapList("mobs").
package your.plugin; // change to your plugin's package

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.logging.Logger;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Chunk;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.Registry;
import org.bukkit.World;
import org.bukkit.entity.Ageable;
import org.bukkit.entity.Entity;
import org.bukkit.entity.EntityType;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Mob;
import org.bukkit.entity.Villager;
import org.bukkit.entity.Tameable;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.EntityTargetEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.world.ChunkLoadEvent;

/**
 * The lobby's townsfolk and animals, listed in layout.json under "mobs". They are not saved with the world:
 * each is spawned when its chunk loads (and again if it is gone), so restarting never duplicates them.
 * Townsfolk with "still" stand at their post (no AI); animals roam inside their pens and stalls.
 * Nobody can hurt them, and villagers do not trade (a click gets a greeting instead).
 */
final class Npcs implements Listener {
    static final String TAG = "lobby_npc";

    private record Spec(EntityType type, Location at, String name, String profession, boolean still, boolean baby,
                        String greeting) {}

    private final World world;
    private final Logger log;
    private final Map<Long, List<Integer>> byChunk = new HashMap<>();
    private final List<Spec> specs = new ArrayList<>();
    private final UUID[] alive;

    Npcs(World world, List<Map<?, ?>> list, Logger log) {
        this.world = world;
        this.log = log;
        for (Map<?, ?> m : list) {
            EntityType type = Registry.ENTITY_TYPE.get(NamespacedKey.minecraft(String.valueOf(m.get("type"))));
            if (type == null || !type.isSpawnable()) {
                log.warning("Unknown lobby mob type " + m.get("type"));
                continue;
            }
            Location at = new Location(world, d(m, "x"), d(m, "y"), d(m, "z"), (float) d(m, "yaw"), 0f);
            specs.add(new Spec(type, at, s(m, "name"), s(m, "profession"), Boolean.TRUE.equals(m.get("still")),
                    Boolean.TRUE.equals(m.get("baby")), s(m, "greeting")));
            byChunk.computeIfAbsent(key(at.getBlockX() >> 4, at.getBlockZ() >> 4), k -> new ArrayList<>()).add(specs.size() - 1);
        }
        alive = new UUID[specs.size()];
    }

    /** Clear townsfolk left from an earlier start, then fill every chunk that is already loaded. */
    void start() {
        for (Entity e : world.getEntities()) if (e.getScoreboardTags().contains(TAG)) e.remove();
        for (Chunk c : world.getLoadedChunks()) fill(c.getX(), c.getZ());
        log.info("Lobby townsfolk and animals: " + specs.size());
    }

    @EventHandler
    public void onChunkLoad(ChunkLoadEvent e) {
        if (!e.getWorld().equals(world)) return;
        for (Entity old : e.getChunk().getEntities()) {
            if (old.getScoreboardTags().contains(TAG) && !isAlive(old.getUniqueId())) old.remove();
        }
        fill(e.getChunk().getX(), e.getChunk().getZ());
    }

    private boolean isAlive(UUID id) {
        for (UUID u : alive) if (id.equals(u)) return true;
        return false;
    }

    private void fill(int cx, int cz) {
        List<Integer> here = byChunk.get(key(cx, cz));
        if (here == null) return;
        for (int i : here) {
            Entity cur = alive[i] == null ? null : world.getEntity(alive[i]);
            if (cur != null && cur.isValid()) continue;
            alive[i] = spawn(specs.get(i)).getUniqueId();
        }
    }

    private Entity spawn(Spec s) {
        return world.spawnEntity(s.at(), s.type(), org.bukkit.event.entity.CreatureSpawnEvent.SpawnReason.CUSTOM, e -> {
            e.addScoreboardTag(TAG);
            e.setPersistent(false);
            e.setInvulnerable(true);
            if (e instanceof LivingEntity le) le.setRemoveWhenFarAway(false);
            if (e instanceof Mob mob && s.still()) mob.setAI(false);
            if (e instanceof Ageable a) {
                if (s.baby()) {
                    a.setBaby();
                    a.setAgeLock(true);
                } else {
                    a.setAdult();
                }
            }
            if (e instanceof Tameable t && s.name() != null) t.setTamed(true);
            if (e instanceof Villager v && s.profession() != null) {
                Villager.Profession p = Registry.VILLAGER_PROFESSION.get(NamespacedKey.minecraft(s.profession()));
                if (p != null) v.setProfession(p);
                v.setVillagerLevel(5);
            }
            if (s.name() != null) {
                e.customName(Component.text(s.name(), NamedTextColor.GOLD));
                e.setCustomNameVisible(e instanceof Villager || e.getType() == EntityType.WANDERING_TRADER);
            }
        });
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onDamage(EntityDamageEvent e) {
        if (e.getEntity().getScoreboardTags().contains(TAG)) e.setCancelled(true);
    }

    @EventHandler
    public void onTarget(EntityTargetEvent e) {
        if (e.getEntity().getScoreboardTags().contains(TAG)) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEntityEvent e) {
        Entity t = e.getRightClicked();
        if (!t.getScoreboardTags().contains(TAG)) return;
        if (t instanceof Villager || t.getType() == EntityType.WANDERING_TRADER) {
            e.setCancelled(true);
            for (Spec s : specs) {
                if (s.greeting() != null && s.name() != null && t.customName() != null
                        && s.at().distanceSquared(t.getLocation()) < 4) {
                    e.getPlayer().sendMessage(Component.text(s.name() + ": ", NamedTextColor.GOLD)
                            .append(Component.text(s.greeting(), NamedTextColor.WHITE)));
                    return;
                }
            }
        }
    }

    private static long key(int x, int z) { return ((long) x << 32) ^ (z & 0xffffffffL); }

    private static double d(Map<?, ?> m, String k) {
        Object v = m.get(k);
        return v instanceof Number n ? n.doubleValue() : 0;
    }

    private static String s(Map<?, ?> m, String k) {
        Object v = m.get(k);
        return v == null ? null : String.valueOf(v);
    }
}
