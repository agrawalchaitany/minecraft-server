package local.network;

import java.util.ArrayList;
import java.util.List;
import java.util.logging.Logger;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;

/**
 * The lobby: a floating island with a spawn plaza and fountain, a castle to the north, a ring of game portals
 * around the plaza, villages to the east and west, and a parkour course to the south. Everything is computed,
 * so building it twice gives the same result.
 *
 * Layout (x east, z south, ground top at Y):
 *   plaza          r <= 14 around (0, 0), fountain in the middle, spawn at (0, 10) facing the castle
 *   castle         x -22..22, z -62..-22, gate on the south wall at z = -26
 *   portal ring    radius 23, from east-north-east round through south to west-north-west
 *   villages       |x| 26..60 along a street at z = 1..3
 *   parkour        x -4..16, z 32..52, start at (0, 34)
 */
final class Hub {
    static final int Y = 64, R = 64, PORTAL_RING = 23;

    private final World world;

    Hub(World world) { this.world = world; }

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
        double r = Math.hypot(x + 0.5, z + 0.5);
        if (r <= 14.5) {
            if (r > 13.5) return Material.STONE_BRICKS;
            if (Math.abs(r - 9) < 0.5) return Material.CHISELED_STONE_BRICKS;
            double a = Math.atan2(z + 0.5, x + 0.5);
            double spoke = Math.abs(Math.sin(4 * a)) * r;
            return spoke < 0.7 && r > 5 ? Material.SMOOTH_STONE : Material.POLISHED_ANDESITE;
        }
        if (Math.abs(x) <= 2 && z >= -27 && z < -14) return Material.STONE_BRICKS;                 // to the castle
        if (z >= 1 && z <= 3 && Math.abs(x) >= 14 && Math.abs(x) <= 60) return Material.DIRT_PATH;  // village streets
        if (Math.abs(x) <= 1 && z > 14 && z <= 32) return Material.DIRT_PATH;                       // to the parkour
        if (x >= -16 && x <= 16 && z >= -61 && z <= -27) return Material.GRASS_BLOCK;               // courtyard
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

    // ---- plaza ----

    private void fountain() {
        for (int x = -5; x <= 5; x++) {
            for (int z = -5; z <= 5; z++) {
                double r = Math.hypot(x + 0.5, z + 0.5);
                if (r <= 4.5) set(x, Y, z, Material.STONE_BRICKS);
                if (r > 3.5 && r <= 4.5) set(x, Y + 1, z, Material.CHISELED_STONE_BRICKS);
                else if (r <= 3.5) set(x, Y + 1, z, Material.WATER);
            }
        }
        box(0, Y + 1, 0, 0, Y + 4, 0, Material.QUARTZ_PILLAR);
        set(0, Y + 5, 0, Material.SEA_LANTERN);
        // Water flows from the top down into the basin.
        world.getBlockAt(0, Y + 6, 0).setType(Material.WATER, true);
    }

    private void lamp(int x, int z) {
        set(x, Y + 1, z, Material.STONE_BRICK_WALL);
        set(x, Y + 2, z, Material.STONE_BRICK_WALL);
        set(x, Y + 3, z, Material.STONE_BRICK_WALL);
        set(x, Y + 4, z, Material.LANTERN);
    }

    private void plazaLamps() {
        for (int i = 0; i < 8; i++) {
            double a = i * Math.PI / 4 + Math.PI / 8;
            lamp((int) Math.round(12 * Math.cos(a)), (int) Math.round(12 * Math.sin(a)));
        }
        for (int x = 18; x <= 58; x += 8) { lamp(x, 0); lamp(-x, 0); lamp(x, 4); lamp(-x, 4); }
        for (int z = -24; z <= -16; z += 4) { lamp(3, z); lamp(-3, z); }
        for (int z = 18; z <= 30; z += 6) { lamp(2, z); lamp(-2, z); }
    }

    // ---- castle ----

    private void tower(int cx, int cz, double r, int top, int roofColour) { tower(cx, cz, r, Y, top, roofColour); }

