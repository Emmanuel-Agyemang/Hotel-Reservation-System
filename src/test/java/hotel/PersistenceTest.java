package hotel;

import hotel.model.Guest;
import hotel.model.Reservation;
import hotel.model.ReservationStatus;
import hotel.model.Role;
import hotel.model.Room;
import hotel.model.RoomType;
import hotel.model.UserAccount;
import hotel.storage.FileDataStore;

import java.io.UncheckedIOException;
import java.nio.file.*;
import java.time.LocalDate;

public class PersistenceTest {
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("hotel-test");
        Path file = dir.resolve("data.bin");
        try {
            FileDataStore a = new FileDataStore(file);
            a.loadAll();
            assert a.getRooms().isEmpty();
            Guest g = new Guest("G1", "Test Guest", "test@example.com", "1234567890");
            Room r = new Room(101, RoomType.SINGLE, 100, 1);
            Reservation b =
                    new Reservation(g, r, LocalDate.now(), LocalDate.now().plusDays(2), 100);
            a.getGuests().put("G1", g);
            a.getRooms().put(101, r);
            a.getAccounts()
                    .put(
                            g.getEmail(),
                            new UserAccount(g.getEmail(), "test-hash", Role.GUEST, "G1"));
            a.getReservations().put(b.getReservationId(), b);
            a.saveAll();
            FileDataStore c = new FileDataStore(file);
            c.loadAll();
            assert c.getGuests().size() == 1
                    && c.getAccounts().size() == 1
                    && c.getRooms().size() == 1;
            Reservation restored = c.getReservations().get(b.getReservationId());
            assert restored.calculateTotal() == 200;
            assert restored.getRoom() == c.getRooms().get(101);
            assert restored.getGuest() == c.getGuests().get("G1");
            restored.cancel();
            c.saveAll();
            a.loadAll();
            assert a.getReservations().get(b.getReservationId()).getStatus()
                    == ReservationStatus.CANCELLED;
            Files.writeString(file, "corrupt");
            try {
                a.loadAll();
                throw new AssertionError("Expected failure");
            } catch (UncheckedIOException expected) {
            }
            assert a.getRooms().size() == 1;
            Path blocked = dir.resolve("blocked");
            Files.createDirectory(blocked);
            try {
                new FileDataStore(blocked).saveAll();
                throw new AssertionError("Expected failure");
            } catch (UncheckedIOException expected) {
            }
            Files.delete(blocked);
            System.out.println("Persistence tests passed");
        } finally {
            Files.deleteIfExists(file);
            Files.deleteIfExists(dir);
        }
    }
}
