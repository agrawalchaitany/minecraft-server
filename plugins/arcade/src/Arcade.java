package local.arcade;

import java.util.Locale;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.plugin.java.JavaPlugin;

/** Runs one built-in minigame, chosen by ARCADE_GAME: bedwars, skywars or kitpvp. */
public final class Arcade extends JavaPlugin {
    private Game game;

    @Override
    public void onEnable() {
        String which = System.getenv().getOrDefault("ARCADE_GAME", "").trim().toLowerCase(Locale.ROOT);
        game = switch (which) {
            case "bedwars" -> new BedWars(this);
            case "skywars" -> new SkyWars(this);
            case "kitpvp" -> new KitPvP(this);
            default -> null;
        };
        if (game == null) {
            getLogger().warning("ARCADE_GAME is '" + which + "'; set it to bedwars, skywars or kitpvp. No game is running.");
            return;
        }
        getServer().getPluginManager().registerEvents(game, this);
        // Worlds are ready one tick after plugins enable.
        getServer().getScheduler().runTask(this, () -> {
            game.init(getServer().getWorlds().get(0));
            getServer().getScheduler().runTaskTimer(this, game::halfSecond, 20, 10);
            getLogger().info(game.name() + " is ready");
        });
    }

    @Override
    public void onDisable() {
        if (game != null) game.shutdown();
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (game == null) {
            sender.sendMessage("No game is running on this server");
            return true;
        }
        game.command(sender, command.getName().toLowerCase(Locale.ROOT), args);
        return true;
    }
}
