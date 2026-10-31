package local.arcade;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Color;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Tag;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.type.Bed;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.entity.Villager;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.player.PlayerInteractEntityEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.inventory.meta.LeatherArmorMeta;
import org.bukkit.util.Vector;

/**
 * Up to four teams on their own islands. Protect your bed: while it stands you respawn. Iron and gold come from
 * your island's generator, diamonds from the middle; spend them at the villager. Last team standing wins.
 */
final class BedWars extends RoundGame {
    private static final int Y = 70, DIST = 34, SUDDEN_DEATH_MIN = 15;

    private enum Team {
        RED("Red", NamedTextColor.RED, Color.RED, Material.RED_WOOL, Material.RED_BED, Material.RED_CONCRETE),
        BLUE("Blue", NamedTextColor.BLUE, Color.BLUE, Material.BLUE_WOOL, Material.BLUE_BED, Material.BLUE_CONCRETE),
        GREEN("Green", NamedTextColor.GREEN, Color.LIME, Material.LIME_WOOL, Material.LIME_BED, Material.LIME_CONCRETE),
        YELLOW("Yellow", NamedTextColor.YELLOW, Color.YELLOW, Material.YELLOW_WOOL, Material.YELLOW_BED, Material.YELLOW_CONCRETE);

        final String label;
        final NamedTextColor text;
        final Color armor;
        final Material wool, bed, concrete;

        Team(String label, NamedTextColor text, Color armor, Material wool, Material bed, Material concrete) {
            this.label = label; this.text = text; this.armor = armor; this.wool = wool; this.bed = bed; this.concrete = concrete;
        }

        /** Unit vector from the middle towards this team's island. */
        int ox() { return new int[] {1, 0, -1, 0}[ordinal()]; }
        int oz() { return new int[] {0, 1, 0, -1}[ordinal()]; }
        int cx() { return ox() * DIST; }
        int cz() { return oz() * DIST; }
    }

    private record Offer(ItemStack item, Material currency, int cost, int armorTier) {}

    private final Map<UUID, Team> teamOf = new HashMap<>();
    private final Map<Team, Boolean> bed = new LinkedHashMap<>();
    private final Map<UUID, Integer> armorTier = new HashMap<>();
    private final Map<UUID, Integer> respawnIn = new HashMap<>();
    private final List<Offer> offers = new ArrayList<>();
    private int teams;
    private int ticks;
    private boolean suddenDeath;

    BedWars(Arcade plugin) {
        super(plugin);
        offers.add(new Offer(new ItemStack(Material.WHITE_WOOL, 16), Material.IRON_INGOT, 4, -1));
        offers.add(new Offer(new ItemStack(Material.END_STONE, 12), Material.IRON_INGOT, 24, -1));
        offers.add(new Offer(new ItemStack(Material.OAK_PLANKS, 16), Material.GOLD_INGOT, 4, -1));
        offers.add(new Offer(new ItemStack(Material.STONE_SWORD), Material.IRON_INGOT, 10, -1));
        offers.add(new Offer(new ItemStack(Material.IRON_SWORD), Material.GOLD_INGOT, 7, -1));
        offers.add(new Offer(new ItemStack(Material.DIAMOND_SWORD), Material.DIAMOND, 4, -1));
        offers.add(new Offer(item(Material.CHAINMAIL_CHESTPLATE, 1, "Chainmail armour (kept on death)", NamedTextColor.WHITE), Material.IRON_INGOT, 30, 1));
        offers.add(new Offer(item(Material.IRON_CHESTPLATE, 1, "Iron armour (kept on death)", NamedTextColor.WHITE), Material.GOLD_INGOT, 12, 2));
        offers.add(new Offer(item(Material.DIAMOND_CHESTPLATE, 1, "Diamond armour (kept on death)", NamedTextColor.AQUA), Material.DIAMOND, 6, 3));
        offers.add(new Offer(new ItemStack(Material.WOODEN_PICKAXE), Material.IRON_INGOT, 10, -1));
        offers.add(new Offer(new ItemStack(Material.SHEARS), Material.IRON_INGOT, 20, -1));
        offers.add(new Offer(new ItemStack(Material.BOW), Material.GOLD_INGOT, 12, -1));
        offers.add(new Offer(new ItemStack(Material.ARROW, 8), Material.GOLD_INGOT, 2, -1));
        offers.add(new Offer(new ItemStack(Material.GOLDEN_APPLE), Material.GOLD_INGOT, 3, -1));
        offers.add(new Offer(new ItemStack(Material.ENDER_PEARL), Material.DIAMOND, 4, -1));
    }

