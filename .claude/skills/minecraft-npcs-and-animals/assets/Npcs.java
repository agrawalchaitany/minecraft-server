// Paper plugin class: spawns the townsfolk and animals listed in a layout file. Townsfolk ("villager" or
// "wandering_trader" entries) are spawned as MANNEQUINS (Minecraft 1.21.9+): player-shaped, wearing one of
// the nine built-in player skins, dressed and equipped for their role. Register it as a listener and call
// start() after the world is loaded:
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
                        String greeting, boolean person, boolean seated) {}

    private final World world;
    private final Logger log;
    private final Map<Long, List<Integer>> byChunk = new HashMap<>();
    private final List<Spec> specs = new ArrayList<>();
    private final UUID[] alive;

    Npcs(World world, List<Map<?, ?>> list, Logger log) {
        this.world = world;
        this.log = log;
        for (Map<?, ?> m : list) {
            String kind = String.valueOf(m.get("type"));
            // Townsfolk are people: player-shaped mannequins with player skins, not villagers.
            boolean person = kind.equals("villager") || kind.equals("wandering_trader");
            EntityType type = person ? EntityType.MANNEQUIN : Registry.ENTITY_TYPE.get(NamespacedKey.minecraft(kind));
            if (type == null || !type.isSpawnable()) {
                log.warning("Unknown lobby mob type " + m.get("type"));
                continue;
            }
            Location at = new Location(world, d(m, "x"), d(m, "y"), d(m, "z"), (float) d(m, "yaw"), 0f);
            specs.add(new Spec(type, at, s(m, "name"), s(m, "profession"), Boolean.TRUE.equals(m.get("still")),
                    Boolean.TRUE.equals(m.get("baby")), s(m, "greeting"), person, Boolean.TRUE.equals(m.get("seated"))));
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
        if (s.person()) return spawnPerson(s);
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

    // The nine built-in player skins; each in the wide (Steve-style) and slim (Alex-style) build.
    private static final String[] SKINS = {"steve", "alex", "ari", "efe", "kai", "makena", "noor", "sunny", "zuri"};

    private Entity spawnPerson(Spec s) {
        String who = s.name() == null ? s.profession() == null ? "folk" : s.profession() : s.name();
        boolean crowd = s.name() == null && s.seated();
        // a crowd member's look comes from its seat, so neighbours differ
        int h = Math.abs((crowd ? who + s.at().getBlockX() + "," + s.at().getBlockZ() : who).hashCode());
        String skin = SKINS[h % SKINS.length];
        boolean slim = (h / SKINS.length) % 2 == 1;
        org.bukkit.entity.Mannequin person = world.spawn(s.at(), org.bukkit.entity.Mannequin.class, mq -> {
            mq.addScoreboardTag(TAG);
            mq.setPersistent(false);
            mq.setInvulnerable(true);
            mq.setRemoveWhenFarAway(false);
            mq.setImmovable(true);
            mq.setGravity(true);
            mq.setProfile(io.papermc.paper.datacomponent.item.ResolvableProfile.resolvableProfile()
                    .skinPatch(p -> p.body(net.kyori.adventure.key.Key.key("minecraft",
                                    "entity/player/" + (slim ? "slim/" : "wide/") + skin))
                            .model(slim ? org.bukkit.profile.PlayerTextures.SkinModel.SLIM
                                    : org.bukkit.profile.PlayerTextures.SkinModel.CLASSIC))
                    .build());
            Role r = crowd ? Role.crowd(s.profession(), h) : Role.of(who, s.profession());
            mq.setDescription(crowd ? null : Component.text(r.title, NamedTextColor.GRAY));
            if (s.name() != null) {
                mq.customName(Component.text(s.name(), NamedTextColor.GOLD));
                mq.setCustomNameVisible(true);
            }
            r.dress(mq.getEquipment());
        });
        if (s.seated()) {
            // Sit them down: ride an invisible marker stand placed in the seat.
            org.bukkit.entity.ArmorStand seat = world.spawn(s.at().clone().add(0, -0.05, 0), org.bukkit.entity.ArmorStand.class, st -> {
                st.addScoreboardTag(TAG);
                st.setPersistent(false);
                st.setInvisible(true);
                st.setMarker(true);
                st.setGravity(false);
                st.setInvulnerable(true);
                st.setSilent(true);
                st.setRotation(s.at().getYaw(), 0);
            });
            seat.addPassenger(person);
        }
        return person;
    }



    /** What a townsperson wears and carries, from their name or trade. */
    private record Role(String title, String hand, String head, String chest, int colour, String offhand) {
        static Role crowd(String job, int h) {
            int[] colours = {0xB02E26, 0x3C44AA, 0xFED83D, 0x5E7C16, 0xF9801D, 0x8932B8, 0x169C9C, 0xF9FFFE, 0x1D1D21, 0xC74EBD};
            int col = colours[(h / 7) % colours.length];
            if ("emperor".equals(job))
                return new Role("The Emperor", "golden_sword", "golden_helmet", "leather_chestplate", 0x8932B8, null);
            if ("fan".equals(job)) {
                String[] flags = {"red_banner", "orange_banner", "light_blue_banner", "blue_banner", "lime_banner", "yellow_banner", null, null, null};
                return new Role("Fan", flags[(h / 3) % flags.length], (h % 5 == 0) ? "leather_helmet" : null, "leather_chestplate", col, null);
            }
            String[] snacks = {null, null, "bread", "apple", null, "cookie", null};
            return new Role("Spectator", snacks[(h / 3) % snacks.length], null, "leather_chestplate", col, null);
        }

        static Role of(String name, String job) {
            String n = name.toLowerCase();
            if (n.contains("christmas")) return new Role("Father Christmas", "cake", "leather_helmet", "leather_chestplate", 0xB02E26, null);
            if (n.contains("marshal")) return new Role("Track Marshal", "orange_banner", null, "leather_chestplate", 0xF9801D, null);
            if (n.contains("mechanic")) return new Role("Mechanic", "iron_pickaxe", null, "leather_chestplate", 0x3C44AA, null);
            if (n.contains("clerk")) return new Role("Clerk of the Course", "clock", null, "leather_chestplate", 0xFFFFFF, null);
            if (n.contains("gaoler")) return new Role("Gaoler", "tripwire_hook", "chainmail_helmet", "chainmail_chestplate", 0, "lantern");
            if (n.contains("prisoner")) return new Role("Prisoner", null, null, null, 0, null);
            if (n.contains("swordsmith") || n.contains("brand")) return new Role("Swordsmith", "iron_sword", null, "leather_chestplate", 0x4E3A2A, null);
            if (n.contains("smith") || n.contains("armourer")) return new Role("Blacksmith", "mace", null, "leather_chestplate", 0x4E3A2A, null);
            if (n.contains("sergeant") || n.contains("gatewarden") || n.contains("gatekeeper") || n.contains("lanista"))
                return new Role(n.contains("lanista") ? "Lanista" : "Guard", "iron_sword", "iron_helmet", "iron_chestplate", 0, "shield");
            if (n.contains("cook") || n.contains("baker")) return new Role(n.contains("cook") ? "Master Cook" : "Baker", "bread", null, "leather_chestplate", 0xF9FFFE, null);
            if (n.contains("butcher") || n.contains("cowherd")) return new Role("Butcher", "iron_axe", null, "leather_chestplate", 0xB02E26, null);
            if (n.contains("milkmaid")) return new Role("Milkmaid", "milk_bucket", null, "leather_chestplate", 0x8932B8, null);
            if (n.contains("goodwife")) return new Role("Hen-wife", "egg", null, "leather_chestplate", 0xFED83D, null);
            if (n.contains("granger") || n.contains("reeve") || n.contains("gardener")) return new Role(n.contains("gardener") ? "Royal Gardener" : "Farmer", "iron_hoe", null, "leather_chestplate", 0x5E7C16, null);
            if (n.contains("shepherd")) return new Role("Shepherd", "shears", null, "leather_chestplate", 0xF9FFFE, null);
            if (n.contains("kennel")) return new Role("Kennelman", "bone", null, "leather_chestplate", 0x835432, null);
            if (n.contains("master of horse")) return new Role("Master of Horse", "saddle", null, "leather_chestplate", 0x835432, null);
            if (n.contains("falconer")) return new Role("Falconer", "feather", null, "leather_chestplate", 0x474F52, null);
            if (n.contains("fisher") || n.contains("waterman")) return new Role(n.contains("waterman") ? "Waterman" : "Fisherman", "fishing_rod", null, "leather_chestplate", 0x169C9C, null);
            if (n.contains("herald") || n.contains("crier")) return new Role(n.contains("crier") ? "Town Crier" : "Herald", "goat_horn", null, "leather_chestplate", 0x3C44AA, null);
            if (n.contains("father") || n.contains("dean") || n.contains("brother") || n.contains("cleric"))
                return new Role(n.contains("dean") ? "The Dean of York" : "Priest", "book", null, "leather_chestplate", 0x8932B8, null);
            if (n.contains("herbwife") || n.contains("brewer") || n.contains("cellarer")) return new Role(n.contains("herb") ? "Herbalist" : n.contains("brewer") ? "Brewer" : "Cellarer", "glass_bottle", null, "leather_chestplate", 0x5E7C16, null);
            if (n.contains("librarian") || n.contains("steward") || n.contains("chamberlain"))
                return new Role(n.contains("librarian") ? "Royal Librarian" : n.contains("steward") ? "Steward" : "Lord Chamberlain", "book", null, "leather_chestplate", 0x1D1D21, null);
            if (n.contains("cartographer") || n.contains("guide")) return new Role(n.contains("guide") ? "Guide" : "Cartographer", "map", null, "leather_chestplate", 0x3C44AA, null);
            if (n.contains("coin") || n.contains("mayor")) return new Role(n.contains("mayor") ? "Lord Mayor of York" : "Master of the Coin", "gold_ingot", null, "leather_chestplate", 0xB02E26, null);
            if (n.contains("councillor")) return new Role("Councillor", "writable_book", null, "leather_chestplate", 0x1D1D21, null);
            if (n.contains("courtier")) return new Role("Courtier", "poppy", null, "leather_chestplate", 0xC74EBD, null);
            if (n.contains("merchant") || n.contains("trader") || n.contains("stallholder")) return new Role("Merchant", "emerald", null, "leather_chestplate", 0x3AB3DA, null);
            if (n.contains("serving")) return new Role("Servant", "mushroom_stew", null, "leather_chestplate", 0xF9FFFE, null);
            if (n.contains("brand")) return new Role("Swordsmith", "iron_sword", null, "leather_chestplate", 0x4E3A2A, null);
            if (n.contains("fletcher")) return new Role("Fletcher", "bow", null, "leather_chestplate", 0x5E7C16, null);
            return new Role(job == null ? "Townsfolk" : Character.toUpperCase(job.charAt(0)) + job.substring(1), null, null, null, 0, null);
        }

        void dress(org.bukkit.inventory.EntityEquipment eq) {
            if (eq == null) return;
            if (hand != null) eq.setItemInMainHand(item(hand, 0));
            if (offhand != null) eq.setItemInOffHand(item(offhand, 0));
            if (head != null) eq.setHelmet(item(head, colour));
            if (chest != null) eq.setChestplate(item(chest, colour));
        }

        private static org.bukkit.inventory.ItemStack item(String id, int rgb) {
            org.bukkit.Material mat = org.bukkit.Material.matchMaterial(id);
            if (mat == null) return null;
            org.bukkit.inventory.ItemStack it = new org.bukkit.inventory.ItemStack(mat);
            if (rgb != 0 && it.getItemMeta() instanceof org.bukkit.inventory.meta.LeatherArmorMeta lm) {
                lm.setColor(org.bukkit.Color.fromRGB(rgb));
                it.setItemMeta(lm);
            }
            return it;
        }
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
        if (t instanceof Villager || t instanceof org.bukkit.entity.Mannequin || t.getType() == EntityType.WANDERING_TRADER) {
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