    /** A round tower from base to top with battlements, windows and a spire with a flag. */
    private void tower(int cx, int cz, double r, int base, int top, int roofColour) {
        int ri = (int) Math.ceil(r) + 1;
        for (int x = cx - ri; x <= cx + ri; x++) {
            for (int z = cz - ri; z <= cz + ri; z++) {
                double d = Math.hypot(x - cx, z - cz);
                if (d > r) continue;
                set(x, base, z, Material.STONE_BRICKS);
                boolean wall = d > r - 1.2;
                for (int y = base + 1; y <= top; y++) set(x, y, z, wall ? oldStone(x, y, z) : Material.AIR);
                set(x, top, z, wall ? oldStone(x, top, z) : Material.SPRUCE_PLANKS);   // walkway floor
                if (wall && Math.floorMod(x + z, 2) == 0) set(x, top + 1, z, oldStone(x, top + 1, z));
            }
        }
        // Windows facing out on four sides.
        for (int y : new int[] {top - 4, top - 9}) {
            if (y <= base + 2) continue;
            int rr = (int) Math.floor(r - 0.5);
            set(cx + rr, y, cz, Material.GLASS);
            set(cx - rr, y, cz, Material.GLASS);
            set(cx, y, cz + rr, Material.GLASS);
            set(cx, y, cz - rr, Material.GLASS);
        }
        // Spire.
        Material roof = roofColour == 0 ? Material.DEEPSLATE_TILES : Material.DARK_PRISMARINE;
        for (int h = 0; ; h++) {
            double rr = r - 0.6 - h * 0.55;
            if (rr < 0.4) {
                set(cx, top + 2 + h, cz, Material.OAK_FENCE);
                set(cx, top + 3 + h, cz, Material.OAK_FENCE);
                set(cx + 1, top + 3 + h, cz, Material.RED_WOOL);
                set(cx + 2, top + 3 + h, cz, Material.RED_WOOL);
                break;
            }
            int ir = (int) Math.ceil(rr);
            for (int x = cx - ir; x <= cx + ir; x++)
                for (int z = cz - ir; z <= cz + ir; z++)
                    if (Math.hypot(x - cx, z - cz) <= rr) set(x, top + 2 + h, z, roof);
        }
    }

    private void castle() {
        int x1 = -18, x2 = 18, z1 = -58, z2 = -26, top = Y + 9;
        // Curtain walls, two blocks thick, with battlements.
        for (int x = x1; x <= x2; x++) {
            for (int z = z1; z <= z2; z++) {
                boolean outer = x == x1 || x == x2 || z == z1 || z == z2;
                boolean inner = x == x1 + 1 || x == x2 - 1 || z == z1 + 1 || z == z2 - 1;
                if (!outer && !inner) continue;
                set(x, Y, z, Material.STONE_BRICKS);
                for (int y = Y + 1; y <= top; y++) set(x, y, z, oldStone(x, y, z));
                if (outer && Math.floorMod(x + z, 2) == 0) set(x, top + 1, z, oldStone(x, top + 1, z));
            }
        }
        // Gate in the south wall, arched, with flanking towers.
        for (int x = -2; x <= 2; x++)
            for (int z = z2 - 1; z <= z2; z++)
                for (int y = Y + 1; y <= Y + (Math.abs(x) <= 1 ? 6 : 5); y++) set(x, y, z, Material.AIR);
        for (int x = -2; x <= 2; x++) set(x, Y + 7, z2, Material.CHISELED_STONE_BRICKS);
        tower(-6, z2, 3, Y + 13, 0);
        tower(6, z2, 3, Y + 13, 0);
        // Corner towers.
        tower(x1, z1, 4.5, Y + 17, 0);
        tower(x2, z1, 4.5, Y + 17, 0);
        tower(x1, z2, 4.5, Y + 17, 0);
        tower(x2, z2, 4.5, Y + 17, 0);
        // Courtyard path from the gate to the keep, with a red carpet inside.
        box(-1, Y, z2 - 2, 1, Y, -42, Material.STONE_BRICKS);
        keep();
    }

    private void keep() {
        int x1 = -9, x2 = 9, z1 = -54, z2 = -42, top = Y + 12;
        for (int x = x1; x <= x2; x++) {
            for (int z = z1; z <= z2; z++) {
                boolean wall = x == x1 || x == x2 || z == z1 || z == z2;
                set(x, Y, z, wall ? Material.STONE_BRICKS : Material.POLISHED_ANDESITE);
                for (int y = Y + 1; y < top; y++) {
                    if (!wall) { set(x, y, z, Material.AIR); continue; }
                    boolean corner = (x == x1 || x == x2) && (z == z1 || z == z2);
                    boolean window = !corner && (y == Y + 4 || y == Y + 5 || y == Y + 8 || y == Y + 9)
                        && ((x == x1 || x == x2) ? Math.floorMod(z, 3) == 0 : Math.floorMod(x, 3) == 0);
                    set(x, y, z, corner ? Material.POLISHED_ANDESITE : window ? Material.GLASS : oldStone(x, y, z));
                }
                set(x, top, z, Material.STONE_BRICKS);
                if (wall && Math.floorMod(x + z, 2) == 0) set(x, top + 1, z, oldStone(x, top + 1, z));
            }
        }
        // Door.
        for (int x = -1; x <= 1; x++) for (int y = Y + 1; y <= Y + 3; y++) set(x, y, z2, Material.AIR);
        set(0, Y + 4, z2, Material.AIR);
        // Throne hall: carpet, pillars, chandeliers and a throne.
        for (int z = z1 + 2; z <= z2; z++) set(0, Y + 1, z, Material.RED_CARPET);
        for (int z = z1 + 2; z <= z2 - 2; z += 3) {
            box(-4, Y + 1, z, -4, top - 1, z, Material.QUARTZ_PILLAR);
            box(4, Y + 1, z, 4, top - 1, z, Material.QUARTZ_PILLAR);
            set(-2, top - 1, z, "minecraft:lantern[hanging=true]");
            set(2, top - 1, z, "minecraft:lantern[hanging=true]");
        }
        box(-1, Y + 1, z1 + 1, 1, Y + 1, z1 + 1, Material.GOLD_BLOCK);
        set(0, Y + 2, z1 + 1, "minecraft:quartz_stairs[facing=north]");
        // The great tower rising from the keep's roof.
        tower(0, -48, 4, top, Y + 27, 1);
    }