    @Override String name() { return "BedWars"; }
    @Override int minPlayers() { return 2; }
    @Override int maxPlayers() { return 16; }
    @Override int roundSeconds() { return (SUDDEN_DEATH_MIN + 5) * 60; }
    @Override int borderSize() { return 2 * DIST + 40; }

    // ---- map ----

    @Override
    void buildMap() {
        for (Team t : Team.values()) {
            int cx = t.cx(), cz = t.cz(), ox = t.ox(), oz = t.oz();
            build.island(cx, Y, cz, 7, Material.GRASS_BLOCK, t.ordinal() + 10);
            // Spawn pad in team colour, generator behind the bed, shop to the side.
            build.box(cx - 1, Y, cz - 1, cx + 1, Y, cz + 1, t.concrete);
            build.box(cx + 5 * ox - 1, Y, cz + 5 * oz - 1, cx + 5 * ox + 1, Y, cz + 5 * oz + 1, Material.IRON_BLOCK);
            for (int y = Y + 1; y <= Y + 4; y++) build.box(cx - 6, y, cz - 6, cx + 6, y, cz + 6, Material.AIR);
            placeBed(t);
        }
        build.island(0, Y, 0, 9, Material.GRASS_BLOCK, 50);
        build.box(-1, Y, 3, 1, Y, 5, Material.DIAMOND_BLOCK);
        build.box(-1, Y, -5, 1, Y, -3, Material.DIAMOND_BLOCK);
        for (int y = Y + 1; y <= Y + 4; y++) build.box(-8, y, -8, 8, y, 8, Material.AIR);
    }

    private Block bedFoot(Team t) { return world.getBlockAt(t.cx() + 3 * t.ox(), Y + 1, t.cz() + 3 * t.oz()); }

    private Block bedHead(Team t) { return world.getBlockAt(t.cx() + 4 * t.ox(), Y + 1, t.cz() + 4 * t.oz()); }

    private void placeBed(Team t) {
        BlockFace facing = t.ox() == 1 ? BlockFace.EAST : t.ox() == -1 ? BlockFace.WEST : t.oz() == 1 ? BlockFace.SOUTH : BlockFace.NORTH;
        Bed foot = (Bed) Bukkit.createBlockData(t.bed);
        foot.setPart(Bed.Part.FOOT);
        foot.setFacing(facing);
        Bed head = (Bed) Bukkit.createBlockData(t.bed);
        head.setPart(Bed.Part.HEAD);
        head.setFacing(facing);
        bedFoot(t).setBlockData(foot, false);
        bedHead(t).setBlockData(head, false);
    }

    private Location teamSpawn(Team t) {
        float yaw = (float) Math.toDegrees(Math.atan2(t.ox(), -t.oz()));   // facing the middle
        return new Location(world, t.cx() + 0.5, Y + 1, t.cz() + 0.5, yaw, 0);
    }

    // ---- round ----

