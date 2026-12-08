package hotel.service;

import hotel.exception.ValidationException;
import hotel.model.Guest;
import hotel.model.Role;
import hotel.model.UserAccount;
import hotel.storage.DataStore;
import hotel.util.Validator;

import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Guest records. Searching and editing are reserved for staff. */
public class GuestManager {
    private final DataStore store;
    private final Map<String, Guest> guests;
    private final Validator validator = new Validator();

    public GuestManager(DataStore store) {
        this.store = store;
        this.guests = store.getGuests();
    }

    /** Returns the guest, or null if the ID is unknown. */
    public Guest findGuest(String id) {
        return guests.get(id);
    }

    /** Staff only. Matches the query against ID, name, email and phone, ignoring case. */
    public List<Guest> searchGuests(String query, UserAccount user) throws ValidationException {
        Validator.requireRole(store, user, Role.STAFF);
        String needle = (query == null) ? "" : query.toLowerCase(Locale.ROOT);
        return guests.values().stream().filter(g -> describe(g).contains(needle)).toList();
    }

    /**
     * Staff only. Adds a new guest ({@code isNew}) or updates the contact details of an existing
     * one. Emails must be unique across guests.
     */
    public void saveGuest(Guest guest, boolean isNew, UserAccount user) throws ValidationException {
        Validator.requireRole(store, user, Role.STAFF);
        validator.validateGuest(guest.getName(), guest.getEmail(), guest.getPhone());
        if (guest.getGuestId() == null || guest.getGuestId().isBlank()) {
            throw new ValidationException("Guest ID required");
        }
        Guest existing = guests.get(guest.getGuestId());
        if (isNew != (existing == null)) {
            throw new ValidationException("Guest ID conflict or missing guest");
        }
        boolean emailTaken =
                guests.values().stream()
                        .anyMatch(
                                other ->
                                        other != existing
                                                && other.getEmail()
                                                        .equalsIgnoreCase(guest.getEmail()));
        if (emailTaken) {
            throw new ValidationException("Email already used");
        }

        if (existing == null) {
            guests.put(guest.getGuestId(), guest);
            store.saveOrUndo(() -> guests.remove(guest.getGuestId()));
        } else {
            // The login email never changes; only the contact email on the guest record does.
            String oldName = existing.getName();
            String oldEmail = existing.getEmail();
            String oldPhone = existing.getPhone();
            existing.updateContact(guest.getName(), guest.getEmail(), guest.getPhone());
            store.saveOrUndo(() -> existing.updateContact(oldName, oldEmail, oldPhone));
        }
    }

    private String describe(Guest g) {
        return (g.getGuestId() + " " + g.getName() + " " + g.getEmail() + " " + g.getPhone())
                .toLowerCase(Locale.ROOT);
    }
}
