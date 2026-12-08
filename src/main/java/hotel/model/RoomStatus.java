package hotel.model;

/**
 * Operational state of a room. OCCUPIED is set only by check-in and cleared by check-out; an
 * administrator can switch a room between AVAILABLE and MAINTENANCE.
 */
public enum RoomStatus {
    AVAILABLE,
    OCCUPIED,
    MAINTENANCE
}
