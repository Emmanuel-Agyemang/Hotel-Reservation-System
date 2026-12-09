package hotel.storage;

import hotel.model.Guest;
import hotel.model.Reservation;
import hotel.model.Room;
import hotel.model.UserAccount;

import java.io.IOException;
import java.io.ObjectInputFilter;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.io.Serializable;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Keeps all data in one binary file. A save writes a temporary file first and then moves it over
 * the real file, so a crash during saving cannot corrupt existing data. Only open files that this
 * application wrote: loading is restricted to the application's own classes by an input filter.
 */
public class FileDataStore implements DataStore {
    private static final String LOAD_FILTER =
            "maxdepth=30;maxrefs=1000000;maxbytes=100000000;java.base/*;"
                    + "hotel.storage.FileDataStore$Snapshot;hotel.model.*;!*";

    private final Path path;
    private final Map<String, Guest> guests = new LinkedHashMap<>();
    private final Map<String, UserAccount> accounts = new LinkedHashMap<>();
    private final Map<Integer, Room> rooms = new LinkedHashMap<>();
    private final Map<String, Reservation> reservations = new LinkedHashMap<>();

    public FileDataStore(Path path) {
        this.path = path.toAbsolutePath();
    }

    @Override
    public Map<String, Guest> getGuests() {
        return guests;
    }

    @Override
    public Map<String, UserAccount> getAccounts() {
        return accounts;
    }

    @Override
    public Map<Integer, Room> getRooms() {
        return rooms;
    }

    @Override
    public Map<String, Reservation> getReservations() {
        return reservations;
    }

    /** What is written to the file: the four maps together, so references between them survive. */
    private record Snapshot(
            Map<String, Guest> guests,
            Map<String, UserAccount> accounts,
            Map<Integer, Room> rooms,
            Map<String, Reservation> reservations)
            implements Serializable {
        private static final long serialVersionUID = 1L;
    }

    @Override
    public void saveAll() {
        Path temp = null;
        try {
            Files.createDirectories(path.getParent());
            temp = Files.createTempFile(path.getParent(), "hotel-", ".tmp");
            try (ObjectOutputStream out = new ObjectOutputStream(Files.newOutputStream(temp))) {
                out.writeObject(new Snapshot(guests, accounts, rooms, reservations));
            }
            Files.move(
                    temp,
                    path,
                    StandardCopyOption.ATOMIC_MOVE,
                    StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            throw new UncheckedIOException("Could not save hotel data", e);
        } finally {
            deleteQuietly(temp);
        }
    }

    @Override
    public void loadAll() {
        Snapshot snapshot;
        try (ObjectInputStream in = new ObjectInputStream(Files.newInputStream(path))) {
            in.setObjectInputFilter(ObjectInputFilter.Config.createFilter(LOAD_FILTER));
            Object value = in.readObject();
            if (!(value instanceof Snapshot loaded)) {
                throw new IOException("Unexpected data format");
            }
            snapshot = loaded;
        } catch (NoSuchFileException e) {
            return; // first run: nothing saved yet
        } catch (IOException e) {
            throw new UncheckedIOException("Could not load hotel data", e);
        } catch (ClassNotFoundException e) {
            throw new IllegalStateException("Incompatible hotel data", e);
        }
        guests.clear();
        guests.putAll(snapshot.guests());
        accounts.clear();
        accounts.putAll(snapshot.accounts());
        rooms.clear();
        rooms.putAll(snapshot.rooms());
        reservations.clear();
        reservations.putAll(snapshot.reservations());
    }

    private static void deleteQuietly(Path file) {
        if (file == null) {
            return;
        }
        try {
            Files.deleteIfExists(file);
        } catch (IOException ignored) {
            // nothing useful to do if the temporary file cannot be removed
        }
    }
}
