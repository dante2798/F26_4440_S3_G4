"""
g4_report.py - CSIS 4440 Group 4 - integration script

Reads the results of our tools from two phones and writes one forensic report:
  - victim's phone   (Daniel): the "_TSV Exports" folder of the ALEAPP report
  - attacker's phone (Steven): CSV files from SQLite4N6, Search-RawText,
                               the sqlite3 telemetry export and steam_findings.py

Usage:   python g4_report.py <input_folder> <output_folder>
         input_folder/victim/    ALEAPP .tsv files (subfolders are fine)
         input_folder/attacker/  Steven's .csv files
Output:  G4_Forensic_Report.docx  editable report, the examiners write their conclusion at the end
         G4_Forensic_Report.pdf   the same report as a fixed PDF
         timeline.html, merged_timeline.csv
Needs:   Python 3.8+, fpdf2 and python-docx (pip install fpdf2 python-docx)

The script has 4 parts:
  1. READ     one reader for the victim's ALEAPP tables, one for the attacker's CSV files.
              Every row becomes an "event" (a dictionary with time, phone, app, text...).
  2. ANALYSE  who sent each message, the case window, the phishing link, the key events.
  3. REPORT   the report is built as a list of blocks (titles, paragraphs, tables).
  4. WRITE    the same blocks are written to a Word file (python-docx), a PDF (fpdf2) and an HTML page.
"""

import csv
import html
import os
import re
import sys
from datetime import datetime, timedelta, timezone

VERSION = "v9 (2026-12-01 10:20)"
URL_RE = re.compile(r"https?://[^\s\"'<>;,)|]+")
RED_ROW = (253, 236, 234)      # attacker
GREEN_ROW = (232, 245, 236)    # victim


# =========================================================== small helpers

def parse_time(text):
    """'2026-12-01 04:49:08.710000+00:00' or '2026-12-01T04:49:08' -> datetime (UTC)."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})", str(text or ""))
    if m is None:
        return None
    return datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M:%S")


def fmt(t):
    return t.strftime("%Y-%m-%d %H:%M:%S")


def join_text(parts, sep):
    out = ""
    for p in parts:
        p = str(p).strip()
        if p != "":
            if out != "":
                out = out + sep
            out = out + p
    return out


def norm(text):
    """Text used to compare two messages: lower case, single spaces."""
    return re.sub(r"\s+", " ", str(text).strip().lower())


def read_table(path):
    """Read a .tsv or .csv file -> (list of column names, list of rows as dictionaries)."""
    sep = "\t" if path.lower().endswith(".tsv") else ","
    f = open(path, "r", encoding="utf-8-sig", errors="replace", newline="")
    reader = csv.DictReader(f, delimiter=sep)
    rows = []
    for row in reader:
        rows.append(row)
    f.close()
    cols = []
    for c in reader.fieldnames or []:
        cols.append(c.strip().lower())
    return cols, rows


def get(row, name):
    """Value of a column, without caring about upper / lower case."""
    for k in row:
        if k is not None and k.strip().lower() == name.lower():
            return (row[k] or "").strip()
    return ""


def new_event(time, phone, app, event, text, tool):
    return {"time": time, "phone": phone, "app": app, "event": event, "text": text, "tool": tool,
            "who": phone, "author": "", "deleted": False, "key": False}


# =========================================================== 1. READ

def read_victim_table(path, events):
    """One ALEAPP table of the victim's phone. Only the tables used in the report are read."""
    name = os.path.splitext(os.path.basename(path))[0].lower()
    cols, rows = read_table(path)
    found = 0
    for row in rows:
        e = None
        if "discord" in name and "content" in cols and "direction" in cols:
            # discordChats / Discord - Cached Messages: the direction comes from Discord's sender ID
            e = new_event(parse_time(get(row, "Timestamp")), "victim", "Discord", "message",
                          get(row, "Content"), "ALEAPP")
            e["author"] = get(row, "Username")
            if get(row, "Direction").lower().startswith("in"):
                e["who"] = "attacker"
        elif name.startswith("android notification history") and "discord" in get(row, "Package Name"):
            e = new_event(parse_time(get(row, "Posted Time")), "victim", "Discord", "notification",
                          get(row, "Title") + " | " + get(row, "Text"), "ALEAPP")
        elif name == "firefox - web visits":
            e = new_event(parse_time(get(row, "Visit Date")), "victim", "Firefox", "url_visited",
                          get(row, "URL") + " | " + get(row, "Visit Type"), "ALEAPP")
            e["visit_type"] = get(row, "Visit Type")
        elif name == "firefox - form history":
            e = new_event(parse_time(get(row, "First Used Timestamp")), "victim", "Firefox", "form_typed",
                          get(row, "Field Name") + " | " + get(row, "Value"), "ALEAPP")
        elif name == "firefox - permissions":
            e = new_event(parse_time(get(row, "Modification Timestamp")), "victim", "Firefox", "site_permission",
                          get(row, "Origin Site") + " | " + get(row, "Permission Type"), "ALEAPP")
        elif name == "firefox - cookies":
            e = new_event(parse_time(get(row, "Created Timestamp")), "victim", "Firefox", "cookie_created",
                          get(row, "Host") + " " + get(row, "Name"), "ALEAPP")
        elif name == "firefox browser cache":
            e = new_event(parse_time(get(row, "Timestamp Modified")), "victim", "Firefox", "page_cached",
                          get(row, "Source URL").split(",:")[-1] + " | " + get(row, "Mime Type"), "ALEAPP")
        elif name == "joplin - notes":
            for col, ev in (("Created", "note_created"), ("Updated", "note_updated"), ("Deleted", "note_trashed")):
                t = parse_time(get(row, col))
                if t is not None and not (col == "Updated" and get(row, "Updated") == get(row, "Created")):
                    events.append(new_event(t, "victim", "Joplin", ev,
                                            get(row, "Title") + " | " + get(row, "Body")[:150], "ALEAPP"))
                    found = found + 1
        elif name == "joplin - notebooks":
            e = new_event(parse_time(get(row, "Created")), "victim", "Joplin", "notebook_created",
                          get(row, "Notebook"), "ALEAPP")
        if e is not None and e["time"] is not None:
            events.append(e)
            found = found + 1
    return found


