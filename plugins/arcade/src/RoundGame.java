package local.arcade;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;

/**
 * Round-based game: players wait in a glass room above the map, a countdown starts once enough are there,
 * the round is played, the winner is announced, and the map resets for the next round.
 */
abstract class RoundGame extends Game {
    protected enum State { WAITING, COUNTDOWN, PLAYING, ENDING }

    protected static final int WAIT_Y = 120;
    protected State state = State.WAITING;
    protected final Set<UUID> alive = new LinkedHashSet<>();
    protected long roundStart;
    private int seconds;
    private boolean forced;

    RoundGame(Arcade plugin) { super(plugin); }

    abstract int minPlayers();

    abstract int maxPlayers();

    /** Seconds before the round is called a draw. */
    int roundSeconds() { return 15 * 60; }

    /** Puts the players on the map. They are already reset and in `alive`. */
    abstract void startRound(List<Player> players);

    /** The winner's name once the round is decided, "" for a draw, or null while it is still going. */
    abstract String winner();

    /** Extra clean-up after a round, before the map is rebuilt. */
    void cleanUp() {}

    /** The status line for players in the round. */
    abstract String statusLine(Player p);

    @Override
    Location spawn() { return new Location(world, 0.5, WAIT_Y + 1, 0.5); }

    @Override
    void init(org.bukkit.World w) {
        super.init(w);
        buildWaitingRoom();
    }

    private void buildWaitingRoom() {
        build.box(-5, WAIT_Y, -5, 5, WAIT_Y, 5, Material.WHITE_STAINED_GLASS);
        build.set(0, WAIT_Y, 0, Material.SEA_LANTERN);
        for (int y = WAIT_Y + 1; y <= WAIT_Y + 3; y++) {
            for (int i = -6; i <= 6; i++) {
                build.set(i, y, -6, Material.BARRIER);
                build.set(i, y, 6, Material.BARRIER);
                build.set(-6, y, i, Material.BARRIER);
                build.set(6, y, i, Material.BARRIER);
            }
        }
    }

    protected void toWaitingRoom(Player p) {
        reset(p, GameMode.ADVENTURE);
        p.teleport(spawn());
    }

    /** Out of the round: watch until it ends. */
    protected void spectate(Player p) {
        alive.remove(p.getUniqueId());
        reset(p, GameMode.SPECTATOR);
        p.teleport(new Location(world, 0.5, 95, 0.5, 0, 60));
    }

    @Override
    void tick(boolean fullSecond) {
        if (!fullSecond) return;
        List<Player> online = players();
        switch (state) {
            case WAITING -> {
                if (online.size() >= minPlayers() || (forced && !online.isEmpty())) {
                    state = State.COUNTDOWN;
                    seconds = forced ? 3 : 20;
                } else {
                    for (Player p : online) bar(p, "Waiting for players: " + online.size() + "/" + minPlayers()
                        + " needed to start", NamedTextColor.YELLOW);
                }
            }
            case COUNTDOWN -> {
                if (online.isEmpty() || (online.size() < minPlayers() && !forced)) {
                    state = State.WAITING;
                    broadcast(Component.text("Not enough players; waiting for more.", NamedTextColor.RED));
                    return;
                }
                if (online.size() >= maxPlayers()) seconds = Math.min(seconds, 10);
                for (Player p : online) {
                    bar(p, name() + " starts in " + seconds + "s - " + online.size() + "/" + maxPlayers() + " players", NamedTextColor.YELLOW);
                    if (seconds <= 5) {
                        title(p, String.valueOf(seconds), NamedTextColor.YELLOW, name());
                        sound(p, "block.note_block.hat", 1f);
                    }
                }
                if (--seconds <= 0) begin(online);
            }
            case PLAYING -> {
                for (Player p : online) {
                    if (alive.contains(p.getUniqueId())) bar(p, statusLine(p), NamedTextColor.AQUA);
                    else bar(p, "Spectating - you'll play in the next round", NamedTextColor.GRAY);
                }
                String w = winner();
                if (w == null && System.currentTimeMillis() - roundStart > roundSeconds() * 1000L) w = "";
                if (w != null) finish(w);
            }
            case ENDING -> {
                if (--seconds <= 0) resetRound();
            }
        }
    }

    private void begin(List<Player> online) {
        forced = false;
        alive.clear();
        List<Player> playing = new ArrayList<>();
        for (Player p : online) {
            if (playing.size() >= maxPlayers()) {
                spectate(p);
                p.sendMessage(Component.text("The round is full; you're in the next one.", NamedTextColor.YELLOW));
                continue;
            }
            reset(p, GameMode.SURVIVAL);
            alive.add(p.getUniqueId());
            playing.add(p);
        }
        roundStart = System.currentTimeMillis();
        state = State.PLAYING;
        startRound(playing);
    }

    private void finish(String winner) {
        state = State.ENDING;
        seconds = 8;
        for (Player p : players()) {
            if (winner.isEmpty()) title(p, "Draw", NamedTextColor.YELLOW, "Nobody won this round");
            else title(p, winner + " wins!", NamedTextColor.GOLD, name());
            sound(p, "ui.toast.challenge_complete", 1f);
        }
        broadcast(Component.text(winner.isEmpty() ? "The round ended in a draw." : winner + " won the round!", NamedTextColor.GOLD));
    }

    private void resetRound() {
        cleanUp();
        removePlacedBlocks();
        clearGroundEntities();
        buildMap();
        alive.clear();
        state = State.WAITING;
        for (Player p : players()) toWaitingRoom(p);
    }

    @Override
    void joined(Player p) {
        if (state == State.PLAYING || state == State.ENDING) {
            spectate(p);
            p.sendMessage(Component.text("A round is being played; you're in the next one.", NamedTextColor.YELLOW));
        } else {
            toWaitingRoom(p);
            p.sendMessage(Component.text("Welcome to " + name() + "! The round starts when " + minPlayers()
                + " players are here. /lobby to leave.", NamedTextColor.AQUA));
        }
    }

    @Override
    void left(Player p) { alive.remove(p.getUniqueId()); }

    @Override
    boolean canHurt(Player victim, Player attacker) {
        return state == State.PLAYING && alive.contains(victim.getUniqueId())
            && (attacker == null || alive.contains(attacker.getUniqueId()));
    }

    @Override
    void command(CommandSender sender, String command, String[] args) {
        String sub = args.length > 0 ? args[0].toLowerCase(java.util.Locale.ROOT) : "";
        if (!command.equals("game")) {
            sender.sendMessage("That command is not used in " + name());
            return;
        }
        if (!sub.isEmpty() && !sender.hasPermission("arcade.admin")) {
            sender.sendMessage(Component.text("Only operators can do that", NamedTextColor.RED));
            return;
        }
        switch (sub) {
            case "start" -> {
                forced = true;
                if (state == State.COUNTDOWN) seconds = 1;
                sender.sendMessage("Starting now (even without enough players)");
            }
            case "stop" -> {
                if (state == State.PLAYING) finish("");
                sender.sendMessage("Round stopped");
            }
            case "rebuild" -> {
                if (state == State.PLAYING) finish("");
                buildMap();
                sender.sendMessage("Map rebuilt");
            }
            default -> sender.sendMessage(Component.text(name() + ": " + state.name().toLowerCase(java.util.Locale.ROOT)
                + ", " + alive.size() + " alive. Ops: /game start | stop | rebuild", NamedTextColor.AQUA));
        }
    }
}
