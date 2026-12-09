# Hotel-Reservation-System
A Java-based Hotel Reservation System designed to streamline room management, guest registration, and reservation operations through a command-line interface (CLI), applying object-oriented programming principles, UML-driven design, and software design patterns to promote modularity, maintainability, and extensibility.

## Overview

The Hotel Reservation System is a Java-based command-line application that allows guests, hotel staff, and administrators to manage hotel reservations, guest information, and room availability.

The system uses object-oriented programming principles and file-based persistence to maintain information between application sessions.

## Requirements

- Java Development Kit (JDK) 17 or newer
- Python 3 (required for CLI smoke testing)
- A terminal with shell support

No external libraries are required.

## Build and Run

Compile the application from the project root:

```bash
sh scripts/build.sh
```

Start the application:

```bash
java -cp out hotel.Main
```

During the first launch, the application prompts the user to create administrator and staff accounts if they do not already exist. Guests can register through the main menu.

## System Features

### Guest

- Register and log in
- Search available rooms by date, room type, and price
- Make room reservations
- Cancel eligible reservations
- View personal reservation history

### Hotel Staff

- Search available rooms
- Make reservations on behalf of guests
- Cancel eligible reservations
- Check guests in and out
- View final reservation bills
- View and filter reservation history
- Search, add, and edit guest information

### Administrator

- View room inventory
- Add, edit, and remove rooms
- Change room availability status
- Cancel eligible reservations
- View and filter reservation history

## Project Structure

```text
Hotel-Reservation-System/
├── docs/
│   └── uml/
├── scripts/
├── src/
│   ├── main/java/hotel/
│   │   ├── exception/
│   │   ├── model/
│   │   ├── service/
│   │   ├── storage/
│   │   ├── ui/
│   │   ├── util/
│   │   └── Main.java
│   └── test/java/hotel/
└── README.md
```

## Architecture

| Component | Responsibility |
|---|---|
| Model | Represents guests, rooms, reservations, and user accounts |
| Service | Implements business rules and system operations |
| Storage | Handles persistent data storage and retrieval |
| Utility | Provides input validation and ID generation |
| Exception | Defines application-specific exceptions |
| UI | Handles command-line input, menus, and output |
| Main | Initializes application components and starts the interface |

## Data Persistence

Application data is stored locally in `data/hotel.bin`. Existing data is loaded when the application starts, allowing hotel information to persist between sessions.

## Testing

Compile the application and run the complete test suite:

```bash
sh scripts/build.sh
sh scripts/run_tests.sh
```

The test suite includes:

- Domain model tests
- Input validation tests
- Persistence tests
- Rollback tests
- Service manager tests
- ID generation tests
- Reservation business rule tests
- End-to-end CLI smoke tests

The CLI smoke test uses temporary storage to avoid modifying actual application data.

## Limitations

- The application uses a command-line interface.
- Data is stored locally rather than in a remote database.
- Actual electronic payment processing is not supported.
- The application is intended for local execution.

## Documentation

The `docs/` directory contains the project report and UML diagrams, including use case, sequence, and class diagrams.