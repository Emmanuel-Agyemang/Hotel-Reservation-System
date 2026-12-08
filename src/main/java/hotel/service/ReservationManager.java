package hotel.service;

import hotel.exception.ReservationNotFoundException;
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
import hotel.storage.DataStore;
import hotel.util.Validator;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Everything about bookings: searching, quoting, reserving, cancelling, check-in, check-out and
 * history. Each public operation first checks the caller's account and role. Stays are half-open
 * intervals [check-in, check-out), so one guest may leave the morning another arrives.
 */
public class ReservationManager {
    private final DataStore store;
    private final RoomManager rooms;
    private final Map<String, Reservation> reservations;
    private final Validator validator = new Validator();

    public ReservationManager(DataStore store, RoomManager rooms) {
        this.store = store;
        this.rooms = rooms;
        this.reservations = store.getReservations();
    }

    /**
     * Guest or staff. Rooms that are free for the whole stay, filtered by type and maximum price.
     */
    public List<Room> searchAvailable(
            LocalDate in, LocalDate out, RoomType type, double maxPrice, UserAccount user)
            throws ValidationException {
        Validator.requireRole(store, user, Role.GUEST, Role.STAFF);
        validator.validateDates(in, out);
        if (Double.isNaN(maxPrice) || maxPrice <= 0) {
            throw new ValidationException("Invalid maximum price");
        }
        return rooms.getAllRooms().stream()
                .filter(room -> type == null || room.getType() == type)
                .filter(room -> room.getPricePerNight() <= maxPrice)
                .filter(room -> isRoomFree(room.getRoomNumber(), in, out))
                .toList();
    }

    /**
     * True if the room exists, is in service, is not occupied by a guest who is still in it on the
     * requested arrival day, and has no active reservation overlapping [in, out).
     */
    public boolean isRoomFree(int number, LocalDate in, LocalDate out) {
        Room room = rooms.findRoom(number);
        if (room == null || room.isRetired() || room.getStatus() == RoomStatus.MAINTENANCE) {
            return false;
        }
        LocalDate today = LocalDate.now();
        if (room.getStatus() == RoomStatus.OCCUPIED && !in.isAfter(today)) {
            return false;
        }
        return reservations.values().stream().noneMatch(r -> blocks(r, number, in, out, today));
    }

    /** Guest or staff. The price of the stay, after checking that the room is free. */
    public double quote(int number, LocalDate in, LocalDate out, UserAccount user)
            throws ValidationException, RoomNotAvailableException {
        Validator.requireRole(store, user, Role.GUEST, Role.STAFF);
        validator.validateDates(in, out);
        if (!isRoomFree(number, in, out)) {
            throw new RoomNotAvailableException("Room unavailable");
        }
        return ChronoUnit.DAYS.between(in, out) * rooms.findRoom(number).getPricePerNight();
    }

    /**
     * Guest (for themselves only) or staff (for any guest). Creates a CONFIRMED reservation at the
     * room's current nightly rate.
     */
    public Reservation makeReservation(
            Guest guest, int number, LocalDate in, LocalDate out, UserAccount user)
            throws ValidationException, RoomNotAvailableException {
        Validator.requireRole(store, user, Role.GUEST, Role.STAFF);
        boolean guestBookingForOther =
                user.getRole() == Role.GUEST
                        && (guest == null
                                || !Objects.equals(user.getGuestId(), guest.getGuestId()));
        if (guestBookingForOther) {
            throw new ValidationException("Access denied");
        }
        validator.validateDates(in, out);
        Guest storedGuest = (guest == null) ? null : store.getGuests().get(guest.getGuestId());
        if (storedGuest == null) {
            throw new ValidationException("Unknown guest");
        }
        if (!isRoomFree(number, in, out)) {
            throw new RoomNotAvailableException("Room unavailable");
        }

        Room room = rooms.findRoom(number);
        Reservation reservation = createWithUniqueId(storedGuest, room, in, out);
        reservations.put(reservation.getReservationId(), reservation);
        store.saveOrUndo(() -> reservations.remove(reservation.getReservationId()));
        return reservation;
    }

    /** Any role. Guests can read only their own reservations. */
    public Reservation getReservation(String id, UserAccount user)
            throws ReservationNotFoundException, ValidationException {
        Validator.requireRole(store, user, Role.GUEST, Role.STAFF, Role.ADMINISTRATOR);
        Reservation reservation = findReservation(id);
        boolean someoneElses =
                user.getRole() == Role.GUEST
                        && !Objects.equals(user.getGuestId(), reservation.getGuest().getGuestId());
        if (someoneElses) {
            throw new ValidationException("Access denied");
        }
        return reservation;
    }

    /** Any role (guests: own reservations). Only CONFIRMED reservations can be cancelled. */
    public void cancelReservation(String id, UserAccount user)
            throws ReservationNotFoundException, ValidationException {
        Reservation reservation = getReservation(id, user);
        reservation.cancel();
        store.saveOrUndo(() -> reservation.restoreStatus(ReservationStatus.CONFIRMED));
    }

