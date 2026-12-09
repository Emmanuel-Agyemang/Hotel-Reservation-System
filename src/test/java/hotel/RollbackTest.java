package hotel;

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

public class RollbackTest {
    static class Store extends FileDataStore {
        boolean fail;

        Store() {
            super(Path.of("unused"));
        }

        public void saveAll() {
            if (fail) throw new IllegalStateException("simulated failure");
        }
    }

    interface Action {
        void run() throws Exception;
    }

    static int count;

    static void check(boolean b) {
        if (!b) throw new AssertionError("Rollback failed");
    }

    static void fails(Action a) throws Exception {
        try {
            a.run();
        } catch (IllegalStateException e) {
            if (!"simulated failure".equals(e.getMessage())) throw e;
            count++;
            return;
        }
        throw new AssertionError("Expected save failure");
    }

    public static void main(String[] args) throws Exception {
        Store s = new Store();
        GuestManager g = new GuestManager(s);
        AuthenticationManager a = new AuthenticationManager(s);
        RoomManager m = new RoomManager(s);
        ReservationManager r = new ReservationManager(s, m);
        a.provisionStaff("admin@example.com", "password1", Role.ADMINISTRATOR);
        UserAccount admin = a.login("admin@example.com", "password1");
        a.provisionStaff("staff2@example.com", "password1", Role.STAFF);
        UserAccount staff2 = a.login("staff2@example.com", "password1");
        s.fail = true;
        fails(() -> a.register("Alice", "a@example.com", "1234567890", "password1"));
        check(s.getGuests().isEmpty() && s.getAccounts().size() == 2);
        fails(() -> a.provisionStaff("staff@example.com", "password1", Role.STAFF));
        check(s.getAccounts().size() == 2);
        fails(
                () ->
                        g.saveGuest(
                                new Guest("new", "New", "new@example.com", "1234567890"),
                                true,
                                staff2));
        check(s.getGuests().isEmpty());
        fails(() -> m.addRoom(new Room(1, RoomType.SINGLE, 100, 1), admin));
        check(m.findRoom(1) == null);
        s.fail = false;
        a.register("Alice", "a@example.com", "1234567890", "password1");
        UserAccount u = a.login("a@example.com", "password1");
        a.provisionStaff("staff@example.com", "password1", Role.STAFF);
        UserAccount staff = a.login("staff@example.com", "password1");
        Guest guest = g.findGuest(u.getGuestId());
        m.addRoom(new Room(1, RoomType.SINGLE, 100, 1), admin);
        LocalDate d = LocalDate.now();
        s.fail = true;
        fails(
                () ->
                        g.saveGuest(
                                new Guest(
                                        guest.getGuestId(),
                                        "Changed",
                                        "a@example.com",
                                        "1234567890"),
                                false,
                                staff2));
        check(guest.getName().equals("Alice"));
        fails(() -> m.editRoom(new Room(1, RoomType.DOUBLE, 200, 2), admin));
        check(
                m.findRoom(1).getPricePerNight() == 100
                        && m.findRoom(1).getType() == RoomType.SINGLE);
        fails(() -> m.removeRoom(1, admin));
        check(!m.findRoom(1).isRetired());
        fails(() -> m.setRoomStatus(1, RoomStatus.MAINTENANCE, admin));
        check(m.findRoom(1).getStatus() == RoomStatus.AVAILABLE);
        fails(() -> r.makeReservation(guest, 1, d, d.plusDays(1), u));
        check(s.getReservations().isEmpty());
        s.fail = false;
        Reservation b = r.makeReservation(guest, 1, d, d.plusDays(1), u);
        String id = b.getReservationId();
        s.fail = true;
        fails(() -> r.cancelReservation(id, u));
        check(b.getStatus() == ReservationStatus.CONFIRMED);
        fails(() -> r.checkIn(id, staff));
        check(
                b.getStatus() == ReservationStatus.CONFIRMED
                        && b.getRoom().getStatus() == RoomStatus.AVAILABLE);
        s.fail = false;
        r.checkIn(id, staff);
        s.fail = true;
        fails(() -> r.checkOut(id, staff));
        check(
                b.getStatus() == ReservationStatus.CHECKED_IN
                        && b.getRoom().getStatus() == RoomStatus.OCCUPIED);
        System.out.println(count + " rollback scenarios passed");
    }
}
