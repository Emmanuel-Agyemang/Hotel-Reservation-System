package hotel.exception;

/** Input or permission problem that the user can fix (bad dates, bad email, access denied, ...). */
public class ValidationException extends Exception {
    private static final long serialVersionUID = 1L;

    public ValidationException(String message) {
        super(message);
    }
}