    /** Staff only. Marks the reservation CHECKED_IN and the room OCCUPIED. */
    public void checkIn(String id, UserAccount user)
            throws ReservationNotFoundException, ValidationException {
        Validator.requireRole(store, user, Role.STAFF);
        Reservation reservation = findReservation(id);
        if (!reservation.canCheckIn(LocalDate.now())) {
            throw new ValidationException("Reservation or room is not eligible for check-in");
        }
        reservation.checkIn();
        reservation.getRoom().setStatus(RoomStatus.OCCUPIED);
        store.saveOrUndo(
                () -> {
                    reservation.restoreStatus(ReservationStatus.CONFIRMED);
                    reservation.getRoom().setStatus(RoomStatus.AVAILABLE);
                });
    }

    /** Staff only. The bill of a guest who is currently checked in. */
    public double getFinalBill(String id, UserAccount user)
            throws ReservationNotFoundException, ValidationException {
        Validator.requireRole(store, user, Role.STAFF);
        Reservation reservation = findReservation(id);
        if (reservation.getStatus() != ReservationStatus.CHECKED_IN) {
            throw new IllegalStateException("Guest not checked in");
        }
        return reservation.calculateTotal();
    }

    /** Staff only. Marks the reservation CHECKED_OUT and the room AVAILABLE again. */
    public void checkOut(String id, UserAccount user)
            throws ReservationNotFoundException, ValidationException {
        Validator.requireRole(store, user, Role.STAFF);
        Reservation reservation = findReservation(id);
        reservation.checkOut();
        reservation.getRoom().setStatus(RoomStatus.AVAILABLE);
        store.saveOrUndo(
                () -> {
                    reservation.restoreStatus(ReservationStatus.CHECKED_IN);
                    reservation.getRoom().setStatus(RoomStatus.OCCUPIED);
                });
    }

    /**
     * Any role. Guests always see only their own reservations; staff and administrators may filter
     * by guest ID, room number (0 = any) and a date range (null = open). A reservation matches if
     * its stay overlaps the range.
     */
    public List<Reservation> getHistory(
            UserAccount user, String guestId, int roomNumber, LocalDate from, LocalDate to)
            throws ValidationException {
        Validator.requireRole(store, user, Role.GUEST, Role.STAFF, Role.ADMINISTRATOR);
        if (from != null && to != null && !to.isAfter(from)) {
            throw new ValidationException("Invalid history dates");
        }
        String wantedGuest = (user.getRole() == Role.GUEST) ? user.getGuestId() : guestId;
        return reservations.values().stream()
                .filter(
                        r ->
                                wantedGuest == null
                                        || wantedGuest.isBlank()
                                        || wantedGuest.equals(r.getGuest().getGuestId()))
                .filter(r -> roomNumber <= 0 || roomNumber == r.getRoom().getRoomNumber())
                .filter(r -> from == null || r.getCheckOutDate().isAfter(from))
                .filter(r -> to == null || r.getCheckInDate().isBefore(to))
                .toList();
    }

    /** True if the room has a guest in it or a stay that has not ended yet. */
    public boolean hasActiveReservations(int number) {
        LocalDate today = LocalDate.now();
        return reservations.values().stream()
                .anyMatch(r -> r.getRoom().getRoomNumber() == number && r.isActive(today));
    }

    private Reservation findReservation(String id) throws ReservationNotFoundException {
        Reservation reservation = reservations.get(id);
        if (reservation == null) {
            throw new ReservationNotFoundException("Reservation not found");
        }
        return reservation;
    }

    /**
     * Does this reservation stop the room from being booked for [in, out)? It does if it is
     * CONFIRMED or CHECKED_IN and overlaps, or if the guest is checked in past the planned
     * check-out date (an overdue stay still holds the room).
     */
    private boolean blocks(
            Reservation r, int number, LocalDate in, LocalDate out, LocalDate today) {
        if (r.getRoom().getRoomNumber() != number) {
            return false;
        }
        boolean checkedIn = r.getStatus() == ReservationStatus.CHECKED_IN;
        boolean confirmed = r.getStatus() == ReservationStatus.CONFIRMED;
        if (!checkedIn && !confirmed) {
            return false;
        }
        boolean overdue = checkedIn && !r.getCheckOutDate().isAfter(today);
        return r.overlaps(in, out) || overdue;
    }

    /** IDs are random, so in the very unlikely case of a clash we simply draw another one. */
    private Reservation createWithUniqueId(Guest guest, Room room, LocalDate in, LocalDate out) {
        Reservation reservation;
        do {
            reservation = new Reservation(guest, room, in, out, room.getPricePerNight());
        } while (reservations.containsKey(reservation.getReservationId()));
        return reservation;
    }
}