def read_attacker_file(path, events):
    """One CSV file of the attacker's phone, recognised by its columns."""
    base = os.path.basename(path).lower()
    cols, rows = read_table(path)
    found = 0
    for row in rows:
        e = None
        if "sent_utc" in cols and "content" in cols:
            # messages recovered by SQLite4N6 (carving) or Search-RawText (raw search)
            tool = "SQLite4N6"
            if "raw" in get(row, "recovery_source").lower() or "rawsearch" in base:
                tool = "Search-RawText"
            e = new_event(parse_time(get(row, "sent_utc")), "attacker", "Discord", "message",
                          get(row, "content"), tool)
            e["author"] = get(row, "author")
            e["deleted"] = get(row, "recovery_source") != ""
            if e["text"] == "":
                e = None
        elif "utc" in cols and "action" in cols:
            # Discord telemetry exported with sqlite3
            e = new_event(parse_time(get(row, "utc")), "attacker", "Discord", get(row, "action"),
                          get(row, "detail"), "sqlite3")
        elif "time_utc" in cols and "event" in cols:
            # steam_findings.py
            e = new_event(parse_time(get(row, "time_utc")), "attacker", "Steam", get(row, "event"),
                          get(row, "details"), get(row, "tool") or "steam_findings.py")
        if e is not None and e["time"] is not None:
            events.append(e)
            found = found + 1
    return found


def read_folder(folder, phone, events, notes):
    for root, dirs, files in os.walk(folder):
        for f in sorted(files):
            path = os.path.join(root, f)
            if phone == "victim" and f.lower().endswith(".tsv"):
                n = read_victim_table(path, events)
            elif phone == "attacker" and f.lower().endswith(".csv"):
                n = read_attacker_file(path, events)
            else:
                continue
            if n > 0:
                notes.append(phone + ": " + f + " -> " + str(n) + " events")


