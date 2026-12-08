package hotel.model;

/** A person who books rooms. Each guest has a unique, immutable guest ID. */
public class Guest extends Person {
    private static final long serialVersionUID = 1L;

    private final String guestId;

    public Guest(String guestId, String name, String email, String phone) {
        super(name, email, phone);
        this.guestId = guestId;
    }

    public String getGuestId() {
        return guestId;
    }
}
