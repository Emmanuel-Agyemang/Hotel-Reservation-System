package hotel.model;

import java.io.Serializable;
import java.util.Objects;

/**
 * A hotel room. Rooms are never deleted: removing a room "retires" it, so old reservations keep
 * pointing at a valid room.
 */
public class Room implements Serializable {
    private static final long serialVersionUID = 1L;

    private final int roomNumber;
    private RoomType type;
    private double pricePerNight;
    private int capacity;
    private RoomStatus status = RoomStatus.AVAILABLE;
    private boolean retired;

    public Room(int roomNumber, RoomType type, double pricePerNight, int capacity) {
        if (roomNumber <= 0) {
            throw new IllegalArgumentException("Invalid room number");
        }
        this.roomNumber = roomNumber;
        updateDetails(type, pricePerNight, capacity);
    }

    public int getRoomNumber() {
        return roomNumber;
    }

    public RoomType getType() {
        return type;
    }

    public double getPricePerNight() {
        return pricePerNight;
    }

    public int getCapacity() {
        return capacity;
    }

    public RoomStatus getStatus() {
        return status;
    }

    public void setStatus(RoomStatus status) {
        this.status = Objects.requireNonNull(status);
    }

    public boolean isRetired() {
        return retired;
    }

    /** Marks the room as no longer part of the inventory. */
    public void retire() {
        retired = true;
    }

    /** Undoes {@link #retire()} or reapplies a saved value; used when a save fails. */
    public void restoreRetired(boolean value) {
        retired = value;
    }

    /**
     * Changes type, price and capacity. Existing reservations keep the rate they were booked at.
     */
    public final void updateDetails(RoomType type, double price, int capacity) {
        if (!Double.isFinite(price) || price <= 0 || capacity <= 0) {
            throw new IllegalArgumentException("Invalid room details");
        }
        this.type = Objects.requireNonNull(type);
        this.pricePerNight = price;
        this.capacity = capacity;
    }
}
