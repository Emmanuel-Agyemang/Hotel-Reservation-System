#!/usr/bin/env python3
"""Writes the PlantUML sequence diagrams (one per use case UC-01 .. UC-14, except the abstract
UC-10). Every message name is a real method of the receiving class in src/main/java.
Usage: python3 scripts/generate_sequence_diagrams.py [output-dir]"""
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "docs/uml"

HEAD = """@startuml
skinparam style strictuml
skinparam shadowing false
skinparam dpi 130
skinparam defaultFontName Times New Roman
skinparam ParticipantBackgroundColor White
skinparam ActorBackgroundColor White
skinparam SequenceGroupBackgroundColor White
skinparam sequenceMessageAlign left
hide footbox
title {title}
"""

def part(alias, label):
    return f'participant "<u>{label}</u>" as {alias}'

UI = part("ui", "ui : MenuUI")
AUTH = part("auth", "auth : AuthenticationManager")
RM = part("rm", "reservations : ReservationManager")
ROOMS = part("rooms", "rooms : RoomManager")
GM = part("gm", "guests : GuestManager")
V = part("v", "v : Validator")
DS = part("ds", "store : FileDataStore")
RES = part("res", "res : Reservation")
ROOM = part("room", "room : Room")
IDG = part("ids", "ids : IdGenerator")

def call(a, b, msg, ret=None):
    s = f"{a} -> {b} : {msg}\nactivate {b}\n"
    s += f"{b} --> {a} : {ret}\n" if ret is not None else f"{b} --> {a}\n"
    return s + f"deactivate {b}\n"

def self_call(a, msg):
    return f"{a} -> {a} : {msg}\nactivate {a}\ndeactivate {a}\n"

def req(a, roles):
    return call(a, "v", f"requireRole(store, user, {roles})")

def save(a):
    return (f"{a} -> ds : saveOrUndo(undo)\nactivate ds\nds -> ds : saveAll()\nactivate ds\ndeactivate ds\n"
            f"ds --> {a}\ndeactivate ds\n")

def diagram(fname, title, actor, parts, body):
    text = HEAD.format(title=title) + f'actor "{actor}" as user\n' + "\n".join(parts) + "\n" + body + "@enduml\n"
    open(f"{OUT}/{fname}.puml", "w").write(text)

diagram("21_seq_uc01_login", "UC-01 Log In", "User", [UI, AUTH], f"""
user -> ui : login()
activate ui
ui -> auth : login(email, password)
activate auth
{self_call("auth", "passwordMatches(account, password)")}alt credentials are valid
  auth --> ui : UserAccount
  ui --> user : "Login successful", "Role: ROLE"
else unknown email or wrong password
  auth --> ui : ValidationException("Invalid credentials")
  ui --> user : "Error: Invalid credentials"
end
deactivate auth
deactivate ui
""")

diagram("22_seq_uc02_register", "UC-02 Register Account", "Guest", [UI, AUTH, V, DS], f"""
user -> ui : registerGuest()
activate ui
ui -> auth : register(name, email, phone, password)
activate auth
{call("auth", "v", "validateGuest(name, email, phone)")}{self_call("auth", "validateNewAccount(email, password)")}alt invalid details, duplicate email or password too short
  auth --> ui : ValidationException
  ui --> user : "Error: ..."
else valid
  create "<u>g : Guest</u>" as g
  auth -> g : new(guestId, name, email, phone)
  create "<u>account : UserAccount</u>" as acct
  auth -> acct : new(email, passwordHash, GUEST, guestId)
{save("auth")}  auth --> ui
  ui --> user : "Registration successful. You may now log in."
end
deactivate auth
deactivate ui
""")

diagram("23_seq_uc03_search", "UC-03 Search Available Rooms", "Guest / Staff", [UI, RM, V, ROOMS], f"""
user -> ui : searchRooms()
activate ui
ui -> rm : searchAvailable(in, out, type, maxPrice, user)
activate rm
{req("rm", "GUEST, STAFF")}{call("rm", "v", "validateDates(in, out)")}alt role, dates or maximum price invalid
  rm --> ui : ValidationException
  ui --> user : "Error: ..."
else valid
  {call("rm", "rooms", "getAllRooms()", "List<Room>").strip()}
  loop for each room matching type and maximum price
    {self_call("rm", "isRoomFree(number, in, out)").strip()}
  end
  rm --> ui : List<Room>
  ui --> user : "Room n | type | $price/night | Capacity" for each room, or "No available rooms found."
end
deactivate rm
deactivate ui
""")

