package local.network;

import java.io.File;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.logging.Logger;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.structure.Mirror;
import org.bukkit.block.structure.StructureRotation;

/**
 * The lobby: a floating island with detailed builds placed from structure files (network/lobby/structures, made
 * with network/lobby/src), plus things computed here: the island, streets, trees, the parkour and the portals'
 * layout. Building twice gives the same result.
 *
 * Layout (x east, z south, ground top at Y):
 *   plaza          31x31 centred on (0, 0), fountain in the middle, spawn at (0, 12) facing the castle
 *   castle         x -27..27, z -68..-16, gate on its south side opening onto the plaza
 *   portal ring    radius 23, from east-north-east round through south to west-north-west
 *   villages       |x| 27..65 along a street at z = 1..3: houses north and south of it, doors on the street
 *   parkour        x -4..16, z 32..52, start at (0, 34)
 */
final class Hub {
    static final int Y = 64, R = 80, PORTAL_RING = 23;

    private final World world;
    private final File pieces;

    Hub(World world, File pieces) {
        this.world = world;
        this.pieces = pieces;
    }

    /** Places a structure file with its corner at (x, Y, z). Returns false if the file is missing. */
    boolean place(String name, int x, int z, StructureRotation rotation, Logger log) {
        File f = new File(pieces, name + ".nbt");
        if (!f.isFile()) {
            log.warning("Lobby piece " + f + " not found; skipping it");
            return false;
        }
        try {
            org.bukkit.structure.Structure st = Bukkit.getStructureManager().loadStructure(f);
            st.place(new Location(world, x, Y, z), false, rotation, Mirror.NONE, 0, 1f, new Random(1));
            return true;
        } catch (Exception e) {
            log.warning("Could not place " + f + ": " + e.getMessage());
            return false;
        }
    }

    // ---- blocks ----

    private void set(int x, int y, int z, Material m) {
        Block b = world.getBlockAt(x, y, z);
        if (b.getType() != m) b.setType(m, false);
    }

    private void set(int x, int y, int z, String data) {
        BlockData d = Bukkit.createBlockData(data);
        world.getBlockAt(x, y, z).setBlockData(d, false);
    }

