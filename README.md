# F26_4440_S3_G4

## Course information

This repository belongs to Group 4 of Section 3 of CSIS 4440, Mobile Cybersecurity, at Douglas College during the Fall 2026 term.

## Team

| Name | Student ID | Email |
|---|---|---|
| Daniel Anaya Murcia | 300403740 | anayamurciad@student.douglascollege.ca |
| Steven Anderson | 300414292 | andersons23@student.douglascollege.ca |

Instructor: kandhadaip@douglascollege.ca

## About the project

This is the group project for the course, and it focuses on the forensic analysis of Android apps that were not covered in class. Each member works with their own forensic tools on two apps, and both parts are connected by one case: a Steam account takeover. An attacker sends the victim a fake "free skins" link through Discord, the victim opens it in Firefox and types their credentials, the attacker uses them to log in to the victim's Steam account, and then evidence is deleted. We analyze the victim's phone and the attacker's phone as two forensic examiners would, and we combined our results into one report and one timeline in UTC with an integration script.

| Member | Device in the case | Tool(s) | Apps |
|---|---|---|---|
| Daniel Anaya Murcia | Victim's phone | ALEAPP | Firefox for Android, Joplin |
| Steven Anderson | Attacker's phone | SQLite4N6, sqlite3, JADX, Objection, his own PowerShell and Python scripts | Discord, Steam |

## Repository structure

```
F26_4440_S3_G4/
├── README.md
├── .gitignore              keeps APKs and raw extractions out of the repository
├── ReportsAndDocuments/    proposal, progress reports and final report (PDF)
└── Misc/
    ├── Daniel/             Daniel's evidence, notes and findings
    ├── Steven/             Steven's evidence, scripts and notes
    └── Integration/        integration script, its inputs and outputs, and the case screenshots
```

Both of us work on the main branch, and each member only changes their own folder, so our work stays separate. The Integration folder is shared by both of us. The raw extractions, the full ALEAPP reports and the APKs are kept outside the repository because of their size; only the hashes, screenshots, notes and findings are uploaded.

## Reports and documents

| File | Content |
|---|---|
| F26_4440_G4_Proposal.pdf | Project proposal (Oct 25) |
| DanielM_ProgressReport.pdf | Daniel's progress report (Nov 15) |
| StevenAInitial_ProgressReport.pdf | Steven's progress report (Nov 15) |
| F26_4440_G4_FinalReport.docx.pdf | Final report of the group (Dec 4) |

