package hotel.service;

import hotel.exception.ValidationException;
import hotel.model.Role;
import hotel.model.Room;
import hotel.model.RoomStatus;
import hotel.model.RoomType;
import hotel.model.UserAccount;
import hotel.storage.DataStore;
import hotel.util.Validator;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

/** The room inventory. Every change is reserved for administrators. */
public class RoomManager {
    private final DataStore store;
    private final Map<Integer, Room> rooms;
    private final Validator validator = new Validator();

    public RoomManager(DataStore store) {
        this.store = store;
        this.rooms = store.getRooms();
    }

    /** All rooms that have not been retired. */
    public List<Room> getAllRooms() {
        return rooms.values().stream().filter(room -> !room.isRetired()).toList();
    }

    /** Returns the room (retired rooms included), or null if the number is unknown. */
    public Room findRoom(int number) {
        return rooms.get(number);
    }

    public void addRoom(Room room, UserAccount user) throws ValidationException {
        Validator.requireRole(store, user, Role.ADMINISTRATOR);
        validator.validateRoom(room);
        int number = room.getRoomNumber();
        boolean unusable =
                rooms.containsKey(number)
                        || room.isRetired()
                        || room.getStatus() != RoomStatus.AVAILABLE;
        if (unusable) {
            throw new ValidationException("Invalid or duplicate room");
        }
        rooms.put(number, room);
        store.saveOrUndo(() -> rooms.remove(number));
    }

    /** Changes type, price and capacity of the room that has the same number as {@code edited}. */
    public void editRoom(Room edited, UserAccount user) throws ValidationException {
        Validator.requireRole(store, user, Role.ADMINISTRATOR);
        validator.validateRoom(edited);
        Room room = requireRoom(edited.getRoomNumber());
        RoomType oldType = room.getType();
        double oldPrice = room.getPricePerNight();
        int oldCapacity = room.getCapacity();
        room.updateDetails(edited.getType(), edited.getPricePerNight(), edited.getCapacity());
        store.saveOrUndo(() -> room.updateDetails(oldType, oldPrice, oldCapacity));
    }

    /** Retires a room. Refused while a guest is in it or it has active or upcoming reservations. */
    public void removeRoom(int number, UserAccount user) throws ValidationException {
        Validator.requireRole(store, user, Role.ADMINISTRATOR);
        Room room = requireRoom(number);
        if (hasActiveReservations(number) || room.getStatus() == RoomStatus.OCCUPIED) {
            throw new ValidationException("Room has active bookings");
        }
        room.retire();
        store.saveOrUndo(() -> room.restoreRetired(false));
    }

    /**
     * Switches a room between AVAILABLE and MAINTENANCE. OCCUPIED can never be set by hand, an
     * occupied room cannot be changed, and maintenance is refused while bookings are active.
     */
    public void setRoomStatus(int number, RoomStatus status, UserAccount user)
            throws ValidationException {
        Validator.requireRole(store, user, Role.ADMINISTRATOR);
        Room room = requireRoom(number);
        RoomStatus old = room.getStatus();
        boolean prohibited =
                status == null
                        || status == RoomStatus.OCCUPIED
                        || old == RoomStatus.OCCUPIED
                        || (status == RoomStatus.MAINTENANCE && hasActiveReservations(number));
        if (prohibited) {
            throw new ValidationException("Room status change prohibited");
        }
        room.setStatus(status);
        store.saveOrUndo(() -> room.setStatus(old));
    }

    private Room requireRoom(int number) throws ValidationException {
        Room room = findRoom(number);
        if (room == null || room.isRetired()) {
            throw new ValidationException("Room not found");
        }
        return room;
    }

    /** Reads reservations straight from the store, so this class needs no ReservationManager. */
    private boolean hasActiveReservations(int number) {
        LocalDate today = LocalDate.now();
        return store.getReservations().values().stream()
                .anyMatch(r -> r.getRoom().getRoomNumber() == number && r.isActive(today));
    }
}
