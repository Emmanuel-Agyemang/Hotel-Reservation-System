package hotel.model;

/** Contact details of a member of the hotel staff. */
public class Staff extends Person {
    private static final long serialVersionUID = 1L;

    private final String staffId;

    public Staff(String staffId, String name, String email, String phone) {
        super(name, email, phone);
        this.staffId = staffId;
    }

    public String getStaffId() {
        return staffId;
    }
}