# =========================================================== 2. ANALYSE

def remove_duplicates(events):
    """The same message found twice on the same phone (two ALEAPP tables, or SQLite4N6 and
    Search-RawText) becomes one event that lists both tools."""
    out = []
    for e in events:
        same = None
        if e["event"] == "message":
            for k in out:
                if k["event"] == "message" and k["phone"] == e["phone"] and norm(k["text"]) == norm(e["text"]) \
                        and abs((k["time"] - e["time"]).total_seconds()) <= 2:
                    same = k
                    break
        if same is None:
            out.append(e)
            continue
        if e["tool"] not in same["tool"]:
            same["tool"] = same["tool"] + " + " + e["tool"]
        if same["author"] == "":
            same["author"] = e["author"]
        if e["deleted"]:
            same["deleted"] = True
    return out


def who_sent(events):
    """Decide who sent each message recovered on the attacker's phone.
    1) the same message (same text, max 5 s apart) is on the victim's phone -> use ALEAPP's direction
    2) otherwise the closest telemetry event (max 3 s): 'Sent a message' = attacker, 'new message' = victim
    3) an account name always belongs to the same person: the majority of its messages decides
    Returns the account names found, e.g. {"xwhitepearl": "attacker", "victim_test_mob": "victim"}."""
    for m in events:
        if m["phone"] != "attacker" or m["event"] != "message":
            continue
        m["who"] = "unknown"
        for e in events:
            if e["phone"] == "victim" and e["event"] == "message" and norm(e["text"]) == norm(m["text"]) \
                    and abs((e["time"] - m["time"]).total_seconds()) <= 5:
                m["who"] = e["who"]
                m["author"] = m["author"] or e["author"]
                m["also_on_victim"] = True
                e["also_on_attacker"] = True
                break
        if m["who"] != "unknown":
            continue
        best = 4
        for e in events:
            diff = abs((e["time"] - m["time"]).total_seconds())
            if e["phone"] == "attacker" and e["tool"] == "sqlite3" and diff < best:
                if "sent a message" in e["event"].lower():
                    m["who"] = "attacker"
                    best = diff
                elif "new message" in e["event"].lower():
                    m["who"] = "victim"
                    best = diff
    votes = {}
    for m in events:
        if m["event"] == "message" and m["author"] != "" and m["who"] in ("attacker", "victim"):
            a = m["author"].lower()
            if a not in votes:
                votes[a] = {"attacker": 0, "victim": 0}
            votes[a][m["who"]] = votes[a][m["who"]] + 1
    names = {}
    for a in votes:
        names[a] = "attacker" if votes[a]["attacker"] > votes[a]["victim"] else "victim"
    for m in events:
        if m["event"] == "message" and m["author"].lower() in names:
            m["who"] = names[m["author"].lower()]
    return names


def case_window(events):
    """Keep 30 minutes before the first and after the last event of the attacker's phone.
    Older records on the phones (earlier tests, setup) stay only in merged_timeline.csv."""
    times = []
    for e in events:
        if e["phone"] == "attacker":
            times.append(e["time"])
    if not times:
        return events
    start = min(times) - timedelta(minutes=30)
    end = max(times) + timedelta(minutes=30)
    out = []
    for e in events:
        if start <= e["time"] <= end:
            out.append(e)
    return out


def phishing_url(events):
    for e in events:
        if e["event"] == "message" and e["who"] == "attacker" and URL_RE.search(e["text"]):
            return URL_RE.search(e["text"]).group(0)
    return ""


def profile_name(e):
    if e["app"] == "Steam" and "profile_name" in e["event"]:
        return e["text"].replace("profile name", "").strip()
    return ""


