package local.arcade;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.block.Chest;
import org.bukkit.entity.Player;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;

/** Eight islands around a centre island; chests are refilled every round; last player alive wins. */
final class SkyWars extends RoundGame {
    private static final int Y = 70, ISLANDS = 8, RING = 28, CAGE_Y = Y + 5;
    private final Random random = new Random();
    private int cageSeconds;

    SkyWars(Arcade plugin) { super(plugin); }

    @Override String name() { return "SkyWars"; }
    @Override int minPlayers() { return 2; }
    @Override int maxPlayers() { return ISLANDS; }
    @Override int roundSeconds() { return 10 * 60; }
    @Override int borderSize() { return 2 * RING + 40; }

    private int[] islandAt(int i) {
        double a = 2 * Math.PI * i / ISLANDS;
        return new int[] {(int) Math.round(RING * Math.cos(a)), (int) Math.round(RING * Math.sin(a))};
    }

    @Override
    void buildMap() {
        for (int i = 0; i < ISLANDS; i++) {
            int[] c = islandAt(i);
            build.island(c[0], Y, c[1], 4, Material.GRASS_BLOCK, i + 1);
            // Chest on the side facing away from the centre, and a small tree trunk for wood.
            int ox = (int) Math.signum(c[0]), oz = (int) Math.signum(c[1]);
            build.set(c[0] + 2 * ox, Y + 1, c[1] + 2 * oz, Material.CHEST);
            build.set(c[0] - 2 * oz, Y + 1, c[1] + 2 * ox, Material.OAK_LOG);
            build.set(c[0] - 2 * oz, Y + 2, c[1] + 2 * ox, Material.OAK_LOG);
            build.set(c[0], Y + 1, c[1], Material.AIR);
        }
        build.island(0, Y, 0, 8, Material.GRASS_BLOCK, 99);
        build.box(-1, Y + 1, -1, 1, Y + 1, 1, Material.STONE_BRICKS);
        build.set(0, Y + 2, 0, Material.ENCHANTING_TABLE);
        build.set(3, Y + 1, 0, Material.CHEST);
        build.set(-3, Y + 1, 0, Material.CHEST);
        build.set(0, Y + 1, 3, Material.CHEST);
        build.set(0, Y + 1, -3, Material.CHEST);
    }

    @Override
    void startRound(List<Player> players) {
        fillChests();
        List<Integer> slots = new ArrayList<>();
        for (int i = 0; i < ISLANDS; i++) slots.add(i);
        Collections.shuffle(slots, random);
        for (int n = 0; n < players.size(); n++) {
            int[] c = islandAt(slots.get(n));
            cage(c[0], c[1], Material.GLASS);
            Player p = players.get(n);
            p.setGameMode(GameMode.ADVENTURE);
            p.teleport(new Location(world, c[0] + 0.5, CAGE_Y, c[1] + 0.5, yawToCentre(c[0], c[1]), 0));
        }
        cageSeconds = 5;
        broadcast(Component.text("SkyWars! Loot your island's chest, the middle has the best gear. Last one alive wins.", NamedTextColor.AQUA));
    }

    private static float yawToCentre(int x, int z) { return (float) Math.toDegrees(Math.atan2(x, -z)); }

    private void cage(int cx, int cz, Material m) {
        build.box(cx - 1, CAGE_Y - 1, cz - 1, cx + 1, CAGE_Y - 1, cz + 1, m);
        build.box(cx - 1, CAGE_Y + 3, cz - 1, cx + 1, CAGE_Y + 3, cz + 1, m);
        for (int y = CAGE_Y; y <= CAGE_Y + 2; y++) {
            for (int d = -1; d <= 1; d++) {
                build.set(cx + d, y, cz - 1, m);
                build.set(cx + d, y, cz + 1, m);
                build.set(cx - 1, y, cz + d, m);
                build.set(cx + 1, y, cz + d, m);
            }
        }
        if (m != Material.AIR) build.set(cx, CAGE_Y, cz, Material.AIR);
        if (m != Material.AIR) build.set(cx, CAGE_Y + 1, cz, Material.AIR);
    }

    @Override
    void tick(boolean fullSecond) {
        super.tick(fullSecond);
        if (!fullSecond || state != State.PLAYING || cageSeconds <= 0) return;
        cageSeconds--;
        for (Player p : players()) {
            if (cageSeconds > 0) title(p, String.valueOf(cageSeconds), NamedTextColor.YELLOW, "Cages open in");
            sound(p, cageSeconds > 0 ? "block.note_block.hat" : "block.note_block.pling", cageSeconds > 0 ? 1f : 2f);
        }
        if (cageSeconds == 0) {
            for (int i = 0; i < ISLANDS; i++) {
                int[] c = islandAt(i);
                cage(c[0], c[1], Material.AIR);
            }
            for (Player p : players()) {
                if (alive.contains(p.getUniqueId())) {
                    p.setGameMode(GameMode.SURVIVAL);
                    title(p, "Fight!", NamedTextColor.RED, "Last one alive wins");
                }
            }
        }
    }

    // ---- loot ----

    private void fillChests() {
        for (int i = 0; i < ISLANDS; i++) {
            int[] c = islandAt(i);
            int ox = (int) Math.signum(c[0]), oz = (int) Math.signum(c[1]);
            fill(world.getBlockAt(c[0] + 2 * ox, Y + 1, c[1] + 2 * oz), false);
        }
        for (int[] at : new int[][] {{3, 0}, {-3, 0}, {0, 3}, {0, -3}}) fill(world.getBlockAt(at[0], Y + 1, at[1]), true);
    }

