package hotel.exception;

/** The requested room cannot be booked for the requested dates. */
public class RoomNotAvailableException extends Exception {
    private static final long serialVersionUID = 1L;

    public RoomNotAvailableException(String message) {
        super(message);
    }
}