def mark_key_events(events, domain):
    """Key events are the ones that go to the timeline of the report."""
    last_name = ""
    for e in events:
        ev = e["event"].lower()
        text = e["text"].lower()
        if e["event"] in ("message", "notification", "note_created", "note_updated", "note_trashed",
                          "notebook_created", "url_visited", "form_typed"):
            e["key"] = True
        elif e["app"] == "Discord" and ("logged in" in ev or "deleted" in ev):
            e["key"] = True
        elif e["app"] == "Firefox" and e["event"] in ("site_permission", "page_cached") and domain in text:
            e["key"] = True
        elif e["app"] == "Steam":
            name = profile_name(e)
            if name != "":
                e["key"] = name != last_name
                last_name = name
            elif "clearing" in text or "login_cookie" in ev or "account" in ev or "profile_edit" in ev:
                e["key"] = True
        # a message on the victim's phone that is also on the attacker's phone is shown only once
        if e.get("also_on_attacker"):
            e["key"] = False


# =========================================================== 3. REPORT (list of blocks)

def message_rows(messages, with_from):
    rows = []
    colors = []
    for m in messages:
        row = [m["time"].strftime("%Y-%m-%d"), m["time"].strftime("%H:%M:%S")]
        if with_from:
            row.append(m["who"])
        row = row + [m["author"] or "-", m["text"]]
        rows.append(row)
        colors.append(RED_ROW if m["who"] == "attacker" else GREEN_ROW)
    return rows, colors


