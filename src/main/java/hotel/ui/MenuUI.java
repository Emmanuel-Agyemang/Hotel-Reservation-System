package hotel.ui;

import hotel.model.UserAccount;
import hotel.model.Guest;
import hotel.model.Room;
import hotel.model.RoomType;
import hotel.model.Role;
import hotel.model.Reservation;
import hotel.model.RoomStatus;
import hotel.service.AuthenticationManager;
import hotel.service.GuestManager;
import hotel.service.ReservationManager;
import hotel.service.RoomManager;
import hotel.exception.ValidationException;
import hotel.exception.RoomNotAvailableException;
import hotel.exception.ReservationNotFoundException;
import hotel.util.IdGenerator;
import java.io.UncheckedIOException;
import java.util.Scanner;
import java.util.List;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;

public class MenuUI {

    private final Scanner scanner;
    private final AuthenticationManager auth;
    private final ReservationManager reservations;
    private final RoomManager rooms;
    private final GuestManager guests;

    private UserAccount currentUser;

    public MenuUI(Scanner scanner, AuthenticationManager auth,
            ReservationManager reservations,
            RoomManager rooms, GuestManager guests) {

        this.scanner = scanner;
        this.auth = auth;
        this.reservations = reservations;
        this.rooms = rooms;
        this.guests = guests;
        this.currentUser = null;
    }