    @Override
    void startRound(List<Player> players) {
        teamOf.clear();
        bed.clear();
        armorTier.clear();
        respawnIn.clear();
        suddenDeath = false;
        teams = Math.max(2, Math.min(4, players.size()));
        java.util.Collections.shuffle(players);
        for (int i = 0; i < players.size(); i++) teamOf.put(players.get(i).getUniqueId(), Team.values()[i % teams]);
        for (int i = 0; i < 4; i++) bed.put(Team.values()[i], i < teams);
        for (Team t : Team.values()) {
            if (i(t) >= teams) {
                // Unused islands: no bed.
                bedFoot(t).setType(Material.AIR, false);
                bedHead(t).setType(Material.AIR, false);
                continue;
            }
            Location shop = new Location(world, t.cx() - 3 * t.oz() + 0.5, Y + 1, t.cz() + 3 * t.ox() + 0.5);
            world.spawn(shop, Villager.class, v -> {
                v.setAI(false);
                // Not setInvulnerable: Paper would then drop clicks before plugins see them. Damage is cancelled instead.
                v.setSilent(true);
                v.setPersistent(false);
                v.setCollidable(false);
                v.customName(Component.text("Shop (click me)", NamedTextColor.GOLD, TextDecoration.BOLD));
                v.setCustomNameVisible(true);
                v.addScoreboardTag("arcade-npc");
            });
        }
        for (Player p : players) {
            Team t = teamOf.get(p.getUniqueId());
            respawn(p);
            p.sendMessage(Component.text("You are on the ", NamedTextColor.GRAY).append(Component.text(t.label + " team", t.text, TextDecoration.BOLD))
                .append(Component.text(". Protect your bed and break the others'. Spend iron and gold at the villager.", NamedTextColor.GRAY)));
        }
    }

    private static int i(Team t) { return t.ordinal(); }

    private void respawn(Player p) {
        Team t = teamOf.get(p.getUniqueId());
        reset(p, GameMode.SURVIVAL);
        p.teleport(teamSpawn(t));
        kit(p, t);
    }

    private void kit(Player p, Team t) {
        int tier = armorTier.getOrDefault(p.getUniqueId(), 0);
        PlayerInventory inv = p.getInventory();
        inv.setHelmet(dyed(Material.LEATHER_HELMET, t));
        inv.setChestplate(dyed(Material.LEATHER_CHESTPLATE, t));
        Material[] legs = {Material.LEATHER_LEGGINGS, Material.CHAINMAIL_LEGGINGS, Material.IRON_LEGGINGS, Material.DIAMOND_LEGGINGS};
        Material[] boots = {Material.LEATHER_BOOTS, Material.CHAINMAIL_BOOTS, Material.IRON_BOOTS, Material.DIAMOND_BOOTS};
        inv.setLeggings(tier == 0 ? dyed(legs[0], t) : new ItemStack(legs[tier]));
        inv.setBoots(tier == 0 ? dyed(boots[0], t) : new ItemStack(boots[tier]));
        inv.addItem(new ItemStack(Material.WOODEN_SWORD));
    }

    private static ItemStack dyed(Material m, Team t) {
        ItemStack it = new ItemStack(m);
        if (it.getItemMeta() instanceof LeatherArmorMeta meta) {
            meta.setColor(t.armor);
            it.setItemMeta(meta);
        }
        return it;
    }

    @Override
    void tick(boolean fullSecond) {
        super.tick(fullSecond);
        if (state != State.PLAYING) return;
        ticks++;
        // Generators: iron every second, gold every 6 seconds, diamonds every 30 seconds.
        for (Team t : Team.values()) {
            if (i(t) >= teams) continue;
            Location gen = new Location(world, t.cx() + 5 * t.ox() + 0.5, Y + 1.2, t.cz() + 5 * t.oz() + 0.5);
            if (ticks % 2 == 0) drop(gen, Material.IRON_INGOT, 48);
            if (ticks % 12 == 0) drop(gen, Material.GOLD_INGOT, 16);
        }
        if (ticks % 60 == 0) {
            drop(new Location(world, 0.5, Y + 1.2, 4.5), Material.DIAMOND, 4);
            drop(new Location(world, 0.5, Y + 1.2, -3.5), Material.DIAMOND, 4);
        }
        if (!fullSecond) return;
        // Respawn timers.
        for (var e : new ArrayList<>(respawnIn.entrySet())) {
            Player p = plugin.getServer().getPlayer(e.getKey());
            if (p == null) { respawnIn.remove(e.getKey()); continue; }
            int left = e.getValue() - 1;
            if (left <= 0) {
                respawnIn.remove(e.getKey());
                respawn(p);
            } else {
                respawnIn.put(e.getKey(), left);
                title(p, "Respawning in " + left, NamedTextColor.YELLOW, "Your bed is still standing");
            }
        }
        if (!suddenDeath && System.currentTimeMillis() - roundStart > SUDDEN_DEATH_MIN * 60_000L) {
            suddenDeath = true;
            for (Team t : Team.values()) {
                if (Boolean.TRUE.equals(bed.get(t))) destroyBed(t, null);
            }
            broadcast(Component.text("Sudden death! All beds are gone; nobody respawns now.", NamedTextColor.RED, TextDecoration.BOLD));
        }
    }

