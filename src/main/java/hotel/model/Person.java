package hotel.model;

import java.io.Serializable;

/** Common contact details shared by guests and staff. */
public abstract class Person implements Serializable {
    private static final long serialVersionUID = 1L;

    private String name;
    private String email;
    private String phone;

    protected Person(String name, String email, String phone) {
        this.name = name;
        this.email = email;
        this.phone = phone;
    }

    /** Replaces the contact details. Callers (the managers) validate the values first. */
    public void updateContact(String name, String email, String phone) {
        this.name = name;
        this.email = email;
        this.phone = phone;
    }

    public String getName() {
        return name;
    }

    public String getEmail() {
        return email;
    }

    public String getPhone() {
        return phone;
    }
}
