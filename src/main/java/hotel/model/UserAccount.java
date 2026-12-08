package hotel.model;

import java.io.Serializable;
import java.util.Objects;

/**
 * Login credentials and role. The password is stored only as a salted hash. Guest accounts are
 * linked to their {@link Guest} record through the guest ID; staff and administrator accounts have
 * no guest ID.
 */
public class UserAccount implements Serializable {
    private static final long serialVersionUID = 1L;

    private final String email;
    private final String passwordHash;
    private final String guestId;
    private final Role role;

    public UserAccount(String email, String passwordHash, Role role, String guestId) {
        this.email = Objects.requireNonNull(email);
        this.passwordHash = Objects.requireNonNull(passwordHash);
        this.role = Objects.requireNonNull(role);
        if (role == Role.GUEST && guestId == null) {
            throw new IllegalArgumentException("Guest ID required");
        }
        this.guestId = guestId;
    }

    public Role getRole() {
        return role;
    }

    public String getGuestId() {
        return guestId;
    }

    public String getEmail() {
        return email;
    }

    /** Only {@code AuthenticationManager} should call this, to verify a login attempt. */
    public String getPasswordHash() {
        return passwordHash;
    }
}
