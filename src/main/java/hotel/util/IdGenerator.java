package hotel.util;

import java.util.UUID;

/**
 * Creates short, readable IDs that staff can type, such as {@code R-3F9A1C} or {@code G-0B7D42}.
 */
public final class IdGenerator {
    private IdGenerator() {}

    /** Returns the prefix, a dash and six random hexadecimal characters in upper case. */
    public static String newId(String prefix) {
        return prefix
                + "-"
                + UUID.randomUUID().toString().replace("-", "").substring(0, 6).toUpperCase();
    }
}
