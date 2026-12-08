package hotel;

import hotel.model.Guest;
import hotel.model.Reservation;
import hotel.model.ReservationStatus;
import hotel.model.Room;
import hotel.model.RoomType;

import java.time.LocalDate;

public class DomainTest {
    public static void main(String[] args) {
        Guest g = new Guest("G1", "Guest", "guest@example.com", "1234567890");
        Room r = new Room(101, RoomType.SINGLE, 100, 1);
        LocalDate today = LocalDate.now();
        Reservation b = new Reservation(g, r, today, today.plusDays(2), 100);
        assert b.calculateTotal() == 200;
        assert b.overlaps(today.plusDays(1), today.plusDays(3));
        assert !b.overlaps(today.plusDays(2), today.plusDays(3));
        r.updateDetails(RoomType.SINGLE, 150, 1);
        assert b.calculateTotal() == 200;
        assert b.canCheckIn(today);
        b.checkIn();
        assert b.getStatus() == ReservationStatus.CHECKED_IN;
        try {
            b.cancel();
            throw new AssertionError("Cancellation accepted");
        } catch (IllegalStateException expected) {
        }
        b.checkOut();
        assert b.getStatus() == ReservationStatus.CHECKED_OUT;
        Reservation c = new Reservation(g, r, today, today.plusDays(1), 150);
        c.cancel();
        assert c.getStatus() == ReservationStatus.CANCELLED;
        System.out.println("Domain tests passed");
    }
}