    private void searchRooms() throws ValidationException {
        System.out.println("\n--- Search Available Rooms ---");

        try {
            LocalDate checkIn = LocalDate.parse(
                    readInput("Check-in date (YYYY-MM-DD): "));

            LocalDate checkOut = LocalDate.parse(
                    readInput("Check-out date (YYYY-MM-DD): "));

            String typeInput = readInput(
                    "Room type (SINGLE, DOUBLE, SUITE or blank): ")
            .trim().toUpperCase();

            RoomType type = typeInput.isEmpty()
                    ? null : RoomType.valueOf(typeInput);

            String priceInput = readInput(
                    "Maximum nightly price (blank for any): ").trim();

            double maxPrice = priceInput.isEmpty()
                    ? Double.POSITIVE_INFINITY
                    : Double.parseDouble(priceInput);

            List<Room> available = reservations.searchAvailable(
                    checkIn, checkOut, type, maxPrice, currentUser);

            if (available.isEmpty()) {
                System.out.println("No available rooms found.");
                return;
            }

            System.out.println("\nAvailable rooms:");

            for (Room room : available) {
                System.out.printf(
                        "Room %d | %s | $%.2f/night | Capacity: %d%n",
                        room.getRoomNumber(),
                        room.getType(),
                        room.getPricePerNight(),
                        room.getCapacity());
            }

            String choice = readInput("Make a reservation? (y/n): ");

            if (choice.equalsIgnoreCase("y")) {
                makeReservation(available, checkIn, checkOut);
            }

        } catch (DateTimeParseException e) {
            System.out.println("Invalid date format.");
        } catch (IllegalArgumentException e) {
            System.out.println("Invalid room type, number or price.");
        } catch (RoomNotAvailableException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }

    private void cancelReservation() throws ValidationException {
        System.out.println("\n--- Cancel Reservation ---");

        String id = readInput("Enter reservation ID: ").trim();

        try {
            Reservation reservation =
                    reservations.getReservation(id, currentUser);

            System.out.println("Room: "
                    + reservation.getRoom().getRoomNumber());

            System.out.println("Status: "
                    + reservation.getStatus());

            String confirmation =
                    readInput("Confirm cancellation? (y/n): ");

            if (confirmation.equalsIgnoreCase("y")) {
                reservations.cancelReservation(id, currentUser);
                System.out.println("Reservation cancelled successfully.");
            } else {
                System.out.println("Cancellation aborted.");
            }

        } catch (ReservationNotFoundException | IllegalStateException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }

    private void manageRooms() throws ValidationException {
        while (true) {
            System.out.println("\n=== Room Management ===");
            System.out.println("1. View Rooms");
            System.out.println("2. Add Room");
            System.out.println("3. Edit Room");
            System.out.println("4. Remove Room");
            System.out.println("5. Change Room Status");
            System.out.println("0. Back");

            String choice = readInput("Enter choice: ").trim();

            try {
                switch (choice) {
                    case "1" -> viewRooms();
                    case "2" -> addRoom();
                    case "3" -> editRoom();
                    case "4" -> removeRoom();
                    case "5" -> changeRoomStatus();
                    case "0" -> {
                        return;
                    }
                    default -> System.out.println("Invalid choice.");
                }
            } catch (ValidationException | IllegalArgumentException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }
    }

    private void manageGuests() throws ValidationException {
        while (true) {
            System.out.println("\n=== Guest Management ===");
            System.out.println("1. Search Guests");
            System.out.println("2. Add Guest");
            System.out.println("3. Edit Guest");
            System.out.println("0. Back");

            String choice = readInput("Enter choice: ").trim();

            try {
                switch (choice) {
                    case "1" -> searchGuests();
                    case "2" -> addGuest();
                    case "3" -> editGuest();
                    case "0" -> {
                        return;
                    }
                    default -> System.out.println("Invalid choice.");
                }
            } catch (ValidationException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }
    }

    public void start() {
        while (true) {
            System.out.println("\n=== Hotel Reservation System ===");
            System.out.println("1. Log In");
            System.out.println("2. Register Guest Account");
            System.out.println("0. Exit");

            System.out.print("Enter choice: ");

            if (!scanner.hasNextLine()) {
                return;
            }

            String choice = scanner.nextLine().trim();

            try {
                switch (choice) {
                    case "1" -> login();
                    case "2" -> registerGuest();
                    case "0" -> {
                        System.out.println("Goodbye!");
                        return;
                    }
                    default -> System.out.println("Invalid choice.");
                }
            } catch (java.util.NoSuchElementException e) {
                return;
            } catch (ValidationException | UncheckedIOException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }
    }

    private void login() throws ValidationException {
        System.out.println("\n--- Log In ---");

        String email = readInput("Email: ");
        String password = readInput("Password: ");

        currentUser = auth.login(email, password);

        System.out.println("Login successful.");
        System.out.println("Role: " + currentUser.getRole());

        try {
            switch (currentUser.getRole()) {
                case GUEST -> guestMenu();
                case STAFF -> staffMenu();
                case ADMINISTRATOR -> adminMenu();
            }
        } finally {
            currentUser = null;
        }
    }

    private void registerGuest() throws ValidationException {
        System.out.println("\n--- Guest Registration ---");

        String name = readInput("Name: ");
        String email = readInput("Email: ");
        String phone = readInput("Phone: ");
        String password = readInput("Password (minimum 8 characters): ");

        auth.register(name, email, phone, password);

        System.out.println("Registration successful. You may now log in.");
    }

    private String readInput(String prompt)
    throws ValidationException {

        System.out.print(prompt);

        if (!scanner.hasNextLine()) {
            throw new java.util.NoSuchElementException("Input ended.");
        }

        return scanner.nextLine();
    }

    private void guestMenu() throws ValidationException {
        while (true) {
            System.out.println("\n=== Guest Menu ===");
            System.out.println("1. Search Available Rooms");
            System.out.println("2. Cancel Reservation");
            System.out.println("3. View Reservation History");
            System.out.println("0. Log Out");

            String choice = readInput("Enter choice: ").trim();

            try {
                switch (choice) {
                    case "1" -> searchRooms();
                    case "2" -> cancelReservation();
                    case "3" -> history();
                    case "0" -> {
                        System.out.println("Logged out.");
                        return;
                    }
                    default -> System.out.println("Invalid choice.");
                }
            } catch (ValidationException | IllegalArgumentException | IllegalStateException | UncheckedIOException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }
    }

    private void staffMenu() throws ValidationException {
        while (true) {
            System.out.println("\n=== Staff Menu ===");
            System.out.println("1. Search Available Rooms");
            System.out.println("2. Cancel Reservation");
            System.out.println("3. Check In Guest");
            System.out.println("4. Check Out Guest");
            System.out.println("5. View Reservation History");
            System.out.println("6. Manage Guest Information");
            System.out.println("0. Log Out");

            String choice = readInput("Enter choice: ").trim();

            try {
                switch (choice) {
                    case "1" -> searchRooms();
                    case "2" -> cancelReservation();
                    case "3" -> checkInGuest();
                    case "4" -> checkOutGuest();
                    case "5" -> history();
                    case "6" -> manageGuests();
                    case "0" -> {
                        System.out.println("Logged out.");
                        return;
                    }
                    default -> System.out.println("Invalid choice.");
                }
            } catch (ValidationException | IllegalArgumentException | IllegalStateException | UncheckedIOException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }
    }

    private void adminMenu() throws ValidationException {
        while (true) {
            System.out.println("\n=== Administrator Menu ===");
            System.out.println("1. Manage Rooms");
            System.out.println("2. Cancel Reservation");
            System.out.println("3. View Reservation History");
            System.out.println("0. Log Out");

            String choice = readInput("Enter choice: ").trim();

            try {
                switch (choice) {
                    case "1" -> manageRooms();
                    case "2" -> cancelReservation();
                    case "3" -> history();
                    case "0" -> {
                        System.out.println("Logged out.");
                        return;
                    }
                    default -> System.out.println("Invalid choice.");
                }
            } catch (ValidationException | IllegalArgumentException | IllegalStateException | UncheckedIOException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }
    }

    private void makeReservation(
            List<Room> available,
            LocalDate checkIn,
            LocalDate checkOut)
    throws ValidationException, RoomNotAvailableException {

        int roomNumber = Integer.parseInt(
                readInput("Enter room number: ").trim());

        boolean found = false;

        for (Room room : available) {
            if (room.getRoomNumber() == roomNumber) {
                found = true;
                break;
            }
        }

        if (!found) {
            System.out.println("Please select an available room.");
            return;
        }

        Guest guest;

        if (currentUser.getRole() == Role.GUEST) {
            guest = guests.findGuest(currentUser.getGuestId());
        } else {
            String guestId = readInput("Enter guest ID: ").trim();
            guest = guests.findGuest(guestId);
        }

        if (guest == null) {
            System.out.println("Guest not found.");
            return;
        }

        double total = reservations.quote(
                roomNumber, checkIn, checkOut, currentUser);

        System.out.printf("Total reservation cost: $%.2f%n", total);

        String confirmation = readInput("Confirm reservation? (y/n): ");

        if (!confirmation.equalsIgnoreCase("y")) {
            System.out.println("Reservation not created.");
            return;
        }

        Reservation reservation = reservations.makeReservation(
                guest, roomNumber, checkIn, checkOut, currentUser);

        System.out.println("Reservation successful.");
        System.out.println("Reservation ID: "
                + reservation.getReservationId());
    }

    private void history() throws ValidationException {
        System.out.println("\n--- Reservation History ---");

        String guestId = null;
        int roomNumber = 0;
        LocalDate from = null;
        LocalDate to = null;

        try {
            if (currentUser.getRole() != Role.GUEST) {
                guestId = readInput(
                        "Guest ID (blank for all): ").trim();

                String roomInput = readInput(
                        "Room number (blank for all): ").trim();

                if (!roomInput.isEmpty()) {
                    roomNumber = Integer.parseInt(roomInput);
                }

                String fromInput = readInput(
                        "From date (YYYY-MM-DD or blank): ").trim();

                String toInput = readInput(
                        "To date (YYYY-MM-DD or blank): ").trim();

                if (!fromInput.isEmpty()) {
                    from = LocalDate.parse(fromInput);
                }

                if (!toInput.isEmpty()) {
                    to = LocalDate.parse(toInput);
                }
            }

            List<Reservation> records = reservations.getHistory(
                    currentUser, guestId, roomNumber, from, to);

            if (records.isEmpty()) {
                System.out.println("No reservations found.");
                return;
            }

            for (Reservation reservation : records) {
                displayReservation(reservation);
            }

        } catch (DateTimeParseException e) {
            System.out.println("Invalid date format.");
        } catch (NumberFormatException e) {
            System.out.println("Invalid room number.");
        }
    }

    private void displayReservation(Reservation reservation) {
        System.out.println("------------------------------");

        System.out.println("Reservation ID: "
                + reservation.getReservationId());

        System.out.println("Guest ID: "
                + reservation.getGuest().getGuestId());

        System.out.println("Room: "
                + reservation.getRoom().getRoomNumber());

        System.out.println("Check-in: "
                + reservation.getCheckInDate());

        System.out.println("Check-out: "
                + reservation.getCheckOutDate());

        System.out.println("Status: "
                + reservation.getStatus());

        System.out.printf("Total: $%.2f%n",
                reservation.calculateTotal());
    }

    private void checkInGuest() throws ValidationException {
        System.out.println("\n--- Check In Guest ---");

        String id = readInput("Enter reservation ID: ").trim();

        try {
            Reservation reservation =
                    reservations.getReservation(id, currentUser);

            displayReservation(reservation);

            String confirmation =
                    readInput("Confirm check-in? (y/n): ");

            if (confirmation.equalsIgnoreCase("y")) {
                reservations.checkIn(id, currentUser);
                System.out.println("Guest checked in successfully.");
            } else {
                System.out.println("Check-in aborted.");
            }

        } catch (ReservationNotFoundException | IllegalStateException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }

    private void checkOutGuest() throws ValidationException {
        System.out.println("\n--- Check Out Guest ---");

        String id = readInput("Enter reservation ID: ").trim();

        try {
            Reservation reservation =
                    reservations.getReservation(id, currentUser);

            displayReservation(reservation);

            double bill = reservations.getFinalBill(id, currentUser);

            System.out.printf("Final bill: $%.2f%n", bill);

            String confirmation =
                    readInput("Confirm check-out? (y/n): ");

            if (confirmation.equalsIgnoreCase("y")) {
                reservations.checkOut(id, currentUser);
                System.out.println("Guest checked out successfully.");
            } else {
                System.out.println("Check-out aborted.");
            }

        } catch (ReservationNotFoundException | IllegalStateException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }

    private void searchGuests() throws ValidationException {
        String query = readInput(
                "Search by ID, name, email or phone: ").trim();

        List<Guest> results = guests.searchGuests(query, currentUser);

        if (results.isEmpty()) {
            System.out.println("No guests found.");
            return;
        }

        for (Guest guest : results) {
            displayGuest(guest);
        }
    }

    private void addGuest() throws ValidationException {
        System.out.println("\n--- Add Guest ---");

        String name = readInput("Name: ");
        String email = readInput("Email: ");
        String phone = readInput("Phone: ");

        String id;

        do {
            id = IdGenerator.newId("G");
        } while (guests.findGuest(id) != null);

        Guest guest = new Guest(id, name, email, phone);

        guests.saveGuest(guest, true, currentUser);

        System.out.println("Guest added successfully.");
        System.out.println("Guest ID: " + id);
    }

    private void editGuest() throws ValidationException {
        System.out.println("\n--- Edit Guest ---");

        String id = readInput("Enter guest ID: ").trim();

        Guest existing = guests.findGuest(id);

        if (existing == null) {
            System.out.println("Guest not found.");
            return;
        }

        displayGuest(existing);

        String name = readInput("New name (blank to keep): ");
        String email = readInput("New email (blank to keep): ");
        String phone = readInput("New phone (blank to keep): ");

        if (name.isBlank()) {
            name = existing.getName();
        }

        if (email.isBlank()) {
            email = existing.getEmail();
        }

        if (phone.isBlank()) {
            phone = existing.getPhone();
        }

        Guest updated = new Guest(id, name, email, phone);

        guests.saveGuest(updated, false, currentUser);

        System.out.println("Guest updated successfully.");
    }

    private void displayGuest(Guest guest) {
        System.out.println("------------------------------");
        System.out.println("Guest ID: " + guest.getGuestId());
        System.out.println("Name: " + guest.getName());
        System.out.println("Email: " + guest.getEmail());
        System.out.println("Phone: " + guest.getPhone());
    }

    private void viewRooms() {
        List<Room> inventory = rooms.getAllRooms();

        if (inventory.isEmpty()) {
            System.out.println("No rooms found.");
            return;
        }

        for (Room room : inventory) {
            displayRoom(room);
        }
    }

    private void addRoom() throws ValidationException {
        System.out.println("\n--- Add Room ---");

        int number = Integer.parseInt(
                readInput("Room number: ").trim());

        RoomType type = RoomType.valueOf(
                readInput("Type (SINGLE, DOUBLE, SUITE): ")
        .trim().toUpperCase());

        double price = Double.parseDouble(
                readInput("Nightly price: ").trim());

        int capacity = Integer.parseInt(
                readInput("Capacity: ").trim());

        Room room = new Room(number, type, price, capacity);

        rooms.addRoom(room, currentUser);

        System.out.println("Room added successfully.");
    }

    private void editRoom() throws ValidationException {
        System.out.println("\n--- Edit Room ---");

        int number = Integer.parseInt(
                readInput("Room number: ").trim());

        Room existing = rooms.findRoom(number);

        if (existing == null || existing.isRetired()) {
            System.out.println("Room not found.");
            return;
        }

        displayRoom(existing);

        String typeInput = readInput(
                "New type (blank to keep): ").trim();

        String priceInput = readInput(
                "New price (blank to keep): ").trim();

        String capacityInput = readInput(
                "New capacity (blank to keep): ").trim();

        RoomType type = typeInput.isEmpty()
                ? existing.getType()
                : RoomType.valueOf(typeInput.toUpperCase());

        double price = priceInput.isEmpty()
                ? existing.getPricePerNight()
                : Double.parseDouble(priceInput);

        int capacity = capacityInput.isEmpty()
                ? existing.getCapacity()
                : Integer.parseInt(capacityInput);

        Room updated = new Room(number, type, price, capacity);

        rooms.editRoom(updated, currentUser);

        System.out.println("Room updated successfully.");
    }

    private void removeRoom() throws ValidationException {
        System.out.println("\n--- Remove Room ---");

        int number = Integer.parseInt(
                readInput("Room number: ").trim());

        String confirmation =
                readInput("Confirm removal? (y/n): ");

        if (confirmation.equalsIgnoreCase("y")) {
            rooms.removeRoom(number, currentUser);
            System.out.println("Room removed successfully.");
        } else {
            System.out.println("Removal aborted.");
        }
    }

    private void changeRoomStatus() throws ValidationException {
        System.out.println("\n--- Change Room Status ---");

        int number = Integer.parseInt(
                readInput("Room number: ").trim());

        RoomStatus status = RoomStatus.valueOf(
                readInput("New status (AVAILABLE, MAINTENANCE): ")
        .trim().toUpperCase());

        rooms.setRoomStatus(number, status, currentUser);

        System.out.println("Room status updated successfully.");
    }

    private void displayRoom(Room room) {
        System.out.println("------------------------------");
        System.out.println("Room number: " + room.getRoomNumber());
        System.out.println("Type: " + room.getType());
        System.out.printf("Nightly price: $%.2f%n",
                room.getPricePerNight());
        System.out.println("Capacity: " + room.getCapacity());
        System.out.println("Status: " + room.getStatus());
    }
}