The video of the case is available here: [Steam account takeover video](https://drive.google.com/file/d/1S1bdCvxjkwd8Qiqktm72cNOBFB3SR1Ha/view?usp=sharing)

## Daniel's part – ALEAPP on Firefox for Android and Joplin

I use ALEAPP (Android Logs, Events And Protobuf Parser), an open-source tool that parses the databases of Android apps and system files and builds an HTML report, to analyze Firefox for Android and Joplin. I run the activity on a dedicated rooted emulator, extract the data at each stage, verify every extraction with SHA-256, run ALEAPP on it, and then check ALEAPP's results with my own SQL queries in DB Browser for SQLite and with raw text searches, to see what the tool shows and what it misses.

### Environment

Android 15 emulator (google_apis x86_64, root with adb root, timezone UTC), Joplin 3.7.10, Firefox for Android 160.0 (official APKs, hashes recorded), ALEAPP 2026.4.5, and DB Browser for SQLite in read-only mode. All times in my files are in UTC (Vancouver is UTC-7).

### Method

At each stage I stop the apps, calculate the SHA-256 hash of the evidence on the device, copy it to my PC with adb, and calculate the hash again. If both hashes match, the copy is verified. Then I run ALEAPP on the copy (as a folder or directly on the .tar file) and check the results manually.

### Extractions

| Extraction | Date (UTC) | What happened before it | Content | Hashes |
|---|---|---|---|---|
| ext1 | Nov 14 | Browsing (Steam, Steam Community, Wikipedia) and three Joplin notes with fake credentials, one of them edited | Firefox and Joplin app folders | Match |
| ext2 | Nov 15 | A login saved in Firefox, two tabs closed, the "Discord login" note moved to the trash | Firefox and Joplin app folders | Match |
| full3 | Nov 30 | Notification history turned on, a download, a Joplin to-do with an alarm, the notes permanently deleted, the Firefox history cleared, a clean reboot | Android system folders and both app folders (.tar) | Match |
| full4 | Nov 30 | New notifications, 25 minutes of waiting without rebooting, private browsing | Notification history, usage stats and Firefox folder (.tar) | Match |

### Main findings

- **Trash vs. permanent delete in Joplin.** A note in the trash keeps its full text, including the password, and ALEAPP shows it with a "Deleted" date. After a permanent delete, ALEAPP no longer shows the note, but the deleted text is still inside joplin.sqlite.
- **Joplin's own log keeps the deletion.** Joplin's log.sqlite, which ALEAPP does not parse, recorded the title of the deleted note and the exact time it was permanently deleted.
- **Clearing the Firefox history does not remove the trace.** After deleting the whole history, the visited URL is gone from the history table, but it is still in the free space and the write-ahead log of places.sqlite, in the Firefox cache, in the cookies, the site permissions and the saved login.
- **The saved Firefox login** is stored in logins2.sqlite, a database that ALEAPP does not parse.
- **Android system artifacts survive the user's deletions.** ALEAPP's Usage Stats and Recent Activity still show when Firefox was used after its history was cleared.
- **Notification history is written late.** Android keeps it in memory and writes it to disk about every 20 minutes, so a reboot right after the events lost the first notifications. Notifications created later were recovered, including the text of a Joplin note.
- **Private browsing** left no trace of the visited pages on disk, unlike normal browsing.
- **Firefox for Android stores visit times in milliseconds**, not in microseconds like desktop Firefox, so a query written for desktop Firefox gives wrong dates (1970).

### Files in Misc/Daniel

| File or folder | What it is for |
|---|---|
| setup_notes.md | The test environment and the versions of every tool and app, so the tests can be repeated |
| installed_apps.txt | The versions of the installed apps, taken from the device |
| action_log.csv | The ground truth: every action done on the device, with its UTC time. It is used to check if the tools found each action |
| hashes/ | The SHA-256 hashes of the APKs and of every extraction, on the device and on the PC |
| findings_ext1.md | Results of the first extraction (live data, ALEAPP vs. SQL) |
| findings_ext2.md | Results after the first anti-forensic step (trash, saved login, closed tabs) |
| findings_full3_full4.md | Results of the system-level analysis, the permanent deletion, the notification delay and private browsing |
| validation_matrix.md | For each real action: whether ALEAPP showed it, whether manual analysis found it, and whether it survived the deletion. Of 18 actions, ALEAPP showed 12 directly and 2 indirectly, 3 were found only manually, and 1 left no trace |
| screenshots/ | Screenshots of the ALEAPP reports, the DB Browser queries and the command line results used as evidence |

## Steven's part – Discord and Steam

Steven analyzed Discord and Steam on two devices: a rooted Xiaomi Mi Note 2 (Android 8, rooted with Magisk) with his own accounts, and an Android 8 emulator with root through adb root. He used SQLite4N6 to carve deleted records from the SQLite databases, sqlite3 to query them, JADX for the static analysis of the Steam APK and Objection (with Frida) for the dynamic analysis on the phone. Because no single tool covered everything he needed, he also wrote his own PowerShell and Python scripts to collect, compare and decode the app data.

### Environment

Xiaomi Mi Note 2 (MIUI 11, Android 8.0, Magisk root) and an Android 8 (API 26) emulator, Discord 354.12 and Steam 3.10.14 on both devices, SQLite4N6, sqlite3, JADX 1.5.7 and Objection with Frida. The tests were done with his own accounts and a friend's account, with the owner's consent.

### Method

Steven wrote a test protocol for each app (Discord_Test_Protocol.txt and Steam_Test_Protocol.txt) with the same steps for the phone and the emulator. Every message he typed starts with a unique marker (TEST01, TEST02, STEAM01…), so it can be searched later, and every action is written down with its time in UTC. After each stage, his Pull-AppData script stops the app, packs its data folder into one tar on the device, calculates the SHA-256 hash on the device and on the PC, and writes both hashes to a collection log. Then Compare-Stages lists the files that were added, deleted or modified between two stages, and the databases are analyzed with SQLite4N6, sqlite3 and his scripts.

### Main findings

- **Deleted Discord messages can be recovered.** Discord keeps its messages in a key-value store, and after a message is deleted its text stays in the write-ahead log and in unused space. His Search-RawText script finds that text at the byte level and links each message to its channel and message ID, and SQLite4N6 carved deleted records that a normal SQL query does not show.
- **Discord's telemetry is a timeline of the user's actions.** The telemetry_ring.db database records events such as logging in, sending a message and deleting a message, with their times. Logging out wipes this log, so the data must be collected before the user logs out.
- **Steam stores its login and Steam Guard data in the app folder.** Steven recorded where the login token and the authenticator secrets are stored and how they are protected, without copying their values, and he confirmed the storage in the code with JADX.
- **Steam's web pages leave a cache.** The Steam app shows many pages in a WebView, and his decode_webview_cache.py script decodes the WebView cache to show which pages were opened, such as the profile edit page.
- **Attacker sign-ins leave traces.** Approved and denied sign-in requests from another device, profile changes and the removal of a login token can be seen when the stages before and after the event are compared.

### Files in Misc/Steven

| File or folder | What it is for |
|---|---|
| scripts/ | His collection and analysis scripts: Pull-AppData, Pull-DiscordPhone, Compare-Stages, Search-RawText, Export-DiscordTelemetry, Read-CarvedDM, Convert-CarvedJsonl, carve_sqlite.py, inspect_steam_storage.py, decode_webview_cache.py and Fix-SteamMenu |
| test protocols, crash, jadx checklist/ | The Discord and Steam test protocols, the JADX checklist for the Steam APK and the logs of the Discord crashes on the emulator |
| collection_log (phone discord).csv | The collection log of the phone: every stage with its UTC time and the SHA-256 hashes on the phone and on the PC |
| emu_discord_hashes.csv | The SHA-256 hashes of the Discord files collected from the emulator |
| test_media/ | The synthetic test images sent and received in Discord, with their hashes in the protocol |
| ss/ | Screenshots of the tests, the collection, the carving, JADX, Objection and Frida |


## Integration – the Steam account takeover case

For the integration we played the case on two emulators: Steven's phone was the attacker (Discord and Steam) and Daniel's phone was the victim (Discord, Firefox and Joplin). Each of us acquired and analysed our own phone with our own tools, and then we wrote a Python script, g4_report.py, that reads only the outputs of those tools (the ALEAPP TSV exports of the victim's phone and the CSV files of Steven's tools for the attacker's phone) and builds one forensic report with a single UTC timeline of both phones. The report is generated in Word, PDF and HTML.

The main result is that the same eight Discord messages were found on both phones, including the attacker's deleted messages, which ALEAPP recovered from Discord's write-ahead log on the victim's phone. The phishing link was opened in Firefox 56 seconds after it was sent, the username typed on the page is the Steam account stored on the attacker's phone, and the attacker deleted his four messages a few minutes before logging in to the victim's Steam account and changing its profile name.

The script, its inputs and outputs, how to run it and all the screenshots of the case are explained in more detail in [Misc/Integration/Analysis.md](Misc/Integration/Analysis.md).