    // ---- villages ----

    private static final Material[][] STYLES = {
        {Material.OAK_PLANKS, Material.OAK_LOG, Material.BRICKS},
        {Material.SPRUCE_PLANKS, Material.SPRUCE_LOG, Material.DEEPSLATE_TILES},
        {Material.BIRCH_PLANKS, Material.BIRCH_LOG, Material.DARK_OAK_PLANKS},
        {Material.WHITE_TERRACOTTA, Material.DARK_OAK_LOG, Material.SPRUCE_PLANKS},
    };

    /** A house x0..x0+6, z0..z0+6 with its door on the street side (doorSouth: door on the z0+6 wall). */
    private void house(int x0, int z0, boolean doorSouth, int style) {
        Material planks = STYLES[style][0], log = STYLES[style][1], roof = STYLES[style][2];
        int w = 7, x1 = x0 + w - 1, z1 = z0 + w - 1;
        for (int x = x0; x <= x1; x++) {
            for (int z = z0; z <= z1; z++) {
                boolean wall = x == x0 || x == x1 || z == z0 || z == z1;
                boolean corner = (x == x0 || x == x1) && (z == z0 || z == z1);
                set(x, Y, z, wall ? Material.COBBLESTONE : Material.OAK_PLANKS);
                for (int y = Y + 1; y <= Y + 4; y++) {
                    if (!wall) { set(x, y, z, Material.AIR); continue; }
                    boolean window = !corner && (y == Y + 2 || y == Y + 3) && ((x == x0 || x == x1) ? (z == z0 + 2 || z == z1 - 2) : (x == x0 + 2 || x == x1 - 2));
                    set(x, y, z, corner ? log : y == Y + 1 ? Material.COBBLESTONE : window ? Material.GLASS : planks);
                }
            }
        }
        int dz = doorSouth ? z1 : z0, mx = x0 + 3;
        String facing = doorSouth ? "south" : "north";
        set(mx, Y + 1, dz, "minecraft:oak_door[half=lower,facing=" + facing + "]");
        set(mx, Y + 2, dz, "minecraft:oak_door[half=upper,facing=" + facing + "]");
        set(mx, Y + 3, dz + (doorSouth ? 1 : -1), "minecraft:lantern[hanging=true]");
        set(mx, Y + 4, dz + (doorSouth ? 1 : -1), Material.OAK_FENCE);
        // Stepped hip roof with a one-block overhang.
        for (int level = 0; ; level++) {
            int ax = x0 - 1 + level, bx = x1 + 1 - level, az = z0 - 1 + level, bz = z1 + 1 - level;
            if (ax > bx || az > bz) break;
            box(ax, Y + 5 + level, az, bx, Y + 5 + level, bz, roof);
        }
        if (style % 2 == 0) box(x1 - 1, Y + 5, z0 + 1, x1 - 1, Y + 9, z0 + 1, Material.BRICKS);   // chimney
        set(x0 + 1, Y + 1, z0 + 1, Material.CRAFTING_TABLE);
        set(x1 - 1, Y + 3, z1 - 1, "minecraft:lantern[hanging=true]");
    }

