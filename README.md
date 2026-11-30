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

This is the group project for the course, and it focuses on the forensic analysis of Android apps that were not covered in class. Each member works with their own forensic tools on two apps, and both parts are connected by one case: a Steam account takeover. An attacker sends the victim a fake "free skins" link through Discord, the victim opens it in Firefox and types their credentials, the attacker uses them to log in to the victim's Steam account, and then evidence is deleted. We analyze the victim's phone and the attacker's phone as two forensic examiners would, and we will combine our results into one timeline in UTC.

| Member | Device in the case | Tool(s) | Apps |
|---|---|---|---|
| Daniel Anaya Murcia | Victim's phone | ALEAPP | Firefox for Android, Joplin |
| Steven Anderson | Attacker's phone | SQLite4N6, sqlite3, Diffoscope, Objection, JADX | Discord, Steam |

## Repository structure

```
F26_4440_S3_G4/
├── README.md
├── .gitignore              keeps APKs and raw extractions out of the repository
├── ReportsAndDocuments/    proposal and progress reports (PDF)
└── Misc/
    ├── Daniel/             Daniel's evidence, notes and findings
    └── Steven/             Steven's evidence, scripts and notes
```

Both of us work on the main branch, and each member only changes their own folder, so our work stays separate. The raw extractions, the full ALEAPP reports and the APKs are kept outside the repository because of their size; only the hashes, screenshots, notes and findings are uploaded.

## Reports and documents

| File | Content |
|---|---|
| F26_4440_G4_Proposal.pdf | Project proposal (Oct 25) |
| DanielM_ProgressReport.pdf | Daniel's progress report (Nov 15) |
| StevenAInitial_ProgressReport.pdf | Steven's progress report (Nov 15) |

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
