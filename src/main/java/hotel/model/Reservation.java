package hotel.model;

import hotel.util.IdGenerator;

import java.io.Serializable;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.Objects;

/**
 * A booking of one room by one guest for the nights from {@code checkInDate} (inclusive) to {@code
 * checkOutDate} (exclusive). The nightly rate is copied at booking time, so later price changes do
 * not affect existing reservations. The status can only change through {@link #cancel()}, {@link
 * #checkIn()} and {@link #checkOut()}, which enforce the legal transitions.
 */
public class Reservation implements Serializable {
    private static final long serialVersionUID = 1L;

    private final String reservationId = IdGenerator.newId("R");
    private final Guest guest;
    private final Room room;
    private final LocalDate checkInDate;
    private final LocalDate checkOutDate;
    private final double bookedRate;
    private ReservationStatus status = ReservationStatus.CONFIRMED;

    public Reservation(Guest guest, Room room, LocalDate in, LocalDate out, double rate) {
        this.guest = Objects.requireNonNull(guest);
        this.room = Objects.requireNonNull(room);
        this.checkInDate = Objects.requireNonNull(in);
        this.checkOutDate = Objects.requireNonNull(out);
        if (!out.isAfter(in) || !Double.isFinite(rate) || rate <= 0) {
            throw new IllegalArgumentException("Invalid stay or rate");
        }
        this.bookedRate = rate;
    }

    /** Number of nights multiplied by the rate that was booked. */
    public double calculateTotal() {
        return ChronoUnit.DAYS.between(checkInDate, checkOutDate) * bookedRate;
    }

    /**
     * True if the stay shares at least one night with [in, out). Back-to-back stays do not overlap.
     */
    public boolean overlaps(LocalDate in, LocalDate out) {
        return in.isBefore(checkOutDate) && out.isAfter(checkInDate);
    }

    /**
     * True while the reservation still matters: a guest is in the room, or the stay is yet to end.
     */
    public boolean isActive(LocalDate today) {
        return status == ReservationStatus.CHECKED_IN
                || (status == ReservationStatus.CONFIRMED && checkOutDate.isAfter(today));
    }

    /** Check-in needs a CONFIRMED reservation, arrival today, and a usable, empty room. */
    public boolean canCheckIn(LocalDate today) {
        return status == ReservationStatus.CONFIRMED
                && checkInDate.equals(today)
                && room.getStatus() == RoomStatus.AVAILABLE
                && !room.isRetired();
    }

    public void cancel() {
        require(ReservationStatus.CONFIRMED);
        status = ReservationStatus.CANCELLED;
    }

    public void checkIn() {
        if (!canCheckIn(LocalDate.now())) {
            throw new IllegalStateException("Cannot check in");
        }
        status = ReservationStatus.CHECKED_IN;
    }

    public void checkOut() {
        require(ReservationStatus.CHECKED_IN);
        status = ReservationStatus.CHECKED_OUT;
    }

    /** Puts a previous status back; used only to undo a change when saving fails. */
    public void restoreStatus(ReservationStatus value) {
        status = value;
    }

    private void require(ReservationStatus expected) {
        if (status != expected) {
            throw new IllegalStateException("Invalid reservation status: " + status);
        }
    }

    public ReservationStatus getStatus() {
        return status;
    }

    public String getReservationId() {
        return reservationId;
    }

    public Guest getGuest() {
        return guest;
    }

    public Room getRoom() {
        return room;
    }

    public LocalDate getCheckInDate() {
        return checkInDate;
    }

    public LocalDate getCheckOutDate() {
        return checkOutDate;
    }
}