    private void drop(Location at, Material m, int cap) {
        int near = 0;
        for (Entity e : world.getNearbyEntities(at, 2, 2, 2)) {
            if (e instanceof Item it && it.getItemStack().getType() == m) near += it.getItemStack().getAmount();
        }
        if (near >= cap) return;
        Item it = world.dropItem(at, new ItemStack(m));
        it.setVelocity(new Vector(0, 0, 0));
    }

    // ---- beds ----

    private Team bedOwner(Block b) {
        for (Team t : Team.values()) {
            if (b.equals(bedFoot(t)) || b.equals(bedHead(t))) return t;
        }
        return null;
    }

    private void destroyBed(Team t, Player by) {
        bed.put(t, false);
        bedFoot(t).setType(Material.AIR, false);
        bedHead(t).setType(Material.AIR, false);
        if (by != null) {
            broadcast(Component.text(t.label + "'s bed was destroyed by " + by.getName() + "!", t.text, TextDecoration.BOLD));
        }
        for (Player p : players()) {
            if (teamOf.get(p.getUniqueId()) == t) {
                title(p, "Bed destroyed!", NamedTextColor.RED, "You won't respawn any more");
                sound(p, "entity.wither.death", 1f);
            } else {
                sound(p, "entity.ender_dragon.growl", 1.2f);
            }
        }
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onBedBreak(BlockBreakEvent e) {
        if (state != State.PLAYING || !Tag.BEDS.isTagged(e.getBlock().getType())) return;
        Team owner = bedOwner(e.getBlock());
        Team mine = teamOf.get(e.getPlayer().getUniqueId());
        if (owner == null || mine == null || !alive.contains(e.getPlayer().getUniqueId())) return;
        e.setCancelled(true);
        if (owner == mine) {
            e.getPlayer().sendMessage(Component.text("You can't break your own bed!", NamedTextColor.RED));
            return;
        }
        destroyBed(owner, e.getPlayer());
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onUseBed(PlayerInteractEvent e) {
        if (e.getAction() == Action.RIGHT_CLICK_BLOCK && e.getClickedBlock() != null && Tag.BEDS.isTagged(e.getClickedBlock().getType())) {
            e.setCancelled(true);   // no sleeping or exploding beds
        }
    }

    // ---- shop ----

    private static final class Shop implements InventoryHolder {
        Inventory inv;
        @Override public Inventory getInventory() { return inv; }
    }

    private void openShop(Player p) {
        Team t = teamOf.get(p.getUniqueId());
        if (t == null || state != State.PLAYING || !alive.contains(p.getUniqueId())) return;
        Shop holder = new Shop();
        Inventory inv = Bukkit.createInventory(holder, 27, Component.text("Shop - pay with iron, gold, diamonds"));
        holder.inv = inv;
        for (int n = 0; n < offers.size(); n++) {
            Offer o = offers.get(n);
            ItemStack shown = shopItem(o, t).clone();
            var meta = shown.getItemMeta();
            List<Component> lore = new ArrayList<>();
            String money = o.currency() == Material.IRON_INGOT ? "iron" : o.currency() == Material.GOLD_INGOT ? "gold" : "diamonds";
            NamedTextColor c = o.currency() == Material.IRON_INGOT ? NamedTextColor.WHITE : o.currency() == Material.GOLD_INGOT ? NamedTextColor.GOLD : NamedTextColor.AQUA;
            lore.add(Component.text("Cost: " + o.cost() + " " + money, c).decoration(TextDecoration.ITALIC, false));
            meta.lore(lore);
            shown.setItemMeta(meta);
            inv.setItem(shopSlot(n), shown);
        }
        p.openInventory(inv);
    }

    /** Seven offers per row, leaving the outer columns empty. */
    private static int shopSlot(int n) { return (n / 7) * 9 + 1 + n % 7; }

    private int slotOffer(int slot) {
        for (int n = 0; n < offers.size(); n++) if (shopSlot(n) == slot) return n;
        return -1;
    }

    /** Wool comes in the buyer's team colour. */
    private static ItemStack shopItem(Offer o, Team t) {
        if (o.item().getType() == Material.WHITE_WOOL) return new ItemStack(t.wool, o.item().getAmount());
        return o.item();
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onShopClick(InventoryClickEvent e) {
        if (!(e.getView().getTopInventory().getHolder() instanceof Shop)) return;
        e.setCancelled(true);
        if (!(e.getWhoClicked() instanceof Player p) || e.getClickedInventory() != e.getView().getTopInventory()) return;
        int n = slotOffer(e.getSlot());
        if (n < 0) return;
        Offer o = offers.get(n);
        Team t = teamOf.get(p.getUniqueId());
        if (t == null) return;
        if (o.armorTier() > 0 && armorTier.getOrDefault(p.getUniqueId(), 0) >= o.armorTier()) {
            p.sendMessage(Component.text("You already have that armour or better.", NamedTextColor.RED));
            return;
        }
        if (!p.getInventory().containsAtLeast(new ItemStack(o.currency()), o.cost())) {
            p.sendMessage(Component.text("Not enough " + (o.currency() == Material.IRON_INGOT ? "iron" : o.currency() == Material.GOLD_INGOT ? "gold" : "diamonds") + ".", NamedTextColor.RED));
            sound(p, "entity.villager.no", 1f);
            return;
        }
        p.getInventory().removeItem(new ItemStack(o.currency(), o.cost()));
        if (o.armorTier() > 0) {
            armorTier.put(p.getUniqueId(), o.armorTier());
            Material[] legs = {Material.LEATHER_LEGGINGS, Material.CHAINMAIL_LEGGINGS, Material.IRON_LEGGINGS, Material.DIAMOND_LEGGINGS};
            Material[] boots = {Material.LEATHER_BOOTS, Material.CHAINMAIL_BOOTS, Material.IRON_BOOTS, Material.DIAMOND_BOOTS};
            p.getInventory().setLeggings(new ItemStack(legs[o.armorTier()]));
            p.getInventory().setBoots(new ItemStack(boots[o.armorTier()]));
        } else {
            ItemStack bought = shopItem(o, t).clone();
            if (bought.getType().name().endsWith("_SWORD")) p.getInventory().remove(Material.WOODEN_SWORD);
            for (ItemStack left : p.getInventory().addItem(bought).values()) world.dropItem(p.getLocation(), left);
        }
        sound(p, "entity.experience_orb.pickup", 1.5f);
    }

    @Override
    void npcClicked(Player p, Entity npc) {
        if (npc instanceof Villager) openShop(p);
    }

    @EventHandler
    public void onShopDrag(InventoryDragEvent e) {
        if (e.getView().getTopInventory().getHolder() instanceof Shop) e.setCancelled(true);
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onShopkeeper(PlayerInteractEntityEvent e) {
        if (!e.getRightClicked().getScoreboardTags().contains("arcade-npc")) return;
        e.setCancelled(true);
        openShop(e.getPlayer());
    }

    // ---- rules ----

    @Override
    boolean canHurt(Player victim, Player attacker) {
        if (!super.canHurt(victim, attacker) || respawnIn.containsKey(victim.getUniqueId())) return false;
        return attacker == null || teamOf.get(attacker.getUniqueId()) != teamOf.get(victim.getUniqueId());
    }

    @Override
    boolean canPlace(Player p, Block b) {
        if (state != State.PLAYING || !alive.contains(p.getUniqueId()) || respawnIn.containsKey(p.getUniqueId())) return false;
        if (b.getY() > Y + 20 || b.getY() < Y - 15) return false;
        // Keep generators and spawn pads clear.
        for (Team t : Team.values()) {
            int gx = t.cx() + 5 * t.ox(), gz = t.cz() + 5 * t.oz();
            if (Math.abs(b.getX() - gx) <= 1 && Math.abs(b.getZ() - gz) <= 1) return false;
            if (Math.abs(b.getX() - t.cx()) <= 1 && Math.abs(b.getZ() - t.cz()) <= 1 && b.getY() <= Y + 2) return false;
        }
        return true;
    }

    /** Only blocks placed by players can be broken (beds are handled separately). */
    @Override
    boolean canBreak(Player p, Block b) {
        return state == State.PLAYING && alive.contains(p.getUniqueId()) && placed.contains(Build.key(b));
    }

    @Override
    boolean canDrop(Player p) { return state == State.PLAYING && alive.contains(p.getUniqueId()); }

    @Override
    void died(Player p, Player killer, boolean fell) {
        UUID id = p.getUniqueId();
        Team t = teamOf.get(id);
        if (!alive.contains(id) || t == null) {
            p.teleport(spawn());
            return;
        }
        // The killer takes the victim's iron, gold and diamonds.
        if (killer != null) {
            for (Material m : new Material[] {Material.IRON_INGOT, Material.GOLD_INGOT, Material.DIAMOND}) {
                int n = 0;
                for (ItemStack it : p.getInventory().getContents()) if (it != null && it.getType() == m) n += it.getAmount();
                if (n > 0) killer.getInventory().addItem(new ItemStack(m, n));
            }
            sound(killer, "entity.experience_orb.pickup", 1f);
        }
        boolean canRespawn = Boolean.TRUE.equals(bed.get(t));
        String how = killer != null ? (fell ? " was knocked into the void by " : " was killed by ") + killer.getName()
            : fell ? " fell into the void" : " died";
        broadcast(Component.text(p.getName(), t.text).append(Component.text(how + (canRespawn ? "." : ". FINAL KILL!"), NamedTextColor.GRAY)));
        if (canRespawn) {
            reset(p, GameMode.SPECTATOR);
            p.teleport(new Location(world, t.cx() + 0.5, Y + 12, t.cz() + 0.5, 0, 60));
            respawnIn.put(id, 5);
        } else {
            spectate(p);
            title(p, "Eliminated", NamedTextColor.RED, "Watch the rest, then play the next round");
        }
    }

    @Override
    void left(Player p) {
        super.left(p);
        respawnIn.remove(p.getUniqueId());
    }

    private boolean teamAlive(Team t) {
        for (UUID id : alive) if (teamOf.get(id) == t) return true;
        return false;
    }

    @Override
    String winner() {
        Team last = null;
        int standing = 0;
        for (Team t : Team.values()) {
            if (i(t) < teams && teamAlive(t)) { last = t; standing++; }
        }
        if (standing > 1) return null;
        return last == null ? "" : last.label + " team";
    }

    @Override
    void cleanUp() {
        respawnIn.clear();
        for (Entity e : world.getEntities()) if (e.getScoreboardTags().contains("arcade-npc")) e.remove();
    }

    @Override
    void shutdown() {
        if (world != null) cleanUp();
    }

    @Override
    String statusLine(Player p) {
        Team t = teamOf.get(p.getUniqueId());
        if (t == null) return "";
        StringBuilder beds = new StringBuilder();
        for (Team x : Team.values()) {
            if (i(x) >= teams) continue;
            beds.append(x.label.charAt(0)).append(Boolean.TRUE.equals(bed.get(x)) ? "✔ " : (teamAlive(x) ? "✘ " : "- "));
        }
        return t.label + " team   Beds: " + beds.toString().trim();
    }

    @Override
    void command(CommandSender sender, String command, String[] args) {
        if (command.equals("shop") && sender instanceof Player p) {
            Team t = teamOf.get(p.getUniqueId());
            if (t != null && p.getLocation().distance(teamSpawn(t)) < 10) openShop(p);
            else p.sendMessage(Component.text("Go to your island's villager to shop.", NamedTextColor.RED));
            return;
        }
        super.command(sender, command, args);
    }
}