diagram("24_seq_uc04_make_reservation", "UC-04 Make Reservation (extends UC-03)", "Guest / Staff", [UI, GM, RM, V, ROOMS, DS], f"""
note over user, ui : continues inside searchRooms() after UC-03 has listed the available rooms
activate ui
ui --> user : "Make a reservation? (y/n)"
user -> ui : "y"
{self_call("ui", "makeReservation(available, in, out)")}ui --> user : "Enter room number"
user -> ui : "room number"
alt room number is not among the search results
  ui --> user : "Please select an available room."
else room is among the search results
  opt user is Staff
    ui --> user : "Enter guest ID"
    user -> ui : "guest ID"
  end
{call("ui", "gm", "findGuest(guestId)", "guest")}alt guest is null
    ui --> user : "Guest not found."
  else guest found
{call("ui", "rm", "quote(number, in, out, user)", "total")}    ui --> user : "Total reservation cost: $...", "Confirm reservation? (y/n)"
    user -> ui : "y or n"
    alt user declines
      ui --> user : "Reservation not created."
    else user confirms
      ui -> rm : makeReservation(guest, number, in, out, user)
      activate rm
{req("rm", "GUEST, STAFF")}{call("rm", "v", "validateDates(in, out)")}{self_call("rm", "isRoomFree(number, in, out)")}      alt room not free, guest unknown or booking for another guest
        rm --> ui : RoomNotAvailableException / ValidationException
        ui --> user : "Error: ..."
      else booking allowed
        {call("rm", "rooms", "findRoom(number)", "room").strip()}
        rm -> rm : createWithUniqueId(guest, room, in, out)
        activate rm
        create "<u>res : Reservation</u>" as res
        rm -> res : new(guest, room, in, out, rate)
        deactivate rm
{save("rm")}        rm --> ui : Reservation
        ui --> user : "Reservation successful.", "Reservation ID: ..."
      end
      deactivate rm
    end
  end
end
deactivate ui
""")

diagram("25_seq_uc05_cancel", "UC-05 Cancel Reservation", "Guest / Staff / Administrator", [UI, RM, V, RES, DS], f"""
user -> ui : cancelReservation()
activate ui
ui -> rm : getReservation(id, user)
activate rm
{req("rm", "GUEST, STAFF, ADMINISTRATOR")}{self_call("rm", "findReservation(id)")}alt not found, or a guest asks for another guest's reservation
  rm --> ui : ReservationNotFoundException / ValidationException
  ui --> user : "Error: ..."
else found
  rm --> ui : Reservation
  deactivate rm
  ui --> user : "Room: n", "Status: s", "Confirm cancellation? (y/n)"
  user -> ui : "y or n"
  opt user confirms
  ui -> rm : cancelReservation(id, user)
  activate rm
  {self_call("rm", "getReservation(id, user)").strip()}
  rm -> res : cancel()
  activate res
  alt status is CONFIRMED
    res --> rm : status = CANCELLED
    deactivate res
    {save("rm").strip()}
    rm --> ui
    ui --> user : "Reservation cancelled successfully."
  else status is not CONFIRMED
    res --> rm : IllegalStateException
    rm --> ui : IllegalStateException
    ui --> user : "Error: Invalid reservation status"
  end
  deactivate rm
  end
end
deactivate ui
""")

diagram("26_seq_uc06_check_in", "UC-06 Check In Guest", "Staff", [UI, RM, V, RES, ROOM, DS], f"""
user -> ui : checkInGuest()
activate ui
{call("ui", "rm", "getReservation(id, user)", "Reservation")}{self_call("ui", "displayReservation(reservation)")}ui --> user : "Confirm check-in? (y/n)"
user -> ui : "y or n"
opt user confirms
ui -> rm : checkIn(id, user)
activate rm
{req("rm", "STAFF")}{self_call("rm", "findReservation(id)")}{call("rm", "res", "canCheckIn(today)", "eligible")}alt not CONFIRMED, not arrival day, or room not available
  rm --> ui : ValidationException
  ui --> user : "Error: Reservation or room is not eligible for check-in"
else eligible
  {call("rm", "res", "checkIn()").strip()}
  {call("rm", "room", "setStatus(OCCUPIED)").strip()}
{save("rm")}  rm --> ui
  ui --> user : "Guest checked in successfully."
end
deactivate rm
end
deactivate ui
""")

