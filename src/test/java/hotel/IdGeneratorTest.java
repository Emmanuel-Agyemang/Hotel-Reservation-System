package hotel;

import hotel.util.IdGenerator;

import java.util.HashSet;
import java.util.Set;

/** Run with assertions enabled: {@code java -ea -cp out hotel.IdGeneratorTest}. */
public class IdGeneratorTest {
    public static void main(String[] args) {
        String id = IdGenerator.newId("R");
        assert id.matches("R-[0-9A-F]{6}") : "unexpected format: " + id;
        assert IdGenerator.newId("G").startsWith("G-");

        Set<String> seen = new HashSet<>();
        for (int i = 0; i < 2000; i++) {
            seen.add(IdGenerator.newId("R"));
        }
        assert seen.size() > 1990 : "IDs should be practically unique";
        System.out.println("ID generator tests passed");
    }
}
