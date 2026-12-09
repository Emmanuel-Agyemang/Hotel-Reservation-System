import subprocess
import tempfile
import re

from pathlib import Path
from datetime import date, timedelta


ROOT = Path(__file__).resolve().parent.parent
CLASSPATH = ROOT / "out"


def run_app(inputs, directory):
    result = subprocess.run(
        ["java", "-cp", str(CLASSPATH), "hotel.Main"],
        input="\n".join(inputs) + "\n",
        text=True,
        capture_output=True,
        cwd=directory,
        timeout=30
    )

    if result.returncode != 0:
        raise RuntimeError(result.stdout + result.stderr)

    return result.stdout


def verify(output, expected):
    if expected not in output:
        raise AssertionError(
            f"Expected output not found: {expected}\n{output}"
        )


def main():
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    with tempfile.TemporaryDirectory() as directory:

        # Test 1: Initial setup and room creation
        output = run_app([
            "admin@example.com",
            "Admin1234",
            "staff@example.com",
            "Staff1234",
            "1",
            "admin@example.com",
            "Admin1234",
            "1",
            "2",
            "101",
            "SINGLE",
            "100",
            "1",
            "0",
            "0",
            "0"
        ], directory)

        verify(output, "Room added successfully.")
        print("PASS: Account setup and room creation")

        # Test 2: Guest registration and booking
        output = run_app([
            "2",
            "Test Guest",
            "guest@example.com",
            "2125551234",
            "Guest1234",
            "1",
            "guest@example.com",
            "Guest1234",
            "1",
            today,
            tomorrow,
            "",
            "",
            "y",
            "101",
            "y",
            "0",
            "0"
        ], directory)

        verify(output, "Registration successful.")
        verify(output, "Reservation successful.")

        match = re.search(
            r"Reservation ID:\s*(\S+)", output
        )

        if match is None:
            raise AssertionError("Reservation ID not found")

        reservation_id = match.group(1)

        print("PASS: Guest registration and reservation")

        # Test 3: Guest check-in and check-out
        output = run_app([
            "1",
            "staff@example.com",
            "Staff1234",
            "3",
            reservation_id,
            "y",
            "4",
            reservation_id,
            "y",
            "0",
            "0"
        ], directory)

        verify(output, "Guest checked in successfully.")
        verify(output, "Guest checked out successfully.")
        verify(output, "Final bill: $100.00")

        print("PASS: Check-in, billing and check-out")

        # Test 4: Reservation history after restarting
        output = run_app([
            "1",
            "guest@example.com",
            "Guest1234",
            "3",
            "0",
            "0"
        ], directory)

        verify(output, reservation_id)
        verify(output, "CHECKED_OUT")

        print("PASS: Reservation history and persistence")

    print("All CLI smoke tests passed.")


if __name__ == "__main__":
    main()