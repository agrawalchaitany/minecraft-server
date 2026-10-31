package local.kartracing;

/**
 * A stadium-shaped race track centred on (0, 0): two straights of length {@code length} along x, joined by
 * half circles of radius {@code radius} (both measured on the centre line). Racers drive along the bottom
 * straight (z > 0) towards +x, i.e. anticlockwise when seen from above. No Bukkit types, so it can be tested.
 */
final class Track {
    final double length, radius, width;

    Track(double length, double radius, double width) {
        this.length = length;
        this.radius = radius;
        this.width = width;
    }

    double perimeter() { return 2 * length + 2 * Math.PI * radius; }

    /** Where the start/finish line is, as a distance along the centre line. */
    double startLine() { return length / 2; }

    /** Distance from the point to the nearest centre-line point of its section, negative on the infield side. */
    double radial(double x, double z) {
        double h = length / 2;
        if (Math.abs(x) <= h) return Math.abs(z) - radius;
        double cx = Math.signum(x) * h;
        return Math.hypot(x - cx, z) - radius;
    }

    boolean onTrack(double x, double z) { return Math.abs(radial(x, z)) <= width / 2; }

    /** Distance along the centre line, in [0, perimeter), of the point nearest to (x, z). */
    double progress(double x, double z) {
        double h = length / 2, r = radius;
        if (Math.abs(x) <= h) {
            return z >= 0 ? x + h : length + Math.PI * r + (h - x);
        }
        if (x > h) {
            double theta = Math.atan2(x - h, z);                 // 0 at the bottom, pi at the top
            return length + Math.max(0, theta) * r;
        }
        double theta = Math.atan2(-(x + h), -z);                 // 0 at the top, pi at the bottom
        return 2 * length + Math.PI * r + Math.max(0, theta) * r;
    }

    /** Distance after the start line, in [0, perimeter). */
    double lapProgress(double x, double z) {
        double p = perimeter();
        return ((progress(x, z) - startLine()) % p + p) % p;
    }

    /** Which quarter of the lap (0-3) the point is in, counted from the start line. */
    int sector(double x, double z) {
        return Math.min(3, (int) (4 * lapProgress(x, z) / perimeter()));
    }

    /** {x, z, yaw} on the centre line at distance s, with yaw facing the driving direction (Minecraft degrees). */
    double[] point(double s) {
        double p = perimeter(), h = length / 2, r = radius;
        s = (s % p + p) % p;
        double x, z, dx, dz;
        if (s < length) {
            x = s - h; z = r; dx = 1; dz = 0;
        } else if (s < length + Math.PI * r) {
            double t = (s - length) / r;
            x = h + r * Math.sin(t); z = r * Math.cos(t); dx = Math.cos(t); dz = -Math.sin(t);
        } else if (s < 2 * length + Math.PI * r) {
            x = h - (s - length - Math.PI * r); z = -r; dx = -1; dz = 0;
        } else {
            double t = (s - 2 * length - Math.PI * r) / r;
            x = -h - r * Math.sin(t); z = -r * Math.cos(t); dx = -Math.cos(t); dz = Math.sin(t);
        }
        return new double[] {x, z, Math.toDegrees(Math.atan2(-dx, dz))};
    }

    /**
     * Lap counting for one racer. Racers start just behind the line; a lap only counts after passing the
     * four quarters of the track in order, so driving backwards over the line never counts.
     */
    static final class Laps {
        int crossings;      // times the line was crossed going forward; lap N is driven after crossing N
        int lastSector = 3; // starting behind the line, in the last quarter

        /**
         * Updates with the racer's current sector; returns true when the line was just crossed going forward.
         * Moving back a sector is tracked too, so reversing over the line takes the lap away again.
         */
        boolean update(int sector) {
            if (sector == (lastSector + 1) % 4) {
                boolean crossed = lastSector == 3;
                lastSector = sector;
                if (crossed) crossings++;
                return crossed;
            }
            if (sector == (lastSector + 3) % 4) {
                if (lastSector == 0) crossings--;
                lastSector = sector;
            }
            return false;
        }

        /** Total distance driven, for ranking racers who have not finished. */
        double distance(double lapProgress, double perimeter) {
            return crossings == 0 ? lapProgress - perimeter : (crossings - 1) * perimeter + lapProgress;
        }
    }
}