    private void villages() {
        int[] xs = {28, 37, 46};
        for (int i = 0; i < xs.length; i++) {
            house(xs[i], -11, true, i % 4);
            house(xs[i], 7, false, (i + 1) % 4);
            house(-xs[i] - 6, -11, true, (i + 2) % 4);
            house(-xs[i] - 6, 7, false, (i + 3) % 4);
        }
        // Market stalls where each street meets the plaza.
        for (int side : new int[] {1, -1}) {
            for (int k = 0; k < 2; k++) {
                int x = side * 17, z = k == 0 ? -2 : 6;
                Material canopy = k == 0 ? Material.RED_WOOL : Material.YELLOW_WOOL;
                for (int dx = -1; dx <= 1; dx++) {
                    set(x + dx, Y + 1, z, Material.BARREL);
                    set(x + dx, Y + 3, z - 1, canopy);
                    set(x + dx, Y + 3, z, canopy);
                    set(x + dx, Y + 3, z + 1, canopy == Material.RED_WOOL ? Material.WHITE_WOOL : Material.ORANGE_WOOL);
                }
                set(x - 1, Y + 2, z + 1, Material.OAK_FENCE);
                set(x + 1, Y + 2, z + 1, Material.OAK_FENCE);
                set(x - 1, Y + 2, z - 1, Material.OAK_FENCE);
                set(x + 1, Y + 2, z - 1, Material.OAK_FENCE);
            }
        }
    }

    // ---- trees ----

    private static boolean reserved(int x, int z) {
        double r = Math.hypot(x, z);
        if (r < PORTAL_RING + 6 || r > R - 5) return true;
        if (x >= -24 && x <= 24 && z >= -64 && z <= -20) return true;     // castle
        if (Math.abs(x) >= 22 && Math.abs(x) <= 60 && z >= -14 && z <= 17) return true;   // villages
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
        double from = Math.toRadians(-30), to = Math.toRadians(210);
        double a = n == 1 ? Math.PI / 2 : from + (to - from) * i / (n - 1);
        double cx = PORTAL_RING * Math.cos(a), cz = PORTAL_RING * Math.sin(a);
        int ux = 0, uz = 0;
        if (Math.abs(cx) > Math.abs(cz)) ux = (int) Math.signum(cx); else uz = (int) Math.signum(cz);
        return new Portal((int) Math.round(cx), (int) Math.round(cz), ux, uz);
    }

    /** Builds an arch with a glowing coloured portal; returns the 3x3 floor cells you step on. */
    List<int[]> buildPortal(Portal p, Material concrete) {
        clearPortal(p);
        Material glass = Material.valueOf(concrete.name().replace("_CONCRETE", "_STAINED_GLASS"));
        List<int[]> pad = new ArrayList<>();
        for (int k = -1; k <= 1; k++) {
            for (int m = -1; m <= 1; m++) {
                int x = p.x() + k * p.tx() + m * p.ux(), z = p.z() + k * p.tz() + m * p.uz();
                set(x, Y, z, k == 0 && m == 0 ? Material.SEA_LANTERN : concrete);
                pad.add(new int[] {x, z});
            }
        }
        for (int s : new int[] {-2, 2}) {
            int x = p.x() + s * p.tx(), z = p.z() + s * p.tz();
            set(x, Y, z, Material.CHISELED_QUARTZ_BLOCK);
            for (int y = Y + 1; y <= Y + 5; y++) set(x, y, z, Material.QUARTZ_PILLAR);
            set(x, Y + 6, z, Material.CHISELED_QUARTZ_BLOCK);
        }
        for (int k = -1; k <= 1; k++) {
            int x = p.x() + k * p.tx(), z = p.z() + k * p.tz();
            set(x, Y + 6, z, Material.QUARTZ_BRICKS);
            set(x, Y + 5, z, glass);
            set(x, Y + 4, z, glass);
        }
        set(p.x(), Y + 7, p.z(), concrete);
        return pad;
    }

    void clearPortal(Portal p) {
        for (int k = -3; k <= 3; k++) {
            for (int m = -2; m <= 2; m++) {
                int x = p.x() + k * p.tx() + m * p.ux(), z = p.z() + k * p.tz() + m * p.uz();
                set(x, Y, z, groundAt(x, z));
                for (int y = Y + 1; y <= Y + 8; y++) set(x, y, z, Material.AIR);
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

    Location spawn() { return new Location(world, 0.5, Y + 1, 10.5, 180, 0); }

    void build(Logger log) {
        long t = System.currentTimeMillis();
        log.info("Building the lobby (castle, villages, portals, parkour)...");
        // Clear anything above the ground from an earlier, smaller hub.
        for (int x = -26; x <= 26; x++) for (int z = -26; z <= 26; z++) for (int y = Y + 1; y <= Y + 8; y++) set(x, y, z, Material.AIR);
        island();
        fountain();
        castle();
        villages();
        buildParkour();
        plazaLamps();
        trees();
        log.info("Lobby built in " + (System.currentTimeMillis() - t) / 1000.0 + "s");
    }
}
