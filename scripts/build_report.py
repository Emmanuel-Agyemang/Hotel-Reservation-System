#!/usr/bin/env python3
"""Builds docs/Hotel_Reservation_System_Report.docx (cover, contents, numbered chapters, figures, tables).
Usage: python3 scripts/build_report.py     (needs python-docx, Pillow and the PNGs in docs/uml;
LibreOffice + pdftotext are used, when present, to fill in the page numbers of the contents pages)"""
import os, re, subprocess, sys, tempfile
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

UML = "docs/uml/"
OUT = "docs/Hotel_Reservation_System_Report.docx"
REPO = "https://github.com/Emmanuel-Agyemang/Hotel-Reservation-System"
BODY, HEAD, NAVY, GREY = "Times New Roman", "Arial", RGBColor(0x1F, 0x38, 0x64), RGBColor(0x59, 0x59, 0x59)

def build(pages, toc=None):
    doc = Document()
    heads, figs, tabs = [], [], []          # recorded for the contents pages

    # ------------------------------------------------------------ styles
    n = doc.styles["Normal"]
    n.font.name = BODY; n.font.size = Pt(11); n.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)
    n.paragraph_format.space_after = Pt(6); n.paragraph_format.line_spacing = 1.12
    for name, size, before, after in (("Heading 1", 22, 0, 14), ("Heading 2", 14, 16, 5), ("Heading 3", 11.5, 10, 3)):
        st = doc.styles[name]; st.font.name = HEAD; st.font.size = Pt(size); st.font.bold = True; st.font.color.rgb = NAVY
        st.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD); st.element.rPr.rFonts.set(qn("w:ascii"), HEAD); st.element.rPr.rFonts.set(qn("w:hAnsi"), HEAD)
        st.paragraph_format.space_before = Pt(before); st.paragraph_format.space_after = Pt(after); st.paragraph_format.keep_with_next = True
    lb = doc.styles["List Bullet"]; lb.font.name = BODY; lb.font.size = Pt(11)

    def set_page(s, landscape):
        s.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        s.page_width, s.page_height = (Inches(11), Inches(8.5)) if landscape else (Inches(8.5), Inches(11))
        if landscape:
            s.left_margin = s.right_margin = Inches(0.7); s.top_margin = s.bottom_margin = Inches(0.7)
        else:
            s.left_margin = s.right_margin = Inches(1.05); s.top_margin = Inches(1.0); s.bottom_margin = Inches(0.95)
        s.header_distance = s.footer_distance = Inches(0.4)

    def pgnum(s, fmt, start):
        el = OxmlElement("w:pgNumType"); el.set(qn("w:fmt"), fmt); el.set(qn("w:start"), str(start))
        for old in s._sectPr.findall(qn("w:pgNumType")): s._sectPr.remove(old)
        s._sectPr.find(qn("w:pgMar")).addnext(el)

    def section(landscape=False, fmt=None, start=None):
        s = doc.add_section(WD_SECTION.NEW_PAGE); set_page(s, landscape)
        s.different_first_page_header_footer = False
        for old in s._sectPr.findall(qn("w:pgNumType")): s._sectPr.remove(old)
        if fmt: pgnum(s, fmt, start)
        return s

    # first section: cover (no header, footer or page number)
    s0 = doc.sections[0]; set_page(s0, False); s0.different_first_page_header_footer = True
    hp = s0.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run("Hotel Reservation System  |  Final Project Report"); r.font.size = Pt(9); r.font.name = HEAD; r.font.color.rgb = GREY
    pPr = hp._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "4"), ("space", "4"), ("color", "A6A6A6")): b.set(qn("w:" + k), v)
    bd.append(b); pPr.append(bd)
    fp = s0.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    fr = OxmlElement("w:r"); rp = OxmlElement("w:rPr"); sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "19"); rp.append(sz); fr.append(rp)
    ft = OxmlElement("w:t"); ft.text = "1"; fr.append(ft); fld.append(fr); fp._p.append(fld)

    # ------------------------------------------------------------ helpers
    def para(text="", bold=False, italic=False, size=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=None, color=None, font=None, keep=False):
        p = doc.add_paragraph(); p.alignment = align
        if text:
            r = p.add_run(text); r.bold = bold; r.italic = italic
            if size: r.font.size = Pt(size)
            if color is not None: r.font.color.rgb = color
            if font: r.font.name = font; r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
        if after is not None: p.paragraph_format.space_after = Pt(after)
        if keep: p.paragraph_format.keep_with_next = True
        return p

    def H(level, text, newpage=False):
        h = doc.add_heading(text, level)
        if newpage: h.paragraph_format.page_break_before = True
        if level == 1:
            pPr = h._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
            for k, v in (("val", "single"), ("sz", "8"), ("space", "6"), ("color", "1F3864")): b.set(qn("w:" + k), v)
            bd.append(b); pPr.append(bd)
        if level <= 3: heads.append((level, text))
        return h

    def bullets(items):
        for it in items:
            p = doc.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(3); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if isinstance(it, tuple):
                r = p.add_run(it[0]); r.bold = True; p.add_run(it[1])
            else:
                p.add_run(it)

    def code(lines):
        for l in lines:
            p = para(l, size=9.5, font="Courier New", align=WD_ALIGN_PARAGRAPH.LEFT, after=0)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.left_indent = Inches(0.25)
        para("", after=2)

    def link(p, url, size=11):
        rid = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
        h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
        r = OxmlElement("w:r"); rp = OxmlElement("w:rPr")
        c = OxmlElement("w:color"); c.set(qn("w:val"), "1F3864"); u = OxmlElement("w:u"); u.set(qn("w:val"), "single")
        s_ = OxmlElement("w:sz"); s_.set(qn("w:val"), str(int(size * 2)))
        rp.append(c); rp.append(u); rp.append(s_); r.append(rp)
        t = OxmlElement("w:t"); t.text = url; r.append(t); h.append(r); p._p.append(h)

    def caption(kind, text, align=WD_ALIGN_PARAGRAPH.CENTER, keep=False):
        lst = figs if kind == "Figure" else tabs
        label = f"{kind} {len(lst) + 1}."
        lst.append((label, text))
        p = doc.add_paragraph(); p.alignment = align; p.paragraph_format.space_after = Pt(8 if kind == "Table" else 4)
        p.paragraph_format.space_before = Pt(8 if kind == "Table" else 2); p.paragraph_format.keep_with_next = keep
        r = p.add_run(label + " "); r.bold = True; r.font.size = Pt(10); r.font.name = HEAD
        r = p.add_run(text); r.font.size = Pt(10); r.font.name = HEAD; r.font.color.rgb = GREY

    def border(el_parent, tag, **kw):
        e = OxmlElement("w:" + tag)
        for k, v in kw.items(): e.set(qn("w:" + k), str(v))
        el_parent.append(e)

    def table(title, header, rows, widths, font=9.5, bold_first=False, center=False):
        if title: caption("Table", title, align=WD_ALIGN_PARAGRAPH.LEFT, keep=True)
        t = doc.add_table(rows=1, cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        tblPr = t._tbl.tblPr; tb = OxmlElement("w:tblBorders")
        border(tb, "top", val="single", sz=12, color="1F3864"); border(tb, "bottom", val="single", sz=12, color="1F3864")
        border(tb, "insideH", val="single", sz=4, color="D0D0D0"); tblPr.append(tb)
        cm = OxmlElement("w:tblCellMar")
        for side, w in (("top", 50), ("left", 90), ("bottom", 50), ("right", 90)): border(cm, side, w=w, type="dxa")
        tblPr.append(cm)
        def fill(cell, text, bold, color=None, mid=False):
            cell.text = ""; p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.05
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if mid else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(text); r.bold = bold; r.font.size = Pt(font)
            if color is not None: r.font.color.rgb = color; r.font.name = HEAD
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]; fill(c, h, True, NAVY, center and i > 0)
            tcPr = c._tc.get_or_add_tcPr(); tcb = OxmlElement("w:tcBorders"); border(tcb, "bottom", val="single", sz=8, color="1F3864"); tcPr.append(tcb)
        trPr = t.rows[0]._tr.get_or_add_trPr(); trPr.append(OxmlElement("w:tblHeader"))
        for row in rows:
            tr = t.add_row(); tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for i, v in enumerate(row): fill(tr.cells[i], str(v), bold_first and i == 0, None, center and i > 0)
        grid = t._tbl.tblGrid
        for i, w in enumerate(widths): grid.findall(qn("w:gridCol"))[i].set(qn("w:w"), str(int(w * 1440)))
        for row in t.rows:
            for i, w in enumerate(widths): row.cells[i].width = Inches(w)
        para("", after=4)

    def picture(fn, max_w, max_h, text):
        w, h = Image.open(UML + fn).size
        scale = min(max_w / w, max_h / h)
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(UML + fn, width=Inches(w * scale))
        caption("Figure", text)

    def leader_line(label, page, indent=0.0, bold=False, size=11, width=6.4):
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0.5 if not bold else 1); p.paragraph_format.space_before = Pt(4 if bold else 0); p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Inches(indent); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pPr = p._p.get_or_add_pPr(); tabs_ = OxmlElement("w:tabs"); tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right"); tab.set(qn("w:leader"), "dot"); tab.set(qn("w:pos"), str(int(width * 1440))); tabs_.append(tab); pPr.append(tabs_)
        r = p.add_run(label + "\t" + str(page)); r.bold = bold; r.font.size = Pt(size)
        return p

    # ------------------------------------------------------------ cover page
    L = WD_ALIGN_PARAGRAPH.LEFT
    def cover(text, size, bold=False, color=None, font=HEAD, before=0, after=0, spacing=None, line=None):
        p = para(text, size=size, bold=bold, color=color, font=font, align=L, after=after)
        p.paragraph_format.space_before = Pt(before)
        if line: p.paragraph_format.line_spacing = line
        if spacing:
            for r in p.runs:
                sp = OxmlElement("w:spacing"); sp.set(qn("w:val"), str(spacing)); r._element.get_or_add_rPr().append(sp)
        return p
    def cover_rule(width, before=0, after=0):
        p = para("", after=after); p.paragraph_format.space_before = Pt(before); p.paragraph_format.line_spacing = 0.5
        pPr = p._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); b = OxmlElement("w:top")
        for k, v in (("val", "single"), ("sz", str(width)), ("space", "1"), ("color", "1F3864")): b.set(qn("w:" + k), v)
        bd.append(b); pPr.append(bd)
    cover_rule(36, 0, 0)
    cover("OBJECT-ORIENTED PROGRAMMING   |   FINAL PROJECT", 10, True, GREY, before=48, spacing=24)
    cover("Hotel Reservation System", 42, True, NAVY, before=26, line=1.0)
    cover("Analysis, Design and Implementation of a Role-Based Reservation Application in Java", 16, False, GREY, before=12, after=0, line=1.2)
    cover_rule(12, 22, 0)
    cover("GROUP", 9, True, NAVY, before=34, spacing=30)
    cover("Group 30", 15, False, RGBColor(0, 0, 0), font=BODY, before=8)
    cover("AUTHORS", 9, True, NAVY, before=26, spacing=30)
    cover("Emmanuel Agyemang", 15, False, RGBColor(0, 0, 0), font=BODY, before=8)
    cover("eda6684", 10.5, False, GREY, before=0)
    cover("Timilehin Awaye", 15, False, RGBColor(0, 0, 0), font=BODY, before=12)
    cover("tta2020", 10.5, False, GREY, before=0)
    cover("Sean Alliman", 15, False, RGBColor(0, 0, 0), font=BODY, before=12)
    cover("sia4979", 10.5, False, GREY, before=0)
    cover("SOURCE CODE", 9, True, NAVY, before=22, spacing=30)
    p = para("", align=L, after=0); p.paragraph_format.space_before = Pt(8); link(p, REPO, 11.5)
    cover("DATE OF SUBMISSION", 9, True, NAVY, before=18, spacing=30)
    cover("December 9, 2026", 11.5, False, RGBColor(0, 0, 0), font=BODY, before=8)

    # ------------------------------------------------------------ table of work
    section(False, "lowerRoman", 2)
    p = para("Table of Work", bold=True, size=22, color=NAVY, font=HEAD, align=L, after=4)
    para("An x marks the parts of the project that each student worked on. The detailed division of work is in Appendix A.", size=10.5, align=L, after=10)
    X = "x"
    table(None, ["", "Emmanuel Agyemang", "Timilehin Awaye", "Sean Alliman"], [
        ["Project description", X, "", X],
        ["Use cases diagram(s) and description", X, "", X],
        ["Sequence diagrams", X, X, ""],
        ["Class diagram(s)", X, X, ""],
        ["Implementation", X, X, X],
        ["Conclusion", X, "", ""]], [2.5, 1.3, 1.3, 1.3], 11, bold_first=True, center=True)

    # ------------------------------------------------------------ table of contents
    p = para("Table of Contents", bold=True, size=22, color=NAVY, font=HEAD, align=L, after=8)
    p.paragraph_format.page_break_before = True
    for level, text in (toc or []):
        label = re.sub(r"\s{2,}", "  ", text)
        pg = pages.get(text, "")
        leader_line(label, pg, indent=0.0 if level == 1 else 0.25 if level == 2 else 0.55,
                    bold=(level == 1), size=10.5 if level == 1 else 10, width=6.4)

    section(False, "decimal", 1)
    # ------------------------------------------------------------ 1 system analysis
    H(1, "1  System Analysis")
    H(2, "1.1  General description, goals and benefits")
    para("The Hotel Reservation System is a Java application that lets a hotel manage its rooms, its guests and their reservations. "
         "A guest can search for a room, book it, and cancel or review the booking. Front-desk staff can book on behalf of guests, check "
         "guests in and out, and keep guest records. Administrators maintain the room inventory. Everything is saved to a file, so the data "
         "survives a restart.")
    para("Goals. The design follows four goals:", keep=True)
    bullets([("Correctness. ", "No room can be booked twice for the same night, and a reservation can only move through legal states (confirmed, checked in, checked out, cancelled)."),
             ("Security. ", "Passwords are stored as salted PBKDF2 hashes, and every operation performed on behalf of a user checks the caller's role before it does anything."),
             ("Integrity. ", "Data is written atomically. If a save fails, the change is undone in memory, so the file and the running program never disagree."),
             ("Maintainability. ", "Data, business rules, storage and the user interface are separate classes in separate packages, and the managers depend on an interface rather than on the file implementation.")])
    para("Benefits. The hotel works from one source of truth instead of separate paper or spreadsheet records. Availability is always correct, every reservation keeps its history, "
         "and each kind of user can see and change only what their role allows. Guests can book without contacting the front desk, and staff spend less time on bookkeeping.")
    H(2, "1.2  Users of the system")
    para("The system has three kinds of users, each with a different set of permissions.", keep=True)
    bullets([("Guest. ", "Registers an account, searches for available rooms, books a room for themselves, and cancels or views their own reservations."),
             ("Staff. ", "Books for any guest, cancels reservations, checks guests in and out, views the full reservation history, and manages guest records."),
             ("Administrator. ", "Adds, edits and retires rooms, sets a room to available or under maintenance, cancels reservations and views the full history.")])
    H(2, "1.3  Special requirements")
    bullets([("Performance. ", "The program is interactive and keeps all data in memory, so searches and bookings respond immediately for the data volume of a single hotel. Every change rewrites the data file, which is acceptable at this size."),
             ("Interfaces. ", "A text menu interface on the command line, using keyboard input only. Data is stored in a local file (data/hotel.bin). There is no network access."),
             ("Constraints. ", "Java 17 and its standard library only; no external libraries. One instance of the program at a time, because the data file is not locked."),
             ("Reliability. ", "Saves are atomic, a failed save is undone in memory, a damaged or foreign data file is rejected on loading, and all input is validated before it is used. The test suite and the diagram checker are described in Section 3.5."),
             ("Security. ", "Salted PBKDF2 password hashes, and a role check in the service layer for every operation done on behalf of a user.")])

    H(2, "1.4  Use cases")
    para("A use case states what the software is used for; how the system does it is shown separately in the sequence diagrams of Section 2.1. "
         "Saving to the data file, validating input and calculating the total price are steps inside the use cases, not use cases of their own. "
         "Logging out and exiting the program are not use cases either. The system has fourteen use cases, numbered UC-01 to UC-14, and three actors: "
         "Guest, Staff and Administrator.")
    para("Two relationships are used. Make Reservation is offered only from the search results, so it extends Search Available Rooms. Adding, editing, "
         "removing and changing the status of a room are different goals that are all kinds of managing rooms, so UC-11 to UC-14 are specializations of "
         "the abstract use case Manage Rooms (UC-10). Figure 1 on the next page shows the use case diagram; Table 1 lists the relationships.")
    table("Relationships between use cases", ["Relationship", "From (arrow starts)", "To (arrow points to)"], [
        ["«extend»", "UC-04 Make Reservation", "UC-03 Search Available Rooms"],
        ["Generalization", "UC-11 Add Room", "UC-10 Manage Rooms"],
        ["Generalization", "UC-12 Edit Room", "UC-10 Manage Rooms"],
        ["Generalization", "UC-13 Remove Room", "UC-10 Manage Rooms"],
        ["Generalization", "UC-14 Change Room Status", "UC-10 Manage Rooms"]], [1.5, 2.45, 2.45], 10)

    section(True)
    H(2, "1.5  Use case diagram")
    picture("01_use_case_diagram.png", 9.2, 5.75, "Use case diagram of the Hotel Reservation System")

    section(False)
    H(2, "1.6  Use case descriptions")
    para("Each use case is described by an overview, the use cases it is related to, and the actors that take part in it (Table 2).", keep=True)
    UC = [
     ("UC-01 Log In", "The user enters their email and password. The system opens the menu for the user's role (guest, staff or administrator). If the credentials are wrong an error is shown and the user can try again.", "None", "Guest, Staff, Administrator"),
     ("UC-02 Register Account", "A new guest enters a name, email, phone and a password of at least 8 characters to create an account. The email must be valid and not already in use. Staff and administrator accounts cannot be created this way.", "None", "Guest"),
     ("UC-03 Search Available Rooms", "The user enters a check-in date and a check-out date, and optionally a room type and a maximum nightly price. The system lists every matching room that is free for the whole stay, or says that no rooms are available. Check-in must be today or later and check-out must be after check-in.", "Extended by UC-04", "Guest, Staff"),
     ("UC-04 Make Reservation", "Optional step offered from the search results. The user selects a room and sees the total price (nights multiplied by the nightly rate). After the user confirms, the system saves the reservation and shows its reservation ID. A guest books only for themselves; staff choose the guest.", "«extend» UC-03", "Guest, Staff"),
     ("UC-05 Cancel Reservation", "The user enters a reservation ID, reviews the reservation and confirms. Only confirmed reservations can be cancelled, and guests can cancel only their own. The cancelled reservation no longer blocks the room, so the room can be booked again for those dates, and the reservation stays in the history as cancelled.", "None", "Guest, Staff, Administrator"),
     ("UC-06 Check In Guest", "When a guest arrives, staff open the reservation and confirm. Check-in is allowed only on the arrival day, for a confirmed reservation, and when the room is empty. The reservation becomes checked in and the room occupied.", "None", "Staff"),
     ("UC-07 Check Out Guest", "When a guest leaves, staff enter the reservation ID and the system shows the final bill. After staff confirm the check-out, the reservation is checked out and the room becomes available.", "None", "Staff"),
     ("UC-08 View Reservation History", "A guest sees their own reservations. Staff and administrators can filter by guest, room and date range. Each entry shows the ID, guest, room, dates, status and total.", "None", "Guest, Staff, Administrator"),
     ("UC-09 Manage Guest Information", "Staff search for guests and add or edit guest records (name, email, phone). The email must be valid and unique.", "None", "Staff"),
     ("UC-10 Manage Rooms (abstract)", "General goal: the administrator maintains the hotel's room inventory. It is performed through UC-11 to UC-14.", "Specialized by UC-11 to UC-14", "Administrator"),
     ("UC-11 Add Room", "The administrator enters a room number, type, nightly price and capacity. The number must be unused and the price above zero.", "Specializes UC-10", "Administrator"),
     ("UC-12 Edit Room", "The administrator changes the type, price or capacity of a room. Existing reservations keep the rate they were booked at.", "Specializes UC-10", "Administrator"),
     ("UC-13 Remove Room", "The administrator retires a room after confirming. It is refused while a guest is in the room or the room has active or upcoming reservations. A retired room stays in the history.", "Specializes UC-10", "Administrator"),
     ("UC-14 Change Room Status", "The administrator marks a room Available or Under Maintenance. Maintenance is refused while the room has active or upcoming reservations. Occupied is set only by check-in.", "Specializes UC-10", "Administrator")]
    caption("Table", "Use case descriptions (one table per use case)", align=WD_ALIGN_PARAGRAPH.LEFT, keep=True)
    def shade(cell, fill_hex):
        tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill_hex); tcPr.append(sh)
    def uc_table(name, overview, related, actors):
        t = doc.add_table(rows=4, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        tblPr = t._tbl.tblPr; tb = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            border(tb, side, val="single", sz=6, color="1F3864")
        tblPr.append(tb)
        cm = OxmlElement("w:tblCellMar")
        for side, w in (("top", 45), ("left", 90), ("bottom", 45), ("right", 90)): border(cm, side, w=w, type="dxa")
        tblPr.append(cm)
        top = t.rows[0].cells[0].merge(t.rows[0].cells[1]); shade(top, "1F3864")
        top.text = ""; pp = top.paragraphs[0]; pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.keep_with_next = True
        r = pp.add_run("UC Reference Name/Number:  "); r.bold = True; r.font.size = Pt(10); r.font.name = HEAD; r.font.color.rgb = RGBColor(255, 255, 255)
        r = pp.add_run(name); r.bold = True; r.font.size = Pt(10); r.font.name = HEAD; r.font.color.rgb = RGBColor(0xD9, 0xE2, 0xF3)
        for i, (lab, val) in enumerate((("Overview", overview), ("Related use cases:", related), ("Actors", actors)), start=1):
            a, b = t.rows[i].cells
            shade(a, "D9E2F3")
            a.text = ""; pa = a.paragraphs[0]; pa.paragraph_format.space_after = Pt(0); pa.paragraph_format.keep_with_next = i < 3
            ra = pa.add_run(lab); ra.bold = True; ra.font.size = Pt(9.5); ra.font.name = HEAD
            b.text = ""; pb = b.paragraphs[0]; pb.paragraph_format.space_after = Pt(0); pb.paragraph_format.line_spacing = 1.05
            pb.paragraph_format.keep_with_next = i < 3; pb.alignment = WD_ALIGN_PARAGRAPH.LEFT
            rb = pb.add_run(val); rb.font.size = Pt(9.5)
        for row in t.rows: row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        grid = t._tbl.tblGrid
        for i, w in enumerate((1.45, 4.95)): grid.findall(qn("w:gridCol"))[i].set(qn("w:w"), str(int(w * 1440)))
        for row in t.rows:
            for i, w in enumerate((1.45, 4.95)):
                if i < len(row.cells): row.cells[i].width = Inches(w)
        sp = para("", after=5); sp.paragraph_format.line_spacing = 0.6
    for name, overview, related, actors in UC:
        uc_table(name, overview, related, actors)

    # ------------------------------------------------------------ 2 system design
    section(False)
    H(1, "2  System Design")
    para("This chapter presents the sequence diagrams (Section 2.1), the class diagrams (Section 2.2) and the object-oriented principles and design patterns behind the design (Sections 2.3 to 2.5).")
    H(2, "2.1  Sequence diagrams")
    para("A sequence diagram shows how the system carries out one use case. Each of the following pages shows one use case. Every message in a diagram is a method of the "
         "receiving class in the implementation; a script verifies this automatically for all 126 messages in the 13 diagrams. UC-10 is abstract and has no diagram of its own; "
         "UC-11 to UC-14 show how it is carried out.")
    para("Three conventions appear in many diagrams. Role checks call Validator.requireRole. Every change to the data is written through DataStore.saveOrUndo, which undoes the "
         "change in memory if saving fails. Alternative outcomes are drawn as labeled alt frames, and repeated steps as loop frames.")
    SEQ = [
     ("21_seq_uc01_login.png", "UC-01 Log In", "AuthenticationManager compares the entered password with the stored PBKDF2 hash. If it matches, the menu for the account's role is shown; otherwise an error is reported."),
     ("22_seq_uc02_register.png", "UC-02 Register Account", "The input is validated, a Guest and a UserAccount are created, and both are saved in one atomic step."),
     ("23_seq_uc03_search.png", "UC-03 Search Available Rooms", "The dates are validated and the manager returns every room that matches the filters and is free for the whole stay."),
     ("24_seq_uc04_make_reservation.png", "UC-04 Make Reservation", "After a search, the user selects a room and confirms the quoted total. The reservation is created with the current nightly rate and saved."),
     ("25_seq_uc05_cancel.png", "UC-05 Cancel Reservation", "The manager checks the caller's role and ownership, then moves the reservation to the cancelled state and saves it."),
     ("26_seq_uc06_check_in.png", "UC-06 Check In Guest", "Staff check a guest in on the arrival day. The reservation becomes checked in and the room occupied."),
     ("27_seq_uc07_check_out.png", "UC-07 Check Out Guest", "The final bill is calculated and shown. After staff confirm the check-out, the reservation is checked out and the room is released."),
     ("28_seq_uc08_history.png", "UC-08 View Reservation History", "Guests see only their own reservations; staff and administrators may filter by guest, room and dates."),
     ("29_seq_uc09_guest_information.png", "UC-09 Manage Guest Information", "Staff search for a guest and add or edit the guest record. Email addresses must be valid and unique."),
     ("31_seq_uc11_add_room.png", "UC-11 Add Room", "The administrator enters the room details. The Room constructor rejects a bad number, price or capacity, and the manager rejects a repeated room number."),
     ("32_seq_uc12_edit_room.png", "UC-12 Edit Room", "The administrator changes a room's type, price or capacity; a bad price or capacity is rejected when the Room object is created. Existing reservations keep the rate they were booked at."),
     ("33_seq_uc13_remove_room.png", "UC-13 Remove Room", "A room is retired, not deleted, and only if it has no active or upcoming reservations."),
     ("34_seq_uc14_change_room_status.png", "UC-14 Change Room Status", "The administrator sets a room to Available or Under Maintenance; maintenance is refused while reservations depend on the room.")]
    for i, (fn, title, blurb) in enumerate(SEQ):
        w_, h_ = Image.open(UML + fn).size
        tall = h_ > w_                      # tall diagrams get a portrait page so they stay readable
        section(not tall)
        H(3, f"2.1.{i + 1}  {title}")
        para(blurb, size=10.5, after=4)
        if tall:
            picture(fn, 6.4, 7.6, f"Sequence diagram: {title}")
        else:
            picture(fn, 9.5, 6.0, f"Sequence diagram: {title}")

    section(False)
    H(2, "2.2  Class diagrams")
    para("The class diagrams were generated from the compiled classes, so every class, attribute and method shown exists in the code. Each class box lists all of its attributes and "
         "all of its methods, including constructors, accessor methods and private helper methods, with the parameter types and the return type of every method. The design is presented as four diagrams: the domain "
         "model (Section 2.2.1), the four managers (Section 2.2.2), the user interface (Section 2.2.3) and the supporting classes (Section 2.2.4).")
    para("The notation is standard UML. A plus sign marks a public member, a minus sign a private member and a number sign a protected member; static members are underlined. "
         "A hollow triangle is generalization (inheritance) and a dashed line with a hollow triangle is realization (implementing an interface). An open arrow is an association "
         "that points to the class being used, a dashed open arrow is a dependency, and numbers at the ends of an association are multiplicities. Enumerations and interfaces carry a stereotype in guillemets.")
    para("To keep each diagram readable, the classes are split across pages, and a class that appears in a second diagram only to show a relationship is drawn without its members.")
    section(True)
    H(3, "2.2.1  Domain model")
    para("Guest and Staff specialize the abstract class Person. A Reservation links one Guest to one Room and carries its own status and the nightly rate that applied when it was booked. A UserAccount refers to its Guest only through the guest's ID (dashed line), and only accounts with the GUEST role have one.", size=10.5, after=4)
    picture("10_class_domain.png", 9.4, 5.75, "Domain model: entities, enumerations and their relationships")
    section(True)
    H(3, "2.2.2  The four managers")
    para("The four managers hold the business logic. They share one DataStore, and ReservationManager also uses RoomManager to check rooms. GuestManager, RoomManager and ReservationManager call Validator.requireRole to check the caller\'s role. AuthenticationManager does not, because it is used before a user has logged in; it applies the input rules of Validator instead.", size=10.5, after=4)
    picture("11_class_services.png", 9.4, 5.75, "The four managers and the DataStore")
    section(False)
    H(3, "2.2.3  User interface")
    para("MenuUI reads the user's entries and prints results, and it delegates the business logic to the four managers. It keeps the account of the logged-in user, shows the guest, staff or administrator menu for that role, builds the Guest and Room objects from the entries, and asks IdGenerator for the ID of a new guest.", size=10.5, after=4)
    picture("13_class_ui.png", 6.4, 7.7, "The user interface class")
    section(True)
    H(3, "2.2.4  Storage, utilities, exceptions and Main")
    para("FileDataStore implements the DataStore interface. Validator holds the input rules and the role check, IdGenerator creates readable identifiers, and three exception classes report errors the user can fix. Main creates the FileDataStore, the four managers and MenuUI, gives the managers the shared FileDataStore, and runs the first-start account setup (setupAccount) before the menus open. IdGenerator is called by Reservation, AuthenticationManager and MenuUI. FileDataStore writes and reads its contents through Snapshot, a private nested record.", size=10.5, after=4)
    picture("12_class_support.png", 9.5, 5.8, "Storage, utilities, exceptions and Main")


    section(False)
    H(2, "2.3  Object-oriented design principles")
    bullets([("Inheritance. ", "Guest and Staff extend the abstract class Person, which holds the contact details they share. Person is used only to share these fields: no code treats a Guest or a Staff as a Person, so the design does not depend on polymorphism. Staff members log in with a UserAccount that has the STAFF role, and the menus do not create Staff objects."),
             ("Encapsulation. ", "All fields are private. A reservation's status changes through cancel(), checkIn() and checkOut(), which allow only legal transitions; restoreStatus() exists only to undo a change when saving fails."),
             ("Programming to an interface. ", "The managers depend on the DataStore interface, not on the file implementation, so storage could be replaced without changing them."),
             ("Separation of concerns. ", "Model classes hold data and the rules about a single object, the four managers hold the business logic, and MenuUI handles the dialogue with the user: it reads the entries, builds the Guest and Room objects from them, and prints the results."),
             ("Custom exceptions. ", "ValidationException, RoomNotAvailableException and ReservationNotFoundException tell the user exactly what went wrong."),
             ("Association. ", "A Reservation is associated with one Guest and one Room. Both exist independently of any reservation. The DataStore holds the shared collections of guests, accounts, rooms and reservations.")])
    para("The design was also checked against the five SOLID principles. Where a principle is met only in part, the limit is stated.", keep=True)
    bullets([("Single responsibility. ", "Each class has one reason to change. Model classes hold data and the rules about one object, each manager serves one area (authentication, guests, rooms, reservations), Validator checks input, IdGenerator creates identifiers and FileDataStore handles persistence. Two classes are larger than the rest: ReservationManager covers the whole reservation life cycle because it is the facade for that area, and MenuUI holds all menus because it is the only class that talks to the user. It also builds the Guest and Room objects from the entries and asks IdGenerator for the ID of a new guest, which the managers could do instead."),
             ("Open/closed. ", "A new way of storing data is added by writing another DataStore implementation; the managers do not change. Adding a new user role or room type does require editing the enumerations and the checks that use them, which was accepted for a project of this size."),
             ("Liskov substitution. ", "The only class hierarchy is Person with Guest and Staff. The subclasses add data without changing the methods of Person, so they could replace a Person, and FileDataStore keeps the contract of the DataStore interface."),
             ("Interface segregation. ", "DataStore is small and cohesive: four collections plus loading and saving. Each manager uses only the collections it needs, although the interface is not split per manager."),
             ("Dependency inversion. ", "The managers receive a DataStore through their constructors and depend only on the interface; Main is the only place that creates the FileDataStore. ReservationManager creates its own Validator, which holds no state and so does not affect testing.")])
    H(2, "2.4  Facade pattern evaluation")
    para("Purpose of the pattern. A Facade gives clients one simplified interface to a larger, more complex subsystem, so that clients do not have to know which "
         "classes take part or in what order they must be called. It reduces dependencies between clients and the subsystem, and it does not stop advanced users from reaching the "
         "underlying classes when they need finer control.")
    para("Where the problem appears. Booking a room is not one step. The system must check the caller's role, validate the dates, look up the room, make sure no overlapping "
         "reservation exists, copy the current nightly rate, create the reservation and save it, undoing the change if saving fails. If the menu code had to perform these steps "
         "itself, every menu would repeat business rules, and a change to one rule would have to be made in several places.")
    para("How the design applies it. The four manager classes of the service package play the role of facades. Each one exposes a few intention-revealing operations and hides the "
         "subsystem behind them (Table 3). MenuUI sends each user action to a manager and never touches the data itself. An action can need more than one call (booking a room asks the ReservationManager for a quote and then to make the reservation, and the GuestManager for the guest), "
         "but inside each call the manager coordinates Validator, the model classes and the DataStore, as the sequence diagrams in Section 2.1 show.", keep=True)
    table("Managers as facades over their subsystems", ["Facade", "Operations the client calls", "Complexity hidden behind them"], [
        ["ReservationManager", "searchAvailable, quote, makeReservation, cancelReservation, checkIn, getFinalBill, checkOut, getHistory", "Role checks, date validation, overlap and availability rules, rate lookup, status transitions of Reservation and Room, billing, atomic save with rollback"],
        ["RoomManager", "addRoom, editRoom, removeRoom, setRoomStatus", "Role checks, room validation, unique room numbers, retiring instead of deleting, atomic save with rollback"],
        ["GuestManager", "findGuest, searchGuests, saveGuest", "Role checks, guest validation, unique email, atomic save with rollback"],
        ["AuthenticationManager", "login, register, provisionStaff", "Email and password rules, salted PBKDF2 hashing and verification, ID generation, account storage"]], [1.45, 2.35, 2.6], 9)
    para("Evaluation. The pattern fits well. The menus contain no business rules, each rule exists in exactly one place, and the managers can be tested without any user interface "
         "(ManagerTest and BookingRulesTest do exactly that). As the pattern allows, the model classes stay public, so nothing is locked away. Two limits are worth stating. First, the "
         "facade is split into four classes, so MenuUI still depends on four objects, and ReservationManager also depends on RoomManager. Second, a facade can grow into a \"god object\" if "
         "unrelated operations are added to it; keeping the four managers separate by subject prevents that.")
    para("Alternative considered. A single HotelFacade class could wrap the four managers, so that MenuUI would depend on one object instead of four. This was not adopted, "
         "because such a class would only forward calls: the managers are already the simplified interface and no complexity would be hidden by the extra layer. It would become "
         "worthwhile if a second front end (for example a graphical or web interface) were added.")
    para("Verdict. Facade is applied at the level of the managers and is the right choice for this system.", bold=True)

    H(2, "2.5  Singleton pattern evaluation")
    para("Purpose of the pattern. A Singleton guarantees that a class has exactly one instance and gives global access to it. It has three parts: a private constructor, "
         "so that no other code can call new; a static attribute that holds the single instance; and a public static getInstance() method that creates the instance on the first "
         "call and returns the same object on every later call.")
    para("Where the need appears. All reservations, rooms, guests and accounts live in one place, the DataStore. If two DataStore objects were created over the same file, "
         "each would keep its own copy of the data in memory and the later save would silently overwrite the changes of the other. The system therefore needs exactly one "
         "DataStore object for the running program.")
    para("How the design provides it. Main creates one FileDataStore, loads it, and passes that same object to every manager. All managers therefore share one set of data, "
         "and the guarantee comes from how the program is assembled, not from the class itself (Table 4).", keep=True)
    table("Singleton pattern compared with the design used", ["Singleton component", "In the classic pattern", "In this system"], [
        ["Private constructor", "Prevents any other code from creating an instance", "FileDataStore has a public constructor, so tests can create isolated stores on temporary files"],
        ["Static instance attribute", "The class holds its single instance", "Main holds the single instance in a local variable of type DataStore"],
        ["Static getInstance()", "Global access point", "None. The instance is passed to each manager through its constructor (dependency injection)"],
        ["One instance guaranteed by", "The class itself", "Main, the only place in the program code that calls new FileDataStore"]], [1.5, 2.3, 2.6], 9)
    para("Evaluation. A classic Singleton was considered and not adopted, for four reasons.", keep=True)
    bullets([("Testing. ", "PersistenceTest, RollbackTest and ManagerTest each create their own store on a temporary file. With a Singleton all tests would share one store, so a failed-save "
              "scenario in one test could leak into the next, and the rollback tests could not be isolated."),
             ("Interface-based design. ", "The managers depend on the DataStore interface. A static getInstance() on FileDataStore would tie them to the file implementation and defeat that interface."),
             ("Hidden dependencies. ", "A global access point lets any class reach the data without declaring that it needs it. Constructor injection keeps every dependency visible in the class diagram."),
             ("Limited protection. ", "A Singleton protects only within one running program. It does not stop a second copy of the program from opening the same file, which remains a documented limitation (Section 4.3).")])
    para("The cost of the chosen approach is that nothing in the language prevents a developer from calling new FileDataStore a second time. This is controlled by convention: "
         "in program code only Main does it, and the other two calls are in tests, where separate stores are wanted on purpose. Validator and IdGenerator hold no shared state, "
         "so they do not need to be Singletons either.")
    para("Verdict. The requirement behind Singleton, one shared data store, is met. The pattern itself is deliberately not used, because dependency injection meets the "
         "requirement while keeping the design testable.", bold=True)


    # ------------------------------------------------------------ 5 implementation
    section(False)
    H(1, "3  Implementation and Testing")
    H(2, "3.1  Package structure")
    table("Packages and their responsibilities", ["Package", "Classes", "Responsibility"], [
        ["hotel.model", "Person, Guest, Staff, UserAccount, Room, Reservation, Role, RoomType, RoomStatus, ReservationStatus", "Data and the rules about a single object, such as legal status changes and price calculation."],
        ["hotel.service", "AuthenticationManager, GuestManager, RoomManager, ReservationManager", "Business logic. Every operation performed on behalf of a user checks the caller's role first; internal look-ups do not."],
        ["hotel.storage", "DataStore, FileDataStore", "Saving and loading all data. A save writes a temporary file and then moves it into place."],
        ["hotel.util", "Validator, IdGenerator", "Input rules, the role check, and short readable IDs such as R-3F9A1C."],
        ["hotel.exception", "ValidationException, RoomNotAvailableException, ReservationNotFoundException", "Errors the user can understand and fix."],
        ["hotel.ui", "MenuUI", "Command-line menus. Contains no business rules."]], [1.15, 2.7, 2.55], 9.5, bold_first=True)
    H(2, "3.2  Validation and business rules")
    table("Rules enforced by the system", ["Area", "Rule"], [
        ["Dates", "Check-in is today or later. Check-out is after check-in. A stay covers the nights from check-in up to, but not including, the check-out day, so back-to-back bookings are allowed."],
        ["Availability", "No double booking. Rooms under maintenance, retired rooms, and rooms where a guest is still checked in past the planned check-out are never offered."],
        ["Accounts", "Valid email, unique email, and a password of at least 8 characters stored as a salted PBKDF2 hash. Guests cannot create staff accounts."],
        ["Guests", "Name required, valid email, phone with 7 to 15 digits, unique email."],
        ["Rooms", "Positive room number, price above zero, capacity above zero, unique number. A room with active or upcoming reservations cannot be retired or put into maintenance. Occupied is never set by hand."],
        ["Reservations", "Only a confirmed reservation can be cancelled. Check-in only on the arrival day, for a confirmed reservation and an empty room. Only a checked-in reservation can be checked out. The booked rate is fixed."],
        ["Permissions", "Checked in the managers: guests see and cancel only their own reservations, only staff check in and out, only administrators change rooms."]], [1.15, 5.25], 9.5, bold_first=True)
    H(2, "3.3  Data persistence and integrity")
    para("All data is kept in one file (data/hotel.bin) using Java serialization. Saves are atomic: the program writes a temporary file and moves it over the real file, "
         "so a crash cannot corrupt existing data. When loading, only the program's own classes are accepted. If a save fails, the change in memory is undone, so memory and file never disagree.")
    H(2, "3.4  Security")
    para("Passwords are never stored in plain text. Each password is hashed with PBKDF2 (HMAC-SHA256) and a random salt. Authorization is enforced in the service layer, "
         "not in the menus, so a role check cannot be skipped by a different user interface. The role check also requires that the account presented is the one stored by the system.")

    # ------------------------------------------------------------ 6 testing
    H(2, "3.5  Testing and verification")
    para("All tests are plain Java programs with no external framework and are run with scripts/run_tests.sh. All of them pass. In addition, a script drives the real menus "
         "end to end, and another verifies the sequence diagrams against the code (Table 7).")
    table("Test suite and results", ["Test", "What it checks", "Result"], [
        ["DomainTest", "Total price, overlap rule, status transitions, price changes do not affect an existing reservation", "passed"],
        ["ValidatorTest", "Dates, email, phone, guest and room validation", "13 checks passed"],
        ["PersistenceTest", "Save, load, references between objects after loading, corrupt file, unwritable location", "passed"],
        ["RollbackTest", "A failed save undoes the change for every operation", "12 scenarios passed"],
        ["ManagerTest", "Registration, login, permissions, booking, cancel, check-in, check-out, history, room management", "passed"],
        ["BookingRulesTest", "Active-reservation rule, overdue guests blocking a room, who may book, search filters, history filters", "23 checks passed"],
        ["IdGeneratorTest", "ID format and uniqueness", "passed"],
        ["cli_smoke_test.py", "The real menus end to end: first-run setup and room creation; guest registration and booking; check-in, billing and check-out; history and persistence after a restart", "4 scenarios passed"],
        ["check_diagram_consistency.py", "Every message in the sequence diagrams is a method of the class that receives it", "126 messages matched"]], [2.0, 3.4, 1.0], 8.5, bold_first=True)

    # ------------------------------------------------------------ 7 run
    H(2, "3.6  Building and running")
    para("A JDK 17 or newer is required, and Python 3 is needed to run the command-line smoke test in the test script. From the project folder, sh scripts/build.sh compiles the program, java -cp out hotel.Main starts it, and sh scripts/run_tests.sh runs the tests.")
    para("On the first start the program asks for an administrator account and a staff account. Guests register from the main menu. The data is stored in data/hotel.bin.")

    # ------------------------------------------------------------ 4 conclusion
    H(1, "4  Conclusion")
    H(2, "4.1  Work summary")
    para("The project delivered a complete, working hotel reservation system in Java together with its analysis and design: fourteen use cases with three actors, thirteen sequence diagrams and four class diagrams "
         "that were generated from, and checked against, the code, and an evaluation of the design against the SOLID principles and the Facade and Singleton patterns. "
         "The implementation enforces the business rules, protects passwords and data integrity, and passes its own tests and a scripted run through the real menus.")
    H(2, "4.2  Difficulties")
    bullets([("Keeping the file and the running program consistent. ", "A change is made in memory and then saved; if the save fails, the two disagree. DataStore.saveOrUndo undoes the change, and a test forces a failed save for every operation."),
             ("Overlapping stays. ", "Back-to-back bookings had to be allowed while real overlaps are refused. Treating a stay as the nights from check-in up to, but not including, check-out solved this with one comparison."),
             ("Keeping the diagrams and the code in agreement. ", "Hand-drawn diagrams drift away from the code. The class diagrams are generated from the compiled classes, and a script checks every sequence diagram message against the receiving class."),
             ("Choosing what is a use case. ", "Saving data, validating input and calculating a price are steps inside use cases, not use cases of their own. Deciding this early kept the diagram at fourteen meaningful use cases.")])
    H(2, "4.3  Recommendations and future work")
    para("The following limits are known and would be the first things to address in a later version.", keep=True)
    bullets(["Data uses Java serialization, so only files written by this program should be opened.",
             "Only one instance of the program should run at a time, because there is no file locking.",
             "No payment is processed; staff only confirm the check-out after seeing the final bill.",
                          "Staff and administrator accounts can be created only during first start-up.",
             "The Staff class is not used yet, because staff members are accounts with the STAFF role, and MenuUI builds the Guest and Room objects itself; the managers could take this over.",
             "The interface is command-line only; because the managers do not depend on it, a graphical front end or a database-backed DataStore could be added without changing the business logic."])

    # ------------------------------------------------------------ 9 contributions
    H(1, "Appendix A  Team Contributions", newpage=True)
    para("The project was completed by three team members. The distribution of work below is documented by the commit history of the project repository.", keep=True)
    p = para("Repository: ", align=WD_ALIGN_PARAGRAPH.LEFT); link(p, REPO, 11)
    H(2, "A.1  Division of work")
    table("Contribution of each team member", ["Area", "Emmanuel Agyemang", "Timilehin Awaye", "Sean Alliman"], [
        ["Analysis and design", "Use case analysis, use case descriptions, class diagrams, sequence diagrams, overall architecture", "Review of the sequence and class diagrams against the code", "Review of the project description and the use cases"],
        ["Domain model", "Person, Guest, Staff, UserAccount, Room, Reservation and the enumerations", "", ""],
        ["Business logic", "Authentication, guest, room and reservation managers; role-based authorization; booking rules", "", ""],
        ["Infrastructure", "Custom exceptions", "Validator, IdGenerator, DataStore and FileDataStore (atomic save, rollback)", ""],
        ["User interface", "", "", "MenuUI (all menus) and Main (first-run set-up)"],
        ["Testing", "DomainTest, ManagerTest, BookingRulesTest", "ValidatorTest, IdGeneratorTest, PersistenceTest, RollbackTest", "CLI smoke test"],
        ["Build and documentation", "This report, diagram and report generators", "Diagram consistency checker", "Build and test scripts, README"],
        ["Share of the project", "60%", "20%", "20%"]], [1.1, 1.95, 1.65, 1.7], 8.5, bold_first=True)
    H(2, "A.2  Summary")
    para("Emmanuel Agyemang led the analysis and the object-oriented design. He produced the use cases and all UML diagrams, implemented the domain model and the four service "
         "managers together with the role-based authorization and the booking rules, wrote the tests for those parts, and wrote this report.")
    para("Timilehin Awaye implemented the infrastructure: the input validation and identifier utilities and the file-based storage with atomic saves and rollback. "
         "She wrote the tests for those parts and the script that checks the sequence diagrams against the code, and she reviewed the sequence and class diagrams against the code.")
    para("Sean Alliman implemented the command-line menus and the program entry point, and wrote the build and test scripts, the command-line smoke test and the README. Sean also reviewed the project description and the use cases.")

    # ------------------------------------------------------------ appendix B
    H(1, "Appendix B  Repository Layout", newpage=True)
    code(["src/main/java/hotel/",
          "  Main.java      program entry point and wiring",
          "  model/         Person, Guest, Staff, UserAccount, Room, Reservation, enums",
          "  service/       AuthenticationManager, GuestManager, RoomManager,",
          "                 ReservationManager",
          "  storage/       DataStore, FileDataStore",
          "  util/          Validator, IdGenerator",
          "  exception/     ValidationException, RoomNotAvailableException,",
          "                 ReservationNotFoundException",
          "  ui/            MenuUI",
          "src/test/java/hotel/   unit and integration tests (no framework)",
          "scripts/        build, test, diagram and report generation",
          "docs/uml/       use case, class and sequence diagrams",
          "docs/           this report"])

    doc.save(OUT)
    return heads, figs, tabs

def make_pdf():
    d = tempfile.mkdtemp()
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, OUT], capture_output=True, check=True)
    return os.path.join(d, os.path.basename(OUT).replace(".docx", ".pdf"))

def find_pages(pdf, heads):
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    pages = [[re.sub(r"\s+", " ", l.strip()) for l in pg.splitlines()] for pg in txt.split("\f")]
    body = [i for i, ls in enumerate(pages) if not any("......" in l or "\u2026\u2026" in l for l in ls)]
    first = next(i for i in body if "1 System Analysis" in pages[i])
    out = {}
    for level, text in heads:
        key = re.sub(r"\s+", " ", text.strip())
        for i in body:
            if i >= first and any(l == key or l.startswith(key) for l in pages[i]):
                out[text] = i - first + 1
                break
    return out

if __name__ == "__main__":
    heads, _, _ = build({}, [])
    build({}, heads)                         # contents page present, page numbers still blank
    try:
        pages = find_pages(make_pdf(), heads)
        build(pages, heads)
        print("report written;", len(pages), "of", len(heads), "headings located")
    except Exception as e:
        print("report written without page numbers:", e)