def build_report(events, names, domain, url):
    B = []

    def title(t):
        B.append(("title", t))

    def sub(t):
        B.append(("sub", t))

    def text(t):
        B.append(("text", t))

    def table(headers, widths, rows, colors=None):
        B.append(("table", headers, widths, rows, colors))

    def pick(phone, app, event=None):
        out = []
        for e in events:
            if e["phone"] == phone and e["app"] == app and (event is None or e["event"] == event):
                out.append(e)
        return out

    attacker_names = []
    victim_names = []
    for n in names:
        if names[n] == "attacker":
            attacker_names.append(n)
        else:
            victim_names.append(n)

    # 1. case summary
    title("Case summary")
    text("The victim reported that their Steam account was taken over after receiving a 'free skins' link on "
         "Discord. The victim's phone and the attacker's phone were acquired with verified SHA-256 hashes and "
         "analysed with different tools. All accounts and credentials are test data created for this project, "
         "and the phishing page is a public practice login page used as a stand-in.")
    if events:
        text("Events in the case: " + str(len(events)) + ", from " + fmt(events[0]["time"]) + " to " +
             fmt(events[-1]["time"]) + " UTC (30 minutes before the first and after the last action on the "
             "attacker's phone).")
    table(["Item", "Value"], [60, 150],
          [["Attacker's Discord account", join_text(attacker_names, ", ") or "not found"],
           ["Victim's Discord account", join_text(victim_names, ", ") or "not found"],
           ["Phishing link", url or "not found"]])

    # 2. tools used
    title("Tools used")
    text("Victim's phone (Daniel): ALEAPP, run on the full verified extraction of the phone. It was used for "
         "Discord, Firefox and Joplin.")
    text("Attacker's phone (Steven): SQLite4N6 and Search-RawText to recover deleted Discord messages, sqlite3 "
         "for the Discord telemetry (logins, sent and deleted messages) and steam_findings.py for the Steam app.")
    counts = {}
    for e in events:
        for tool in e["tool"].split(" + "):
            k = (e["phone"] + "'s phone", e["app"], tool)
            counts[k] = counts.get(k, 0) + 1
    rows = []
    for k in sorted(counts):
        rows.append([k[0], k[1], k[2], str(counts[k])])
    table(["Phone", "App", "Tool", "Records in the case"], [45, 40, 60, 35], rows)

    # 3. Discord conversation from ALEAPP (victim's phone)
    title("Discord conversation (victim's phone, ALEAPP)")
    text("This reconstruction of the Discord conversation is taken from the ALEAPP results of the victim's phone, "
         "because in our tests ALEAPP showed the conversation most completely and correctly: the sender of each "
         "message and its direction (incoming or outgoing) come from Discord's own data.")
    conv = pick("victim", "Discord", "message")
    from_attacker = []
    from_victim = []
    for m in conv:
        if m["who"] == "attacker":
            from_attacker.append(m)
        else:
            from_victim.append(m)
    text(str(len(conv)) + " messages: " + str(len(from_attacker)) + " from the attacker and " +
         str(len(from_victim)) + " from the victim.")
    for n in pick("victim", "Discord", "notification"):
        text("Notification history: at " + fmt(n["time"]) + " UTC the victim's phone showed the Discord "
             "notification '" + n["text"] + "'.")
    sub("Full conversation")
    rows, colors = message_rows(conv, True)
    table(["Date", "Time (UTC)", "From", "Account", "Message"], [24, 20, 20, 32, 158], rows, colors)
    sub("Messages sent by the attacker")
    if from_attacker:
        rows, colors = message_rows(from_attacker, False)
        table(["Date", "Time (UTC)", "Account", "Message"], [24, 20, 32, 178], rows)
    else:
        text("None of the attacker's messages is left on the victim's phone.")
    sub("Messages sent by the victim")
    rows, colors = message_rows(from_victim, False)
    table(["Date", "Time (UTC)", "Account", "Message"], [24, 20, 32, 178], rows)
    sub("Messages recovered only on the attacker's phone")
    only = []
    for m in pick("attacker", "Discord", "message"):
        if not m.get("also_on_victim"):
            only.append(m)
    if only:
        text("These messages are not on the victim's phone (for example because the attacker deleted them before "
             "the victim's phone was acquired). They were recovered on the attacker's phone.")
        rows = []
        for m in only:
            rows.append([m["time"].strftime("%Y-%m-%d"), m["time"].strftime("%H:%M:%S"), m["author"] or "-",
                         m["text"], m["tool"]])
        table(["Date", "Time (UTC)", "Account", "Message", "Recovered by"], [24, 20, 32, 130, 48], rows)
    else:
        text("None: every message recovered on the attacker's phone is also in the conversation above.")

    # 4. Firefox
    title("Firefox - victim's phone (ALEAPP)")
    firefox = pick("victim", "Firefox")
    visits = []
    for e in firefox:
        if e["event"] == "url_visited" and domain != "" and domain in e["text"]:
            visits.append(e)
    if visits:
        text(str(len(visits)) + " visits to the phishing domain " + domain + ", the first at " +
             fmt(visits[0]["time"]) + " UTC. It is not a Steam domain, which is how a phishing page looks in the "
             "browser history.")
        if "LINK" in visits[0].get("visit_type", ""):
            text("The first visit has the type " + visits[0]["visit_type"] + ": the page was opened from a link "
                 "(the Discord message), not typed by the victim.")
    else:
        text("No visit to the phishing domain was found in Firefox.")
    for e in firefox:
        if e["event"] == "form_typed":
            parts = e["text"].split(" | ")
            text("Form history: at " + fmt(e["time"]) + " UTC the victim typed '" + parts[-1] + "' in a form field "
                 "named '" + parts[0] + "'.")
        if e["event"] == "site_permission" and domain in e["text"] and "highValueIsLoggedIn" in e["text"]:
            text("At " + fmt(e["time"]) + " UTC Firefox gave " + domain + " the permission 'highValueIsLoggedIn'. "
                 "Firefox adds it when a password is submitted in a login form, so the victim sent credentials "
                 "on the phishing page.")
    text("The password itself is not in these results: Firefox keeps saved logins in logins2.sqlite, which ALEAPP "
         "does not parse.")
    rows = []
    for e in firefox:
        if domain != "" and domain in e["text"] or e["event"] == "form_typed":
            rows.append([fmt(e["time"]), e["event"], e["text"]])
    if rows:
        table(["Time (UTC)", "Event", "Details"], [34, 36, 184], rows)

    # 5. Steam
    title("Steam - attacker's phone (Steven's tools)")
    steam = pick("attacker", "Steam")
    if not steam:
        text("No Steam results were found.")
    for e in steam:
        if "clearing" in e["text"].lower():
            text("Logged in: at " + fmt(e["time"]) + " UTC the Steam app started a new login session (it cleared "
                 "the old cookies because the account changed).")
        elif "account" in e["event"]:
            text("Account used: " + e["text"] + ".")
    names_seen = []
    for e in steam:
        n = profile_name(e)
        if n != "" and (not names_seen or names_seen[-1] != n):
            names_seen.append(n)
    if len(names_seen) >= 2:
        text("Profile name changed from '" + names_seen[0] + "' to '" + names_seen[-1] + "'.")
    rows = []
    for e in steam:
        if e["key"]:
            rows.append([fmt(e["time"]), e["event"], e["text"], e["tool"]])
    if rows:
        table(["Time (UTC)", "Event", "Details", "Tool"], [34, 40, 150, 30], rows)

    # 6. Joplin
    title("Joplin - victim's phone (ALEAPP)")
    text("Joplin was analysed because the victim kept credentials in it.")
    rows = []
    for e in pick("victim", "Joplin"):
        rows.append([fmt(e["time"]), e["event"], e["text"]])
        low = e["text"].lower()
        if e["event"] == "note_created" and ("pass" in low or "login" in low or "credential" in low):
            text("The note '" + e["text"].split(" | ")[0] + "' (created " + fmt(e["time"]) + " UTC) contains "
                 "credentials.")
    if rows:
        table(["Time (UTC)", "Event", "Details"], [34, 36, 184], rows)
    else:
        text("No Joplin results were found.")

    # 7. deleted messages
    title("Messages deleted by the attacker")
    deletes = []
    for e in pick("attacker", "Discord"):
        if "deleted" in e["event"].lower():
            deletes.append(e)
    if deletes:
        text("The Discord telemetry on the attacker's phone (sqlite3) records " + str(len(deletes)) + " message "
             "deletions, between " + fmt(deletes[0]["time"]) + " and " + fmt(deletes[-1]["time"]) + " UTC.")
        rows = []
        for e in deletes:
            rows.append([fmt(e["time"]), e["event"], e["text"]])
        table(["Time (UTC)", "Action", "Request"], [34, 40, 180], rows)
    else:
        text("No message deletion was found in the attacker's telemetry.")

    # 8. timeline
    title("Timeline of key events (both phones)")
    rows = []
    colors = []
    for e in events:
        if e["key"]:
            detail = e["text"]
            if e["event"] == "message":
                detail = (e["author"] + ": " if e["author"] else "") + e["text"]
            rows.append([fmt(e["time"]), e["phone"], e["who"], e["app"], e["event"], detail, e["tool"]])
            colors.append(RED_ROW if e["who"] == "attacker" else GREEN_ROW)
    table(["Time (UTC)", "Phone", "Done by", "App", "Event", "Details", "Tool"], [32, 18, 18, 18, 40, 104, 28],
          rows, colors)
    return B