    private void fill(Block b, boolean centre) {
        if (!(b.getState() instanceof Chest chest)) return;
        Inventory inv = chest.getBlockInventory();
        inv.clear();
        List<ItemStack> loot = new ArrayList<>();
        if (centre) {
            loot.add(new ItemStack(pick(Material.DIAMOND_SWORD, Material.IRON_SWORD, Material.IRON_AXE)));
            loot.add(new ItemStack(pick(Material.DIAMOND_CHESTPLATE, Material.DIAMOND_HELMET, Material.DIAMOND_LEGGINGS, Material.DIAMOND_BOOTS)));
            loot.add(new ItemStack(Material.ENDER_PEARL, 1 + random.nextInt(2)));
            loot.add(new ItemStack(Material.GOLDEN_APPLE, 1 + random.nextInt(2)));
            if (random.nextBoolean()) { loot.add(new ItemStack(Material.BOW)); loot.add(new ItemStack(Material.ARROW, 12)); }
            loot.add(new ItemStack(Material.COBBLESTONE, 32));
        } else {
            // Every island gets something to fight with, something to wear, and blocks to bridge with.
            loot.add(new ItemStack(pick(Material.STONE_SWORD, Material.STONE_SWORD, Material.IRON_SWORD, Material.STONE_AXE)));
            loot.add(new ItemStack(pick(Material.IRON_CHESTPLATE, Material.CHAINMAIL_CHESTPLATE, Material.IRON_LEGGINGS, Material.CHAINMAIL_LEGGINGS)));
            loot.add(new ItemStack(pick(Material.IRON_HELMET, Material.IRON_BOOTS, Material.CHAINMAIL_HELMET, Material.CHAINMAIL_BOOTS)));
            loot.add(new ItemStack(pick(Material.OAK_PLANKS, Material.COBBLESTONE), 32));
            loot.add(new ItemStack(Material.STONE_PICKAXE));
            if (random.nextInt(3) == 0) { loot.add(new ItemStack(Material.BOW)); loot.add(new ItemStack(Material.ARROW, 8)); }
            if (random.nextInt(2) == 0) loot.add(new ItemStack(Material.SNOWBALL, 8));
            if (random.nextInt(3) == 0) loot.add(new ItemStack(Material.GOLDEN_APPLE));
            if (random.nextInt(4) == 0) loot.add(new ItemStack(Material.ENDER_PEARL));
        }
        List<Integer> slots = new ArrayList<>();
        for (int s = 0; s < inv.getSize(); s++) slots.add(s);
        Collections.shuffle(slots, random);
        for (int n = 0; n < loot.size() && n < slots.size(); n++) inv.setItem(slots.get(n), loot.get(n));
    }

    private Material pick(Material... options) { return options[random.nextInt(options.length)]; }

    // ---- rules ----

    @Override
    boolean canHurt(Player victim, Player attacker) { return cageSeconds == 0 && super.canHurt(victim, attacker); }

    @Override
    boolean canBreak(Player p, Block b) {
        return state == State.PLAYING && cageSeconds == 0 && alive.contains(p.getUniqueId()) && b.getY() < WAIT_Y - 5;
    }

    @Override
    boolean canPlace(Player p, Block b) { return canBreak(p, b) && b.getY() <= Y + 25; }

    @Override
    boolean canDrop(Player p) { return state == State.PLAYING && alive.contains(p.getUniqueId()); }

    @Override
    void died(Player p, Player killer, boolean fell) {
        if (!alive.contains(p.getUniqueId())) {
            p.teleport(spawn());
            return;
        }
        if (!fell) {
            for (ItemStack it : p.getInventory().getContents()) if (it != null) world.dropItemNaturally(p.getLocation(), it);
        }
        spectate(p);
        String how = killer != null ? " was " + (fell ? "knocked into the void" : "killed") + " by " + killer.getName()
            : fell ? " fell into the void" : " died";
        broadcast(Component.text(p.getName() + how + ". " + alive.size() + " left.", NamedTextColor.RED));
        if (killer != null) sound(killer, "entity.experience_orb.pickup", 1f);
        title(p, "You died", NamedTextColor.RED, "Watch the rest, then play the next round");
    }

    @Override
    void left(Player p) {
        boolean wasAlive = alive.contains(p.getUniqueId());
        super.left(p);
        if (wasAlive && state == State.PLAYING) broadcast(Component.text(p.getName() + " left. " + alive.size() + " left.", NamedTextColor.RED));
    }

    @Override
    String winner() {
        if (alive.size() > 1) return null;
        if (alive.isEmpty()) return "";
        Player w = plugin.getServer().getPlayer(alive.iterator().next());
        return w == null ? "" : w.getName();
    }

    @Override
    void cleanUp() {
        cageSeconds = 0;
        for (int i = 0; i < ISLANDS; i++) {
            int[] c = islandAt(i);
            cage(c[0], c[1], Material.AIR);
        }
    }

    @Override
    String statusLine(Player p) {
        long s = (System.currentTimeMillis() - roundStart) / 1000;
        return alive.size() + " players left   " + String.format("%d:%02d", s / 60, s % 60);
    }
}
