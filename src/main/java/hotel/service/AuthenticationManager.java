package hotel.service;

import hotel.exception.ValidationException;
import hotel.model.Guest;
import hotel.model.Role;
import hotel.model.UserAccount;
import hotel.storage.DataStore;
import hotel.util.IdGenerator;
import hotel.util.Validator;

import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.Locale;
import java.util.Map;

import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

/** Logs users in and creates accounts. Passwords are stored as salted PBKDF2 hashes. */
public class AuthenticationManager {
    private static final int HASH_ITERATIONS = 210_000;
    private static final int HASH_BITS = 256;
    private static final int MIN_PASSWORD_LENGTH = 8;

    private final DataStore store;
    private final Map<String, UserAccount> accounts;
    private final Validator validator = new Validator();

    public AuthenticationManager(DataStore store) {
        this.store = store;
        this.accounts = store.getAccounts();
    }

    /** Returns the stored account if the email and password match; otherwise throws. */
    public UserAccount login(String email, String password) throws ValidationException {
        UserAccount account = (email == null) ? null : accounts.get(key(email));
        if (account != null && password != null && passwordMatches(account, password)) {
            return account;
        }
        throw new ValidationException("Invalid credentials");
    }

    /** Creates a guest record and a guest login for it. */
    public void register(String name, String email, String phone, String password)
            throws ValidationException {
        validator.validateGuest(name, email, phone);
        validateNewAccount(email, password);
        boolean emailUsed =
                store.getGuests().values().stream()
                        .anyMatch(g -> g.getEmail().equalsIgnoreCase(email));
        if (emailUsed) {
            throw new ValidationException("Guest email already exists");
        }

        String guestId = newGuestId();
        String accountKey = key(email);
        Guest guest = new Guest(guestId, name, email, phone);
        UserAccount account = new UserAccount(accountKey, hash(password), Role.GUEST, guestId);
        store.getGuests().put(guestId, guest);
        accounts.put(accountKey, account);
        store.saveOrUndo(
                () -> {
                    accounts.remove(accountKey);
                    store.getGuests().remove(guestId);
                });
    }

    /**
     * Creates a staff or administrator account. Never reachable from guest registration; the
     * application calls it only during local first-run setup.
     */
    public void provisionStaff(String email, String password, Role role)
            throws ValidationException {
        if (role != Role.STAFF && role != Role.ADMINISTRATOR) {
            throw new ValidationException("Staff role required");
        }
        validateNewAccount(email, password);
        String accountKey = key(email);
        accounts.put(accountKey, new UserAccount(accountKey, hash(password), role, null));
        store.saveOrUndo(() -> accounts.remove(accountKey));
    }

    /** True if at least one account has the given role. */
    public boolean hasAccountWithRole(Role role) {
        return accounts.values().stream().anyMatch(a -> a.getRole() == role);
    }

    private void validateNewAccount(String email, String password) throws ValidationException {
        validator.validateEmail(email);
        if (accounts.containsKey(key(email))) {
            throw new ValidationException("Email already registered");
        }
        if (password == null || password.length() < MIN_PASSWORD_LENGTH) {
            throw new ValidationException(
                    "Password must have at least " + MIN_PASSWORD_LENGTH + " characters");
        }
    }

    private String newGuestId() {
        String id;
        do {
            id = IdGenerator.newId("G");
        } while (store.getGuests().containsKey(id));
        return id;
    }

    /** Emails are case-insensitive. */
    private String key(String email) {
        return email.trim().toLowerCase(Locale.ROOT);
    }

    private boolean passwordMatches(UserAccount account, String password) {
        String[] parts = account.getPasswordHash().split(":");
        if (parts.length != 2) {
            return false;
        }
        byte[] expected = Base64.getDecoder().decode(parts[1]);
        byte[] actual = derive(password, Base64.getDecoder().decode(parts[0]));
        return MessageDigest.isEqual(expected, actual);
    }

    /** Returns "salt:hash", both Base64, using a fresh random salt. */
    private String hash(String password) {
        byte[] salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        return Base64.getEncoder().encodeToString(salt)
                + ":"
                + Base64.getEncoder().encodeToString(derive(password, salt));
    }

    private byte[] derive(String password, byte[] salt) {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, HASH_ITERATIONS, HASH_BITS);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                    .generateSecret(spec)
                    .getEncoded();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        } finally {
            spec.clearPassword();
        }
    }
}