# =========================================================== 4. WRITE

def pdf_text(value, width=None):
    """Text the PDF font can print (latin-1), on one line, cut so a table row is never taller than a page."""
    s = re.sub(r"\s+", " ", str(value)).strip()
    s = s.replace("’", "'").replace("–", "-").replace("\U0001F44D", "(thumbs up)")
    if width is not None and len(s) > int(width * 4):
        s = s[:int(width * 4) - 3] + "..."
    return s.encode("latin-1", "replace").decode("latin-1")


def write_pdf(path, blocks):
    from fpdf import FPDF
    from fpdf.fonts import FontFace
    pdf = FPDF(orientation="L", format="Letter")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(31, 78, 121)
    pdf.cell(0, 10, "G4 Case 001 - Steam account takeover", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(90, 90, 90)
    pdf.multi_cell(0, 5, pdf_text("Daniel Anaya Murcia (victim's phone: ALEAPP) - Steven Anderson (attacker's "
                                  "phone: SQLite4N6, Search-RawText, sqlite3, steam_findings.py). Generated " +
                                  fmt(datetime.now(timezone.utc)) + " UTC by g4_report.py. All times are UTC. "
                                  "Red rows: attacker. Green rows: victim."), new_x="LMARGIN", new_y="NEXT")
    header = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(47, 84, 150))
    number = 0
    for b in blocks:
        pdf.set_text_color(0, 0, 0)
        if b[0] == "title":
            number = number + 1
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 14)
            pdf.set_text_color(31, 78, 121)
            pdf.cell(0, 8, pdf_text(str(number) + ". " + b[1]), new_x="LMARGIN", new_y="NEXT")
        elif b[0] == "sub":
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(47, 84, 150)
            pdf.cell(0, 6, pdf_text(b[1]), new_x="LMARGIN", new_y="NEXT")
        elif b[0] == "text":
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 5, pdf_text(b[1]), new_x="LMARGIN", new_y="NEXT")
        elif b[0] == "table":
            headers, widths, rows, colors = b[1], b[2], b[3], b[4]
            pdf.set_font("Helvetica", "", 8)
            with pdf.table(col_widths=widths, width=min(sum(widths), pdf.epw), align="LEFT",
                           headings_style=header, line_height=4) as t:
                r = t.row()
                for h in headers:
                    r.cell(h)
                for i in range(len(rows)):
                    style = None
                    if colors is not None:
                        style = FontFace(fill_color=colors[i])
                    r = t.row()
                    for j in range(len(rows[i])):
                        r.cell(pdf_text(rows[i][j], widths[j]), style=style)
            pdf.ln(2)
    pdf.output(path)


