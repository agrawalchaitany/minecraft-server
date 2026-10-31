package local.arcade;

import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;

/** Block helpers. Everything is deterministic, so building a map twice gives the same result (used for resets). */
final class Build {
    private final World world;

    Build(World world) { this.world = world; }

    void set(int x, int y, int z, Material m) {
        Block b = world.getBlockAt(x, y, z);
        if (b.getType() != m) b.setType(m, false);
    }

    void box(int x1, int y1, int z1, int x2, int y2, int z2, Material m) {
        for (int x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
            for (int y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
                for (int z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) set(x, y, z, m);
    }

    /** Walls, floor and roof of a box, hollow inside. */
    void shell(int x1, int y1, int z1, int x2, int y2, int z2, Material m) {
        for (int x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
            for (int y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
                for (int z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) {
                    boolean edge = x == x1 || x == x2 || y == y1 || y == y2 || z == z1 || z == z2;
                    if (edge) set(x, y, z, m);
                }
    }

    /** Pseudo-random 0..99 for a position, the same every time. */
    static int noise(int x, int z, int seed) {
        int h = x * 73856093 ^ z * 19349663 ^ seed * 83492791;
        h ^= h >>> 13;
        h *= 0x5bd1e995;
        h ^= h >>> 15;
        return Math.floorMod(h, 100);
    }

    /** A floating island with its top at y: grass, then dirt, then a rounded stone underside. */
    void island(int cx, int y, int cz, int r, Material top, int seed) {
        for (int dx = -r; dx <= r; dx++) {
            for (int dz = -r; dz <= r; dz++) {
                double d = Math.hypot(dx, dz);
                if (d > r - noise(cx + dx, cz + dz, seed) / 100.0 * 1.2) continue;
                int depth = 1 + (int) ((r - d) * 0.9) + noise(cx + dx, cz + dz, seed + 1) % 2;
                set(cx + dx, y, cz + dz, top);
                for (int k = 1; k <= depth; k++) set(cx + dx, y - k, cz + dz, k <= 2 ? Material.DIRT : Material.STONE);
            }
        }
    }

    static long key(int x, int y, int z) {
        return ((long) (x & 0x3FFFFFF) << 38) | ((long) (z & 0x3FFFFFF) << 12) | (y & 0xFFF);
    }

    static long key(Block b) { return key(b.getX(), b.getY(), b.getZ()); }

    /** Inverse of key(), for removing player-placed blocks. */
    void clear(long k) {
        int x = (int) (k >> 38), z = (int) (k << 26 >> 38), y = (int) (k & 0xFFF);
        if (y >= 2048) y -= 4096;
        set(x, y, z, Material.AIR);
    }
}
