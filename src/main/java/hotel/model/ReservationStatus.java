package hotel.model;

/** Life cycle of a reservation: CONFIRMED, then CHECKED_IN, then CHECKED_OUT, or CANCELLED. */
public enum ReservationStatus {
    CONFIRMED,
    CHECKED_IN,
    CHECKED_OUT,
    CANCELLED
}
