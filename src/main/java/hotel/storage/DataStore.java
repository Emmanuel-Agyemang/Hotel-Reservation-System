package hotel.storage;

import hotel.model.Guest;
import hotel.model.Reservation;
import hotel.model.Room;
import hotel.model.UserAccount;

import java.util.Map;

/**
 * The shared application state and how it is saved. All managers receive the same DataStore, so
 * they always see the same guests, accounts, rooms and reservations. Another implementation (JSON,
 * a database) could replace {@link FileDataStore} without changing the managers.
 */
public interface DataStore {
    Map<String, Guest> getGuests();

    Map<String, UserAccount> getAccounts();

    Map<Integer, Room> getRooms();

    Map<String, Reservation> getReservations();

    /** Writes everything to permanent storage; throws an unchecked exception if that fails. */
    void saveAll();

    /** Replaces the in-memory state with what was saved earlier (nothing if no data exists yet). */
    void loadAll();

    /**
     * Saves, and if saving fails runs {@code undo} to restore the in-memory change before
     * rethrowing, so memory never holds data that is missing from disk.
     */
    default void saveOrUndo(Runnable undo) {
        try {
            saveAll();
        } catch (RuntimeException e) {
            undo.run();
            throw e;
        }
    }
}