def write_docx(path, blocks):
    """Editable Word report. The conclusion is not written by the script: it depends on each case,
    so the examiners write it in the last section after reading the results."""
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt

    def shade(cell, rgb):
        fill = OxmlElement("w:shd")
        fill.set(qn("w:val"), "clear")
        fill.set(qn("w:fill"), "%02X%02X%02X" % rgb)
        cell._tc.get_or_add_tcPr().append(fill)

    doc = Document()
    page = doc.sections[0]
    page.orientation = WD_ORIENT.LANDSCAPE
    page.page_width = Mm(279.4)
    page.page_height = Mm(215.9)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(page, side, Mm(12))
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10)

    doc.add_heading("G4 Case 001 - Steam account takeover", 0)
    doc.add_paragraph("Daniel Anaya Murcia (victim's phone: ALEAPP) - Steven Anderson (attacker's phone: SQLite4N6, "
                      "Search-RawText, sqlite3, steam_findings.py). Generated " + fmt(datetime.now(timezone.utc)) +
                      " UTC by g4_report.py. All times are UTC. Red rows: attacker. Green rows: victim.")
    number = 0
    for b in blocks:
        if b[0] == "title":
            number = number + 1
            doc.add_heading(str(number) + ". " + b[1], 1)
        elif b[0] == "sub":
            doc.add_heading(b[1], 2)
        elif b[0] == "text":
            doc.add_paragraph(b[1])
        elif b[0] == "table":
            headers, widths, rows, colors = b[1], b[2], b[3], b[4]
            t = doc.add_table(rows=1, cols=len(headers))
            t.style = "Table Grid"
            for j in range(len(headers)):
                cell = t.rows[0].cells[j]
                cell.text = headers[j]
                cell.paragraphs[0].runs[0].bold = True
                shade(cell, (189, 215, 238))
            for i in range(len(rows)):
                cells = t.add_row().cells
                for j in range(len(rows[i])):
                    cells[j].text = str(rows[i][j])
                    if colors is not None:
                        shade(cells[j], colors[i])
            t.autofit = False
            for j in range(len(widths)):
                t.columns[j].width = Mm(widths[j])
            for row in t.rows:
                for j in range(len(widths)):
                    row.cells[j].width = Mm(widths[j])
                    for p in row.cells[j].paragraphs:
                        for run in p.runs:
                            run.font.size = Pt(8)
            doc.add_paragraph("")
    number = number + 1
    doc.add_heading(str(number) + ". Examiners' conclusion", 1)
    doc.add_paragraph("(To be written by the examiners after reviewing the results above.)")
    doc.save(path)