diagram("27_seq_uc07_check_out", "UC-07 Check Out Guest", "Staff", [UI, RM, V, RES, ROOM, DS], f"""
user -> ui : checkOutGuest()
activate ui
{call("ui", "rm", "getReservation(id, user)", "Reservation")}{self_call("ui", "displayReservation(reservation)")}ui -> rm : getFinalBill(id, user)
activate rm
{req("rm", "STAFF")}{self_call("rm", "findReservation(id)")}alt guest is not checked in
  rm --> ui : IllegalStateException
  ui --> user : "Error: Guest not checked in"
else checked in
  {call("rm", "res", "calculateTotal()", "total").strip()}
  rm --> ui : total
  deactivate rm
  ui --> user : "Final bill: $...", "Confirm check-out? (y/n)"
  user -> ui : "y or n"
  alt user confirms
    ui -> rm : checkOut(id, user)
    activate rm
    {req("rm", "STAFF").strip()}
    {self_call("rm", "findReservation(id)").strip()}
    {call("rm", "res", "checkOut()").strip()}
    {call("rm", "room", "setStatus(AVAILABLE)").strip()}
{save("rm")}    rm --> ui
    deactivate rm
    ui --> user : "Guest checked out successfully."
  else user declines
    ui --> user : "Check-out aborted."
  end
end
deactivate ui
""")

diagram("28_seq_uc08_history", "UC-08 View Reservation History", "Guest / Staff / Administrator", [UI, RM, V, RES], f"""
user -> ui : history()
activate ui
opt user is Staff or Administrator
  ui --> user : prompts for guest ID, room number, from and to dates
  user -> ui : filters
end
ui -> rm : getHistory(user, guestId, roomNumber, from, to)
activate rm
{req("rm", "GUEST, STAFF, ADMINISTRATOR")}alt role not allowed, or "to" is not after "from"
  rm --> ui : ValidationException
  ui --> user : "Error: ..."
else valid
  loop for each reservation
    rm -> res : getGuest(), getRoom(), getCheckInDate(), getCheckOutDate()
    activate res
    res --> rm
    deactivate res
  end
  rm --> ui : List<Reservation>
  loop for each reservation
    {self_call("ui", "displayReservation(reservation)").strip()}
  end
  ui --> user : "No reservations found." when the list is empty
end
deactivate rm
deactivate ui
""")

diagram("29_seq_uc09_guest_information", "UC-09 Manage Guest Information", "Staff", [UI, GM, V, IDG, part("existing", "existing : Guest"), DS], f"""
user -> ui : manageGuests()
activate ui
alt Search Guests
  {self_call("ui", "searchGuests()").strip()}
  ui -> gm : searchGuests(query, user)
  activate gm
  {req("gm", "STAFF").strip()}
  gm --> ui : List<Guest>
  deactivate gm
  loop for each guest found
    {self_call("ui", "displayGuest(guest)").strip()}
  end
else Add Guest
  {self_call("ui", "addGuest()").strip()}
  {call("ui", "ids", "newId(\"G\")", "guestId").strip()}
  {call("ui", "gm", "findGuest(guestId)", "null if the ID is unused").strip()}
  create "<u>g : Guest</u>" as g
  ui -> g : new(guestId, name, email, phone)
  ui -> gm : saveGuest(g, true, user)
  activate gm
  {req("gm", "STAFF").strip()}
  {call("gm", "v", "validateGuest(name, email, phone)").strip()}
  alt invalid details or email already used
    gm --> ui : ValidationException
    ui --> user : "Error: ..."
  else valid
{save("gm")}    gm --> ui
    ui --> user : "Guest added successfully.", "Guest ID: ..."
  end
  deactivate gm
else Edit Guest
  {self_call("ui", "editGuest()").strip()}
  {call("ui", "gm", "findGuest(id)", "existing guest").strip()}
  alt guest not found
    ui --> user : "Guest not found."
  else guest exists
  {self_call("ui", "displayGuest(existing)").strip()}
  create "<u>updated : Guest</u>" as upd
  ui -> upd : new(id, name, email, phone)
  ui -> gm : saveGuest(updated, false, user)
  activate gm
  {req("gm", "STAFF").strip()}
  {call("gm", "v", "validateGuest(name, email, phone)").strip()}
  alt invalid details or email already used
    gm --> ui : ValidationException
    ui --> user : "Error: ..."
  else valid
    {call("gm", "existing", "updateContact(name, email, phone)").strip()}
{save("gm")}    gm --> ui
    ui --> user : "Guest updated successfully."
  end
  deactivate gm
  end
end
deactivate ui
""")

