# Integration

This folder contains the integration of both parts of the project. We analysed one shared case on two phones, each with our own tools, and wrote a Python script that combines the results of both phones into one forensic report.

## The case

A Steam account takeover. Steven played the attacker on his emulator (Android 8 with Discord and Steam, Discord account xwhitepearl) and Daniel played the victim on his emulator (Android 15 with Discord, Firefox and Joplin, Discord account victim_test_mob). The attacker sent a "free Steam skins" link on Discord, the victim opened it in Firefox and typed the Steam credentials on a practice login page (the-internet.herokuapp.com/login, used as a stand-in for a phishing page), the attacker logged in to the victim's Steam account and changed the profile name, and then he deleted his Discord messages. All the accounts and credentials are test data created for the project.

## How it was done

Daniel acquired the victim's phone with adb pull (the Firefox, Joplin and Discord app folders and Android's system_ce folder) and analysed it with ALEAPP. Steven acquired the attacker's phone before and after the case with his Pull-AppData script (tar on the phone, adb pull and SHA-256 check) and analysed it with Compare-Stages, SQLite4N6, Search-RawText, sqlite3 (Discord telemetry) and steam_findings.py.

The script `g4_report.py` does not read the phones directly. It only uses the outputs of our tools: the TSV files that ALEAPP exported for the victim's phone and the CSV files that Steven's tools produced for the attacker's phone. It reads both sets of files, works out who sent each message, keeps the case window, finds the phishing link and writes one report with the Discord conversation, Firefox, Steam, Joplin, the messages deleted by the attacker and a timeline of key events of both phones. The report is saved in Word (so the examiners can write their conclusion), PDF and HTML, and the whole timeline in CSV.

To run it (Python 3.8 or newer), from the `scripts/Integration Script` folder:

    pip install fpdf2 python-docx
    python g4_report.py input output

## Main result

The same eight Discord messages were found on both phones. On the victim's phone, ALEAPP recovered the attacker's deleted messages from Discord's write-ahead log, and on the attacker's phone Search-RawText recovered them too. The phishing link was opened in Firefox 56 seconds after it was sent, and the username typed on the page (xwhitepearl) is the account stored in the attacker's Steam app. The Discord telemetry shows the four messages deleted between 02:30:26 and 02:30:42 UTC, before the new Steam login at 02:33:39 UTC and the profile name change at 02:33:44 UTC.

## Folder structure

```
Integration/
├── README.md
├── scripts/
│   ├── Integration Script/
│   │   ├── g4_report.py        the integration script
│   │   ├── input/victim/       ALEAPP TSV exports of the victim's phone
│   │   ├── input/attacker/     CSV outputs of Steven's tools for the attacker's phone
│   │   └── output/             the generated report (Word, PDF, HTML) and merged_timeline.csv
│   └── steam_findings.py       Steven's Steam parser used in the case
├── output/                     outputs of Steven's tools for the attacker's phone
└── screenshot/                 screenshots of the case, the analysis of each phone and the integration
```

## Screenshots

| File | What it shows |
|---|---|
| Victim_Discord_Chat.png | The Discord conversation with the phishing link on the victim's phone |
| Victim_Fake_Login_Page.png | The practice login page in Firefox after the credentials were sent |
| Attacker_Name_Changed1.png, Attacker_Name_Changed2.png | The victim's Steam profile renamed to "HACKED Cat 007" on the attacker's phone |
| Attacker_Deleting_Evidence.png | The conversation on the attacker's phone after he deleted his messages |
| Daniel_ADB_Pull.png | Acquisition of the victim's phone with adb pull |
| Daniel_ALEAPP_Output.png | The ALEAPP output folder, including the _TSV Exports used by the script |
| Daniel_ALEAPP_Discord_Chats.png | ALEAPP discordChats: the conversation, with the attacker's deleted messages marked as Recovered |
| Daniel_ALEAPP_Firefox_Web_Visits.png | ALEAPP Firefox Web Visits: the normal browsing and the visits to the phishing page |
| Daniel_ALEAPP_Joplin_Notes.png | ALEAPP Joplin Notes: the note with the Steam credentials |
| Steven_Pull_Tar_Script1.png, Steven_Pull_Tar_Script2.png | Acquisition of the attacker's Discord and Steam data with matching SHA-256 hashes |
| Steven_Tar_Files.png, Steven_Extracting_Tar_Command.png, Steven_Extracted_Tar.png | The acquired archives and their extraction |
| Steven_Before-After_Analyze_Script1.png, Steven_Before-After_Analyze_Script2.png | Changes between the before and after acquisitions |
| Steven_Carving_Command.png | SQLite4N6 carving of the attacker's Discord database |
| Steven_Raw_Search_Script.png | Search-RawText: the eight messages recovered on the attacker's phone |
| Steven_Steam_Finding_Script.png | steam_findings.py: Steam login session, profile name change and stored account |
| Steven_WebView_Decoder_Script.png | decode_webview_cache.py: the cached Steam profile edit page |
| Team_Input_Victim.png, Team_Input_Attacker.png | The input files of the script |
| Team_Merge_Python_Script.png | Running g4_report.py |
| Team_Merge_Output.png | The generated output files |
| Team_Full-Conversation_PDF.png | The Discord conversation in the generated report |
| Team_Timeline_PDF1.png, Team_Timeline_PDF2.png, Team_Timeline_PDF3.png | The timeline of key events in the generated report |