    private void box(int x1, int y1, int z1, int x2, int y2, int z2, Material m) {
        for (int x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
            for (int y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
                for (int z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) set(x, y, z, m);
    }

    static int noise(int x, int z, int seed) {
        int h = x * 73856093 ^ z * 19349663 ^ seed * 83492791;
        h ^= h >>> 13;
        h *= 0x5bd1e995;
        h ^= h >>> 15;
        return Math.floorMod(h, 100);
    }

    /** Old stone: mostly stone bricks, some mossy and cracked. */
    private static Material oldStone(int x, int y, int z) {
        int n = noise(x * 31 + y, z * 17 - y, 3);
        return n < 12 ? Material.MOSSY_STONE_BRICKS : n < 22 ? Material.CRACKED_STONE_BRICKS : Material.STONE_BRICKS;
    }

    // ---- ground ----

    /** Path or plaza surface at (x, z), or null for plain grass. */
    static Material surface(int x, int z) {
        double r = Math.hypot(x, z);
        if (r <= 15.5) return Material.POLISHED_ANDESITE;                                          // under the plaza
        if (z >= 1 && z <= 3 && Math.abs(x) >= 14 && Math.abs(x) <= 66) return Material.DIRT_PATH;  // village streets
        if (Math.abs(x) <= 1 && z > 14 && z <= 32) return Material.DIRT_PATH;                       // to the parkour
        return null;
    }

    Material groundAt(int x, int z) {
        Material s = surface(x, z);
        return s == null ? Material.GRASS_BLOCK : s;
    }

    private void island() {
        for (int x = -R - 2; x <= R + 2; x++) {
            for (int z = -R - 2; z <= R + 2; z++) {
                double d = Math.hypot(x, z);
                double edge = R - noise(x / 3, z / 3, 1) / 100.0 * 4;
                if (d > edge) continue;
                set(x, Y, z, groundAt(x, z));
                int depth = 2 + (int) ((edge - d) * 0.3) + noise(x, z, 2) % 3;
                depth = Math.min(depth, 22);
                for (int k = 1; k <= depth; k++) set(x, Y - k, z, k <= 3 ? Material.DIRT : k == depth ? Material.COBBLESTONE : Material.STONE);
            }
        }
    }

    // ---- lamps along the streets and the parkour path ----

    private void lamp(int x, int z) {
        set(x, Y + 1, z, Material.STONE_BRICK_WALL);
        set(x, Y + 2, z, Material.STONE_BRICK_WALL);
        set(x, Y + 3, z, Material.STONE_BRICK_WALL);
        set(x, Y + 4, z, Material.LANTERN);
    }

    private void lamps() {
        for (int x = 18; x <= 66; x += 8) { lamp(x, 0); lamp(-x, 0); lamp(x, 4); lamp(-x, 4); }
        for (int z = 18; z <= 30; z += 6) { lamp(2, z); lamp(-2, z); }
    }

    // ---- placed builds ----

    private record Placed(String name, int x, int z, StructureRotation rotation) {}

    /** Houses face the street: the north row as built (door south), the south row turned 180 degrees. */
    private static final List<Placed> BUILDS = List.of(
        new Placed("plaza", -15, -15, StructureRotation.NONE),
        new Placed("castle", -27, -68, StructureRotation.NONE),
        // East village.
        new Placed("house_a", 27, -15, StructureRotation.NONE),
        new Placed("house_b", 42, -15, StructureRotation.NONE),
        new Placed("stall_red", 57, -6, StructureRotation.NONE),
        new Placed("tavern", 43, 19, StructureRotation.CLOCKWISE_180),
        new Placed("house_b", 58, 19, StructureRotation.CLOCKWISE_180),
        new Placed("stall_blue", 65, 10, StructureRotation.CLOCKWISE_180),
        // West village.
        new Placed("house_b", -39, -15, StructureRotation.NONE),
        new Placed("house_a", -54, -15, StructureRotation.NONE),
        new Placed("stall_blue", -61, -6, StructureRotation.NONE),
        new Placed("tavern", -27, 19, StructureRotation.CLOCKWISE_180),
        new Placed("house_a", -46, 19, StructureRotation.CLOCKWISE_180),
        new Placed("stall_red", -61, 10, StructureRotation.CLOCKWISE_180));

    // ---- trees ----

    private static boolean reserved(int x, int z) {
        double r = Math.hypot(x, z);
        if (r < PORTAL_RING + 7 || r > R - 6) return true;
        if (x >= -31 && x <= 31 && z >= -72 && z <= -12) return true;     // castle
        if (Math.abs(x) >= 22 && Math.abs(x) <= 70 && z >= -19 && z <= 23) return true;   // villages
        if (x >= -8 && x <= 20 && z >= 28 && z <= 56) return true;         // parkour
        return surface(x, z) != null;
    }

    private void tree(int x, int z, boolean birch) {
        Material log = birch ? Material.BIRCH_LOG : Material.OAK_LOG;
        String leaves = birch ? "minecraft:birch_leaves[persistent=true]" : "minecraft:oak_leaves[persistent=true]";
        int h = 4 + noise(x, z, 9) % 3;
        for (int dx = -2; dx <= 2; dx++)
            for (int dz = -2; dz <= 2; dz++)
                for (int dy = -1; dy <= 2; dy++) {
                    double d = Math.sqrt(dx * dx + dz * dz + dy * dy * 1.5);
                    if (d <= 2.6 && !(dx == 0 && dz == 0 && dy < 1)) set(x + dx, Y + h + dy, z + dz, leaves);
                }
        box(x, Y + 1, z, x, Y + h, z, log);
    }

    private void trees() {
        for (int gx = -R; gx <= R; gx += 8) {
            for (int gz = -R; gz <= R; gz += 8) {
                int x = gx + noise(gx, gz, 4) % 5 - 2, z = gz + noise(gx, gz, 5) % 5 - 2;
                if (reserved(x, z) || noise(x, z, 6) < 30) continue;
                tree(x, z, noise(x, z, 7) < 35);
            }
        }
        // A few flowers and tall grass.
        for (int x = -R; x <= R; x++) {
            for (int z = -R; z <= R; z++) {
                if (reserved(x, z) || world.getBlockAt(x, Y + 1, z).getType() != Material.AIR) continue;
                if (world.getBlockAt(x, Y, z).getType() != Material.GRASS_BLOCK) continue;
                int n = noise(x, z, 8);
                if (n < 3) set(x, Y + 1, z, Material.POPPY);
                else if (n < 6) set(x, Y + 1, z, Material.DANDELION);
                else if (n < 7) set(x, Y + 1, z, Material.CORNFLOWER);
            }
        }
    }

    // ---- portals ----

    /** Arch centre (x, z) and the unit direction (ux, uz) pointing away from the plaza, snapped to an axis. */
    record Portal(int x, int z, int ux, int uz) {
        int tx() { return -uz; }
        int tz() { return ux; }
    }

    static Portal portal(int i, int n) {
        double from = Math.toRadians(-20), to = Math.toRadians(200);
        double a = n == 1 ? Math.PI / 2 : from + (to - from) * i / (n - 1);
        double cx = PORTAL_RING * Math.cos(a), cz = PORTAL_RING * Math.sin(a);
        int ux = 0, uz = 0;
        if (Math.abs(cx) > Math.abs(cz)) ux = (int) Math.signum(cx); else uz = (int) Math.signum(cz);
        return new Portal((int) Math.round(cx), (int) Math.round(cz), ux, uz);
    }

    /**
     * Places portal.nbt (built facing south, opening centre at x=4, z=2) turned so you walk through it away
     * from the plaza, recolours its glow, and returns the floor cells inside the opening.
     */
    List<int[]> buildPortal(Portal p, Material concrete, Logger log) {
        clearPortal(p);
        StructureRotation rot;
        int ox, oz;
        if (p.uz() == 1) { rot = StructureRotation.NONE; ox = p.x() - 4; oz = p.z() - 2; }
        else if (p.uz() == -1) { rot = StructureRotation.CLOCKWISE_180; ox = p.x() + 4; oz = p.z() + 2; }
        else if (p.ux() == 1) { rot = StructureRotation.COUNTERCLOCKWISE_90; ox = p.x() - 2; oz = p.z() + 4; }
        else { rot = StructureRotation.CLOCKWISE_90; ox = p.x() + 2; oz = p.z() - 4; }
        place("portal", ox, oz, rot, log);
        Material glass = Material.valueOf(concrete.name().replace("_CONCRETE", "_STAINED_GLASS"));
        for (int x = p.x() - 5; x <= p.x() + 5; x++)
            for (int z = p.z() - 5; z <= p.z() + 5; z++)
                for (int y = Y; y <= Y + 11; y++)
                    if (world.getBlockAt(x, y, z).getType() == Material.WHITE_STAINED_GLASS) set(x, y, z, glass);
        List<int[]> pad = new ArrayList<>();
        for (int k = -2; k <= 2; k++) {
            for (int m = -1; m <= 1; m++) {
                int x = p.x() + k * p.tx() + m * p.ux(), z = p.z() + k * p.tz() + m * p.uz();
                if (k == 0) set(x, Y, z, m == 0 ? Material.SEA_LANTERN : concrete);
                pad.add(new int[] {x, z});
            }
        }
        return pad;
    }

    void clearPortal(Portal p) {
        for (int k = -5; k <= 5; k++) {
            for (int m = -3; m <= 3; m++) {
                int x = p.x() + k * p.tx() + m * p.ux(), z = p.z() + k * p.tz() + m * p.uz();
                if (Math.hypot(x, z) <= 15.5) continue;   // never dig into the plaza
                set(x, Y, z, groundAt(x, z));
                for (int y = Y + 1; y <= Y + 12; y++) set(x, y, z, Material.AIR);
            }
        }
    }

    Location portalLabel(Portal p, double up) { return new Location(world, p.x() + 0.5, Y + up, p.z() + 0.5); }

    // ---- parkour ----

    enum Kind { START, CHECKPOINT, FINISH, JUMP }

    record Step(int x, int y, int z, Kind kind) {}

    /** The course: start platform, then four rising legs around a loop, a checkpoint after each of the first three. */
    static List<Step> parkour() {
        int[][][] legs = {
            {{0, 0, 3}, {1, 1, 2}, {0, 0, 3}, {-1, 1, 2}, {0, 0, 3}, {0, 1, 2}},
            {{3, 0, 0}, {2, 1, 1}, {3, 0, 0}, {2, 1, -1}, {3, 0, 0}},
            {{0, 0, -3}, {-1, 1, -2}, {0, 0, -3}, {1, 1, -2}, {0, 0, -3}},
            {{-3, 0, 0}, {-2, 1, 1}, {-3, 0, 0}, {-2, 1, -1}, {-3, 0, 0}, {-2, 1, 0}},
        };
        List<Step> steps = new ArrayList<>();
        int x = 0, y = Y + 1, z = 34;
        steps.add(new Step(x, y, z, Kind.START));
        for (int l = 0; l < legs.length; l++) {
            for (int j = 0; j < legs[l].length; j++) {
                x += legs[l][j][0];
                y += legs[l][j][1];
                z += legs[l][j][2];
                boolean last = j == legs[l].length - 1;
                Kind kind = !last ? Kind.JUMP : l == legs.length - 1 ? Kind.FINISH : Kind.CHECKPOINT;
                steps.add(new Step(x, y, z, kind));
            }
        }
        return steps;
    }

    private static final Material[] RAINBOW = {
        Material.RED_CONCRETE, Material.ORANGE_CONCRETE, Material.YELLOW_CONCRETE, Material.LIME_CONCRETE,
        Material.LIGHT_BLUE_CONCRETE, Material.BLUE_CONCRETE, Material.PURPLE_CONCRETE, Material.MAGENTA_CONCRETE};

    private void buildParkour() {
        List<Step> steps = parkour();
        for (int i = 0; i < steps.size(); i++) {
            Step s = steps.get(i);
            switch (s.kind()) {
                case START, FINISH -> {
                    box(s.x() - 1, s.y(), s.z() - 1, s.x() + 1, s.y(), s.z() + 1, s.kind() == Kind.START ? Material.QUARTZ_BLOCK : Material.GOLD_BLOCK);
                    set(s.x(), s.y() + 1, s.z(), Material.LIGHT_WEIGHTED_PRESSURE_PLATE);
                }
                case CHECKPOINT -> {
                    set(s.x(), s.y(), s.z(), Material.EMERALD_BLOCK);
                    set(s.x(), s.y() + 1, s.z(), Material.HEAVY_WEIGHTED_PRESSURE_PLATE);
                }
                default -> set(s.x(), s.y(), s.z(), RAINBOW[i % RAINBOW.length]);
            }
        }
    }

    // ---- all of it ----

    Location spawn() { return new Location(world, 0.5, Y + 1, 12.5, 180, 0); }

    void build(Logger log) {
        long t = System.currentTimeMillis();
        log.info("Building the lobby (castle, villages, plaza, parkour)...");
        // Clear everything above the ground first, so earlier lobby versions leave nothing behind.
        for (int x = -R - 2; x <= R + 2; x++)
            for (int z = -R - 2; z <= R + 2; z++)
                for (int y = Y + 1; y <= Y + 52; y++) set(x, y, z, Material.AIR);
        island();
        for (Placed b : BUILDS) place(b.name(), b.x(), b.z(), b.rotation(), log);
        buildParkour();
        lamps();
        trees();
        log.info("Lobby built in " + (System.currentTimeMillis() - t) / 1000.0 + "s");
    }
}