diagram("31_seq_uc11_add_room", "UC-11 Add Room", "Administrator", [UI, ROOMS, V, DS], f"""
user -> ui : manageRooms()
activate ui
ui --> user : "Room Management" menu
user -> ui : "2" (Add Room)
{self_call("ui", "addRoom()")}ui --> user : prompts for number, type, price and capacity
create "<u>room : Room</u>" as room
ui -> room : new(number, type, price, capacity)
alt number, price or capacity invalid
  room --> ui : IllegalArgumentException
  ui --> user : "Error: ..."
else room object created
  ui -> rooms : addRoom(room, user)
  activate rooms
{req("rooms", "ADMINISTRATOR")}{call("rooms", "v", "validateRoom(room)")}  alt role invalid or room number already used
    rooms --> ui : ValidationException
    ui --> user : "Error: ..."
  else valid and number unused
{save("rooms")}    rooms --> ui
    ui --> user : "Room added successfully."
  end
  deactivate rooms
end
deactivate ui
""")

diagram("32_seq_uc12_edit_room", "UC-12 Edit Room", "Administrator", [UI, ROOMS, V, part("room", "room : Room"), DS], f"""
user -> ui : manageRooms()
activate ui
ui --> user : "Room Management" menu
user -> ui : "3" (Edit Room)
{self_call("ui", "editRoom()")}ui --> user : prompts for the room number
{call("ui", "rooms", "findRoom(number)", "existing room or null").strip()}
alt room is null or retired
  ui --> user : "Room not found."
else room exists
{self_call("ui", "displayRoom(existing)")}ui --> user : prompts for new type, price and capacity (blank keeps the old value)
create "<u>edited : Room</u>" as edited
ui -> edited : new(number, type, price, capacity)
alt number, price or capacity invalid
  edited --> ui : IllegalArgumentException
  ui --> user : "Error: ..."
else room object created
  ui -> rooms : editRoom(edited, user)
  activate rooms
{req("rooms", "ADMINISTRATOR")}{call("rooms", "v", "validateRoom(edited)")}{self_call("rooms", "requireRoom(number)")}  alt role invalid or room not found
    rooms --> ui : ValidationException
    ui --> user : "Error: ..."
  else valid
    {call("rooms", "room", "updateDetails(type, price, capacity)").strip()}
{save("rooms")}    rooms --> ui
    ui --> user : "Room updated successfully."
  end
  deactivate rooms
end
end
deactivate ui
""")

diagram("33_seq_uc13_remove_room", "UC-13 Remove Room", "Administrator", [UI, ROOMS, V, part("room", "room : Room"), DS], f"""
user -> ui : manageRooms()
activate ui
ui --> user : "Room Management" menu
user -> ui : "4" (Remove Room)
{self_call("ui", "removeRoom()")}ui --> user : prompts for the room number, "Confirm removal? (y/n)"
user -> ui : "y or n"
opt user confirms
ui -> rooms : removeRoom(number, user)
activate rooms
{req("rooms", "ADMINISTRATOR")}{self_call("rooms", "requireRoom(number)")}{self_call("rooms", "hasActiveReservations(number)")}alt room not found, occupied, or has active bookings
  rooms --> ui : ValidationException
  ui --> user : "Error: ..."
else free to retire
  {call("rooms", "room", "retire()").strip()}
{save("rooms")}  rooms --> ui
  ui --> user : "Room removed successfully."
end
deactivate rooms
end
deactivate ui
""")

diagram("34_seq_uc14_change_room_status", "UC-14 Change Room Status", "Administrator", [UI, ROOMS, V, part("room", "room : Room"), DS], f"""
user -> ui : manageRooms()
activate ui
ui --> user : "Room Management" menu
user -> ui : "5" (Change Room Status)
{self_call("ui", "changeRoomStatus()")}ui --> user : prompts for the room number and the new status (AVAILABLE or MAINTENANCE)
ui -> rooms : setRoomStatus(number, status, user)
activate rooms
{req("rooms", "ADMINISTRATOR")}{self_call("rooms", "requireRoom(number)")}opt status is MAINTENANCE
  {self_call("rooms", "hasActiveReservations(number)").strip()}
end
alt status OCCUPIED, room occupied, or maintenance with active bookings
  rooms --> ui : ValidationException
  ui --> user : "Error: Room status change prohibited"
else allowed
  {call("rooms", "room", "setStatus(status)").strip()}
{save("rooms")}  rooms --> ui
  ui --> user : "Room status updated successfully."
end
deactivate rooms
deactivate ui
""")
print("sequence diagrams written to", OUT)
