# Findings - full3 and full4 (system-level analysis and permanent deletion)

## Acquisitions and integrity
- **full3** (2026-11-30 05:38 UTC): tar of /data/system, /data/system_ce, /data/system_de and the Firefox and Joplin app folders, taken after the permanent deletion and a clean reboot. SHA-256 on the device and on the PC: `6cc40785...6d014c10` (match).
- **full4** (2026-11-30 06:24 UTC): tar of the notification history, the usage stats and the Firefox app folder, taken 25 minutes later without rebooting. SHA-256 on the device and on the PC: `f0c9ec16...a237fdc7` (match).
- ALEAPP 2026.4.5 was run directly on both .tar files (input type: tar file), with "Hash staged files" turned on.

## 1. Permanent deletion in Joplin
- In this Joplin version there was no "Empty trash" option. Each note was deleted with "Permanently delete" from the Trash at 05:33 UTC.
- In full3, ALEAPP shows 7 notes (the 5 Welcome notes, "Steam account backup" and "Shopping list"). "Discord login" and the to-do "Steam recovery codes R7K2-9XQ4" are no longer listed (screenshot full3_joplin_notes_deleted.png).
- A raw text search of the extracted files (findstr) still found the deleted password "Discord_Pass123" inside joplin.sqlite, and the deleted to-do title "R7K2-9XQ4" inside joplin.sqlite and log.sqlite. The records were removed from the tables, but the text is still in the free space of the database file (full3_raw_search.png).
- Joplin's own log database (log.sqlite, table logs), which ALEAPP does not parse, recorded the activity on the deleted note (full3_joplin_log.png):
  - 05:29:45 UTC - "Scheduling notification for note ..." (the alarm of the to-do)
  - 05:33:28 UTC - "DeleteAction: permanentlyDeleteNote ... titles: [\"Steam recovery codes R7K2-9XQ4\"]"
  - 05:33:28 UTC - a second permanentlyDeleteNote entry (the "Discord login" note)
- Even after a permanent delete, the log keeps the title of the note and the exact time it was deleted.

## 2. Clearing the Firefox history
- The history was deleted with History > Delete > Everything at about 05:35 UTC.
- A query on moz_places in full3 returned no rows for the-internet.herokuapp.com, so the URL was removed from the live history table (full3_firefox_places.png).
- The raw search still found "the-internet.herokuapp" in places.sqlite and places.sqlite-wal (free space and write-ahead log), in 18 files of the Firefox cache (cache2/entries), in cookies.sqlite, permissions.sqlite and logins2.sqlite. Clearing the history does not remove the cache, the cookies, the site permissions or the saved login.

## 3. System artifacts (what Android records by itself)
- **Usage Stats** (full3_usagestats.png): shows when Firefox was used, for example last time active 05:26:50 UTC, and 9 launches. The usage stats are kept by Android, so they still show that Firefox was used after the history was cleared. They also show Firefox activity between 03:16 and 03:32 UTC that is not part of the documented scenario.
- **Recent Activity** (full3_activity.png): the recent tasks list, with the Firefox task last moved at 05:34:13 UTC, right when the history was being cleared, plus the task snapshots.
- **Notification History - Status**: ALEAPP confirms that notification history was turned on (settings_secure.xml).

## 4. Notification history is written late
- In full3 (05:38 UTC) the folder system_ce/0/notification_history did not exist, so ALEAPP found no notifications, even though notifications had been shown at about 05:26 and 05:31 UTC.
- Android keeps the notification history in memory and writes it to disk about every 20 minutes. The reboot at 05:36 happened before that, so those first notifications were lost.
- New notifications were created at 05:47 and 05:50 UTC and the emulator was left running. In full4 the folder existed with one history file (268 bytes) named 1796018865137, which is 06:07:45 UTC.
- ALEAPP then showed both notifications (screenshot named full3_notifications_h.png, taken from the full4 report):
  - 05:47:45 UTC - Firefox - "dummy(2).pdf - Download completed"
  - 05:50:25 UTC - Joplin - "Notification test - Steam codes - Backup code: LM3P-8821"
- Lesson for acquisition: rebooting a device or extracting too soon after an event can lose evidence that Android still has only in memory. The notification text of a note is kept by the system, separately from the app.

## 5. Private browsing
- At about 06:18 UTC two sites were opened in private tabs and the tabs were closed.
- In full4, ALEAPP's Firefox Web History only shows the normal visit to dummy.pdf (05:47:42 UTC). The private sites are not listed (full4_firefox_history.png).
- The raw search found no trace of the Wikipedia page. The only match for example.org was in Firefox's startupCache/scriptCache.bin, which stores Firefox's own compiled scripts and not browsing data, so this match was considered inconclusive.
- Private browsing left no trace of the visited pages on disk, unlike normal browsing, which left 18 cache files.

## Summary of ALEAPP's limits found
1. It only shows the live rows of a database: permanently deleted notes and cleared history are not shown, even when the text is still in the file.
2. It does not parse Joplin's log.sqlite, which recorded the deletion, or Firefox's logins2.sqlite, which keeps the saved login.
3. Its system artifacts (usage stats, recent activity, notification history) give evidence that survives the user's deletions, but only if the data was already written to disk when the device was acquired.