def write_html(path, blocks):
    out = "<h1>G4 Case 001 - Steam account takeover</h1><p class='small'>All times are UTC. " \
          "Red rows: attacker. Green rows: victim.</p>\n"
    number = 0
    for b in blocks:
        if b[0] == "title":
            number = number + 1
            out = out + "<h2>" + str(number) + ". " + html.escape(b[1]) + "</h2>\n"
        elif b[0] == "sub":
            out = out + "<h3>" + html.escape(b[1]) + "</h3>\n"
        elif b[0] == "text":
            out = out + "<p>" + html.escape(b[1]) + "</p>\n"
        elif b[0] == "table":
            headers, rows, colors = b[1], b[3], b[4]
            out = out + "<table><tr>"
            for h in headers:
                out = out + "<th>" + html.escape(h) + "</th>"
            out = out + "</tr>\n"
            for i in range(len(rows)):
                color = ""
                if colors is not None:
                    color = " style='background:rgb" + str(colors[i]) + "'"
                out = out + "<tr" + color + ">"
                for v in rows[i]:
                    out = out + "<td>" + html.escape(str(v)) + "</td>"
                out = out + "</tr>\n"
            out = out + "</table>\n"
    f = open(path, "w", encoding="utf-8")
    f.write("<!doctype html><html><head><meta charset='utf-8'><title>G4 Forensic Report</title><style>"
            "body{font-family:Arial,sans-serif;margin:24px;max-width:1300px} h1,h2{color:#1F4E79} h3{color:#2F5496}"
            "table{border-collapse:collapse;width:100%;font-size:13px;margin-bottom:12px}"
            "th{background:#2F5496;color:#fff;text-align:left;padding:5px} td{padding:4px;border-bottom:1px solid #ddd}"
            ".small{color:#666}</style></head><body>\n" + out + "</body></html>")
    f.close()


def write_csv(path, events):
    f = open(path, "w", encoding="utf-8", newline="")
    w = csv.writer(f)
    w.writerow(["time_utc", "phone", "done_by", "app", "event", "details", "author", "tool", "key_event"])
    for e in events:
        w.writerow([fmt(e["time"]), e["phone"], e["who"], e["app"], e["event"], e["text"], e["author"],
                    e["tool"], "yes" if e["key"] else ""])
    f.close()


# =========================================================== main

def main():
    print("g4_report.py " + VERSION)
    if len(sys.argv) < 3:
        print("Usage: python g4_report.py <input_folder> <output_folder>")
        sys.exit(1)
    folder_in = sys.argv[1]
    folder_out = sys.argv[2]
    os.makedirs(folder_out, exist_ok=True)

    # 1. read
    events = []
    notes = []
    read_folder(os.path.join(folder_in, "victim"), "victim", events, notes)
    read_folder(os.path.join(folder_in, "attacker"), "attacker", events, notes)
    for n in notes:
        print("  " + n)
    for phone in ("victim", "attacker"):
        count = 0
        for e in events:
            if e["phone"] == phone:
                count = count + 1
        if count == 0:
            print("WARNING: no results from the " + phone + "'s phone in " + os.path.join(folder_in, phone))

    # 2. analyse
    events.sort(key=lambda e: e["time"])
    events = remove_duplicates(events)
    names = who_sent(events)
    all_events = events
    events = case_window(events)
    url = phishing_url(events)
    domain = ""
    if url != "":
        domain = url.split("/")[2]
    mark_key_events(events, domain)

    # 3. report and 4. write
    blocks = build_report(events, names, domain, url)
    write_docx(os.path.join(folder_out, "G4_Forensic_Report.docx"), blocks)
    write_pdf(os.path.join(folder_out, "G4_Forensic_Report.pdf"), blocks)
    write_html(os.path.join(folder_out, "timeline.html"), blocks)
    write_csv(os.path.join(folder_out, "merged_timeline.csv"), all_events)
    print("Events in the case: " + str(len(events)) + " | phishing link: " + (url or "not found"))
    print("Report written to " + folder_out)


if __name__ == "__main__":
    main()
