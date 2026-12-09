package hotel.util;

import hotel.exception.ValidationException;
import hotel.model.Role;
import hotel.model.Room;
import hotel.model.UserAccount;
import hotel.storage.DataStore;

import java.time.LocalDate;
import java.util.Arrays;

/** Input validation rules and the role check used by every protected manager operation. */
public class Validator {

    /** Check-in must be today or later, and check-out must be after check-in. */
    public void validateDates(LocalDate in, LocalDate out) throws ValidationException {
        if (in == null || out == null || in.isBefore(LocalDate.now()) || !out.isAfter(in)) {
            throw new ValidationException(
                    "Check-in must be today or later and check-out must follow check-in.");
        }
    }

    public void validateGuest(String name, String email, String phone) throws ValidationException {
        if (name == null || name.isBlank()) {
            throw new ValidationException("Name is required.");
        }
        validateEmail(email);
        validatePhone(phone);
    }

    public void validateRoom(Room room) throws ValidationException {
        boolean invalid =
                room == null
                        || room.getRoomNumber() <= 0
                        || room.getType() == null
                        || !Double.isFinite(room.getPricePerNight())
                        || room.getPricePerNight() <= 0
                        || room.getCapacity() <= 0;
        if (invalid) {
            throw new ValidationException("Invalid room details.");
        }
    }

    public void validateEmail(String email) throws ValidationException {
        if (email == null || !email.matches("[^\\s@]+@[^\\s@.]+(?:\\.[^\\s@.]+)+")) {
            throw new ValidationException("Invalid email address.");
        }
    }

    public void validatePhone(String phone) throws ValidationException {
        boolean validCharacters = phone != null && phone.matches("\\+?[0-9 ()-]+");
        if (!validCharacters || !phone.replaceAll("[^0-9]", "").matches("[0-9]{7,15}")) {
            throw new ValidationException("Phone must contain 7 to 15 digits.");
        }
    }

    /**
     * Allows the operation only if {@code user} is the stored account (not a copy) and has one of
     * the given roles.
     */
    public static void requireRole(DataStore store, UserAccount user, Role... roles)
            throws ValidationException {
        boolean known = user != null && store.getAccounts().get(user.getEmail()) == user;
        if (!known || Arrays.stream(roles).noneMatch(role -> role == user.getRole())) {
            throw new ValidationException("Access denied");
        }
    }
}
