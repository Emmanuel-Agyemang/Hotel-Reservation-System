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

import java.nio.file.Path;
import java.time.LocalDate;
import java.util.List;

/**
 * Booking rules that the other tests do not cover: the "active" definition, overdue stays blocking
 * a room, who may book, and history filters. Run with {@code java -ea -cp out
 * hotel.BookingRulesTest}.
 */
public class BookingRulesTest {
    /** A store that keeps everything in memory. */
    static class MemoryStore extends FileDataStore {
        MemoryStore() {
            super(Path.of("unused"));
        }

        @Override
        public void saveAll() {}
    }

    interface Action {
        void run() throws Exception;
    }

    static int checks;

    static void check(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
        checks++;
    }

    static void rejects(Action action, Class<? extends Exception> type) throws Exception {
        try {
            action.run();
        } catch (Exception e) {
            if (type.isInstance(e)) {
                checks++;
                return;
            }
            throw e;
        }
        throw new AssertionError("Expected " + type.getSimpleName());
    }

    public static void main(String[] args) throws Exception {
        MemoryStore store = new MemoryStore();
        GuestManager guests = new GuestManager(store);
        RoomManager rooms = new RoomManager(store);
        AuthenticationManager auth = new AuthenticationManager(store);
        ReservationManager reservations = new ReservationManager(store, rooms);

        auth.provisionStaff("admin@example.com", "password1", Role.ADMINISTRATOR);
        auth.provisionStaff("staff@example.com", "password1", Role.STAFF);
        auth.register("Alice", "alice@example.com", "1234567890", "password1");
        auth.register("Bob", "bob@example.com", "1234567891", "password1");
        UserAccount admin = auth.login("admin@example.com", "password1");
        UserAccount staff = auth.login("staff@example.com", "password1");
        UserAccount alice = auth.login("alice@example.com", "password1");
        UserAccount bob = auth.login("bob@example.com", "password1");
        Guest aliceGuest = guests.findGuest(alice.getGuestId());
        Guest bobGuest = guests.findGuest(bob.getGuestId());
        rooms.addRoom(new Room(101, RoomType.SINGLE, 100, 1), admin);
        rooms.addRoom(new Room(102, RoomType.DOUBLE, 150, 2), admin);
        LocalDate today = LocalDate.now();

        // --- isActive: a stay counts while a guest is in the room or the stay has not ended
        Room room101 = rooms.findRoom(101);
        Reservation upcoming = new Reservation(aliceGuest, room101, today, today.plusDays(2), 100);
        check(upcoming.isActive(today), "future CONFIRMED reservation is active");
        Reservation ended =
                new Reservation(aliceGuest, room101, today.minusDays(3), today.minusDays(1), 100);
        check(!ended.isActive(today), "CONFIRMED reservation that already ended is not active");
        ended.restoreStatus(ReservationStatus.CHECKED_IN);
        check(ended.isActive(today), "a guest still checked in keeps the reservation active");
        upcoming.cancel();
        check(!upcoming.isActive(today), "cancelled reservation is not active");

        // --- an overdue checked-in guest keeps blocking the room until check-out
        store.getReservations().put(ended.getReservationId(), ended);
        room101.setStatus(RoomStatus.OCCUPIED);
        check(
                !reservations.isRoomFree(101, today.plusDays(5), today.plusDays(6)),
                "overdue stay blocks room");
        check(
                reservations.isRoomFree(102, today.plusDays(5), today.plusDays(6)),
                "other rooms unaffected");
        reservations.checkOut(ended.getReservationId(), staff);
        check(
                reservations.isRoomFree(101, today.plusDays(5), today.plusDays(6)),
                "check-out frees the room");

        // --- who may book
        LocalDate tomorrow = today.plusDays(1);
        rejects(
                () -> reservations.makeReservation(aliceGuest, 102, today, tomorrow, admin),
                ValidationException.class);
        rejects(
                () -> reservations.makeReservation(bobGuest, 102, today, tomorrow, alice),
                ValidationException.class);
        Reservation byStaff = reservations.makeReservation(bobGuest, 102, today, tomorrow, staff);
        check(byStaff.getGuest() == bobGuest, "staff may book for any guest");
        rejects(
                () -> reservations.makeReservation(aliceGuest, 102, today, tomorrow, alice),
                RoomNotAvailableException.class);
        rejects(
                () -> reservations.makeReservation(aliceGuest, 999, today, tomorrow, alice),
                RoomNotAvailableException.class);

        // --- search: price and type filters, maximum price must be positive
        List<Room> cheap =
                reservations.searchAvailable(
                        today.plusDays(10), today.plusDays(11), null, 120, alice);
        check(
                cheap.size() == 1 && cheap.get(0).getRoomNumber() == 101,
                "only room 101 costs 120 or less");
        List<Room> doubles =
                reservations.searchAvailable(
                        today.plusDays(10), today.plusDays(11), RoomType.DOUBLE, 1000, alice);
        check(doubles.size() == 1 && doubles.get(0).getRoomNumber() == 102, "type filter");
        rejects(
                () -> reservations.searchAvailable(today, tomorrow, null, 0, alice),
                ValidationException.class);
        rejects(
                () -> reservations.searchAvailable(today, tomorrow, null, 100, admin),
                ValidationException.class);

        // --- history: guests see only their own; staff can filter
        List<Reservation> aliceView =
                reservations.getHistory(alice, bobGuest.getGuestId(), 0, null, null);
        check(
                aliceView.size() == 1 && aliceView.get(0).getGuest() == aliceGuest,
                "a guest cannot see another guest's reservations by passing their ID");
        check(
                reservations.getHistory(bob, null, 0, null, null).size() == 1,
                "bob sees his one reservation");
        check(
                reservations.getHistory(staff, null, 0, null, null).size() == 2,
                "staff sees all reservations");
        check(reservations.getHistory(staff, null, 102, null, null).size() == 1, "room filter");
        check(
                reservations.getHistory(admin, bobGuest.getGuestId(), 0, null, null).size() == 1,
                "guest ID filter");
        check(
                reservations.getHistory(staff, null, 0, today.plusDays(30), null).isEmpty(),
                "date filter");
        rejects(
                () -> reservations.getHistory(staff, null, 0, today.plusDays(2), today.plusDays(1)),
                ValidationException.class);

        System.out.println(checks + " booking-rule checks passed");
    }
}
