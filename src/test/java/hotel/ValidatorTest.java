package hotel;

import hotel.exception.ValidationException;
import hotel.model.Room;
import hotel.model.RoomType;
import hotel.util.Validator;

import java.time.LocalDate;

public class ValidatorTest {
    interface Check {
        void run() throws ValidationException;
    }

    static int count;

    static void reject(Check c) throws Exception {
        try {
            c.run();
        } catch (ValidationException e) {
            count++;
            return;
        }
        throw new AssertionError("Expected ValidationException");
    }

    public static void main(String[] args) throws Exception {
        Validator v = new Validator();
        LocalDate today = LocalDate.now();
        v.validateDates(today, today.plusDays(1));
        count++;
        reject(() -> v.validateDates(today, today));
        reject(() -> v.validateDates(today, today.minusDays(1)));
        reject(() -> v.validateDates(today.minusDays(1), today));
        reject(() -> v.validateDates(null, today));
        v.validateGuest("Jane Doe", "jane@example.com", "+1 (212) 555-0100");
        count++;
        reject(() -> v.validateGuest(" ", "jane@example.com", "2125550100"));
        reject(() -> v.validateEmail("jane@example"));
        reject(() -> v.validateEmail(null));
        reject(() -> v.validatePhone("abc1234567"));
        reject(() -> v.validatePhone("123"));
        v.validateRoom(new Room(101, RoomType.SINGLE, 100, 1));
        count++;
        reject(() -> v.validateRoom(null));
        System.out.println(count + " validator checks passed");
    }
}
