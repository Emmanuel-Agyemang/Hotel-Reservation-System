package hotel.exception;

/** No reservation exists with the given ID. */
public class ReservationNotFoundException extends Exception {
    private static final long serialVersionUID = 1L;

    public ReservationNotFoundException(String message) {
        super(message);
    }
}
