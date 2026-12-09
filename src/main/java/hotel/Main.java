package hotel;

import hotel.service.AuthenticationManager;
import hotel.service.GuestManager;
import hotel.service.ReservationManager;
import hotel.service.RoomManager;
import hotel.storage.FileDataStore;
import hotel.ui.MenuUI;
import hotel.model.Role;
import hotel.exception.ValidationException;
import java.nio.file.Path;
import java.util.Scanner;

public class Main {

    public static void main(String[] args) {
        FileDataStore store = new FileDataStore(
                Path.of("data", "hotel.bin"));

        store.loadAll();

        AuthenticationManager auth = new AuthenticationManager(store);
        GuestManager guests = new GuestManager(store);
        RoomManager rooms = new RoomManager(store);
        ReservationManager reservations =
                new ReservationManager(store, rooms);

        try (Scanner scanner = new Scanner(System.in)) {

            if (!setupAccount(scanner, auth, Role.ADMINISTRATOR)
                    || !setupAccount(scanner, auth, Role.STAFF)) {
                return;
            }

            MenuUI menu = new MenuUI(
                    scanner, auth, reservations, rooms, guests);

            menu.start();
        }
    }

    private static boolean setupAccount(
            Scanner scanner, AuthenticationManager auth, Role role) {

        while (!auth.hasAccountWithRole(role)) {
            System.out.println("\nInitial " + role + " account setup");

            System.out.print("Email: ");
            if (!scanner.hasNextLine()) {
                return false;
            }

            String email = scanner.nextLine();

            System.out.print("Password: ");
            if (!scanner.hasNextLine()) {
                return false;
            }

            String password = scanner.nextLine();

            try {
                auth.provisionStaff(email, password, role);
                System.out.println("Account created successfully.");
            } catch (ValidationException e) {
                System.out.println("Error: " + e.getMessage());
            }
        }

        return true;
    }
}