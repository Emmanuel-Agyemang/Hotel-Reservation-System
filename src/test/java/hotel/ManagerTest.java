package hotel;

import hotel.exception.RoomNotAvailableException;
import hotel.exception.ValidationException;
import hotel.model.Guest;
import hotel.model.Reservation;
import hotel.model.ReservationStatus;
import hotel.model.Role;
import hotel.model.Room;
import hotel.model.RoomStatus;
import hotel.model.RoomType;
import hotel.model.UserAccount;
import hotel.service.AuthenticationManager;
import hotel.service.GuestManager;
import hotel.service.ReservationManager;
import hotel.service.RoomManager;
import hotel.storage.FileDataStore;

import java.nio.file.*;
import java.time.*;

public class ManagerTest {
    interface Action {
        void run() throws Exception;
    }

    static void check(boolean b) {
        if (!b) throw new AssertionError();
    }

    static void rejects(Action a, Class<? extends Exception> type) throws Exception {
        try {
            a.run();
        } catch (Exception e) {
            if (type.isInstance(e)) return;
            throw e;
        }
        throw new AssertionError("Expected " + type);
    }

    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("hotel-manager");
        Path file = dir.resolve("data.bin");
        try {
            FileDataStore s = new FileDataStore(file);
            GuestManager g = new GuestManager(s);
            AuthenticationManager a = new AuthenticationManager(s);
            RoomManager m = new RoomManager(s);
            ReservationManager r = new ReservationManager(s, m);
            a.register("Alice", "alice@example.com", "1234567890", "password1");
            a.register("Bob", "bob@example.com", "1234567891", "password2");
            UserAccount alice = a.login("ALICE@example.com", "password1"),
                    bob = a.login("bob@example.com", "password2");
            rejects(() -> a.login("alice@example.com", "wrong"), ValidationException.class);
            rejects(
                    () -> a.register("A", "alice@example.com", "1234567890", "password1"),
                    ValidationException.class);
            a.provisionStaff("admin@example.com", "password3", Role.ADMINISTRATOR);
            UserAccount admin = a.login("admin@example.com", "password3");
            a.provisionStaff("staff@example.com", "password4", Role.STAFF);
            UserAccount staff = a.login("staff@example.com", "password4");
            rejects(
                    () -> m.addRoom(new Room(999, RoomType.SINGLE, 10, 1), alice),
                    ValidationException.class);
            rejects(() -> g.searchGuests("", alice), ValidationException.class);
            rejects(() -> r.checkOut("missing", alice), ValidationException.class);
            Guest guest = g.findGuest(alice.getGuestId());
            m.addRoom(new Room(101, RoomType.SINGLE, 100, 1), admin);
            LocalDate today = LocalDate.now(),
                    tomorrow = today.plusDays(1),
                    later = today.plusDays(2);
            rejects(
                    () -> r.makeReservation(guest, 101, today, tomorrow, bob),
                    ValidationException.class);
            rejects(
                    () -> r.makeReservation(guest, 101, today, tomorrow, null),
                    ValidationException.class);
            check(r.searchAvailable(today, tomorrow, null, 100, alice).size() == 1);
            Reservation first = r.makeReservation(guest, 101, today, tomorrow, alice);
            rejects(
                    () -> r.makeReservation(guest, 101, today, tomorrow, alice),
                    RoomNotAvailableException.class);
            Reservation next = r.makeReservation(guest, 101, tomorrow, later, alice);
            rejects(
                    () -> r.cancelReservation(next.getReservationId(), bob),
                    ValidationException.class);
            rejects(() -> m.removeRoom(101, admin), ValidationException.class);
            rejects(
                    () -> m.setRoomStatus(101, RoomStatus.MAINTENANCE, admin),
                    ValidationException.class);
            m.editRoom(new Room(101, RoomType.DOUBLE, 200, 2), admin);
            check(first.calculateTotal() == 100);
            rejects(() -> r.checkIn(first.getReservationId(), alice), ValidationException.class);
            m.findRoom(101).setStatus(RoomStatus.OCCUPIED);
            rejects(() -> r.checkIn(first.getReservationId(), staff), ValidationException.class);
            check(first.getStatus() == ReservationStatus.CONFIRMED);
            m.findRoom(101).setStatus(RoomStatus.AVAILABLE);
            r.checkIn(first.getReservationId(), staff);
            check(m.findRoom(101).getStatus() == RoomStatus.OCCUPIED);
            check(r.getFinalBill(first.getReservationId(), staff) == 100);
            r.checkOut(first.getReservationId(), staff);
            check(m.findRoom(101).getStatus() == RoomStatus.AVAILABLE);
            r.cancelReservation(next.getReservationId(), alice);
            check(r.isRoomFree(101, tomorrow, later));
            check(r.getHistory(bob, null, 0, null, null).isEmpty());
            check(r.getHistory(alice, null, 0, null, null).size() == 2);
            g.saveGuest(
                    new Guest(
                            guest.getGuestId(),
                            "Alice Updated",
                            guest.getEmail(),
                            guest.getPhone()),
                    false,
                    staff);
            check(first.getGuest().getName().equals("Alice Updated"));
            m.setRoomStatus(101, RoomStatus.MAINTENANCE, admin);
            check(!r.isRoomFree(101, tomorrow, later));
            m.removeRoom(101, admin);
            check(m.getAllRooms().isEmpty());
            FileDataStore loaded = new FileDataStore(file);
            loaded.loadAll();
            check(loaded.getReservations().size() == 2 && loaded.getRooms().get(101).isRetired());
            FileDataStore fail =
                    new FileDataStore(dir.resolve("failure")) {
                        public void saveAll() {
                            throw new IllegalStateException("simulated failure");
                        }
                    };
            RoomManager fm = new RoomManager(fail);
            fail.getAccounts().put(admin.getEmail(), admin);
            rejects(
                    () -> fm.addRoom(new Room(2, RoomType.SINGLE, 10, 1), admin),
                    IllegalStateException.class);
            check(fm.getAllRooms().isEmpty());
            System.out.println("Manager integration tests passed");
        } finally {
            Files.deleteIfExists(file);
            Files.deleteIfExists(dir);
        }
    }
}
