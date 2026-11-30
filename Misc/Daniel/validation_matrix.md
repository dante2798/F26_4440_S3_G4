# Validation matrix - what each method found

Each row is a real action from action_log.csv. "ALEAPP" means the action was visible in an ALEAPP report. "Manual" means it was found with DB Browser for SQLite or a raw text search (findstr). "After deletion" says if it could still be found after the permanent delete and the history clearing (full3/full4).

| # | Action (UTC) | ALEAPP | Manual | After deletion |
|---|---|---|---|---|
| 1 | Joplin first opened (11-13 04:23) | Yes - Welcome notes created 04:23:36 | Yes | Yes (notes still there) |
| 2 | Firefox visits to Steam, Steam Community, Wikipedia (11-13 04:37-04:38) | Yes - Web History and Web Visits (ext1) | Yes - moz_historyvisits | No in ALEAPP; text still in places.sqlite / WAL / cache (raw search for herokuapp) |
| 3 | Search "microsoft store" (11-13) | Yes - Search Terms | Yes | Not checked |
| 4 | Notebook "Gaming" created (11-13 04:40) | Yes - Notebooks | Yes | Yes |
| 5 | Note "Steam account backup" created (11-13 04:40) | Yes | Yes | Yes |
| 6 | Same note edited (11-13 04:55) | Yes - Updated 04:55:07 | Yes | Yes |
| 7 | Note "Discord login" created (11-13 04:41) | Yes | Yes | Text found in joplin.sqlite (raw) |
| 8 | Note "Shopping list" created (11-13 04:42) | Yes | Yes | Yes |
| 9 | Login saved in Firefox (11-15 07:13) | **No** - no parser for logins2.sqlite | Yes - loginsL table | Yes - logins2.sqlite |
| 10 | Two tabs closed (11-15 07:14) | Yes - Recently Closed Tabs 07:14:35 / 07:14:39 | Yes | Not checked |
| 11 | "Discord login" moved to trash (11-15 07:15) | Yes - Deleted 07:15:45, full text visible | Yes - deleted_time | - |
| 12 | Download dummy.pdf (11-30 05:26) | Indirect - Usage Stats, Firefox active 05:26:50 | - | Notification lost with the reboot |
| 13 | To-do "Steam recovery codes R7K2-9XQ4" with alarm (11-30 05:29) | **No** - deleted before the acquisition | Yes - log.sqlite 05:29:45 | Text found in joplin.sqlite and log.sqlite (raw) |
| 14 | Permanent delete of both notes (11-30 05:33) | **No** - notes simply missing | Yes - log.sqlite permanentlyDeleteNote 05:33:28 | - |
| 15 | Firefox history cleared (11-30 05:35) | Indirect - history empty, Recent Activity 05:34:13 | Yes - moz_places empty | - |
| 16 | Download dummy(2).pdf (11-30 05:47) | Yes - Notification History 05:47:45 and Web History 05:47:42 | - | - |
| 17 | To-do "Notification test - Steam codes" alarm (11-30 05:50) | Yes - Notification History 05:50:25 | - | - |
| 18 | Private browsing, 2 sites (11-30 06:18) | No | No (only an inconclusive match in scriptCache.bin) | No trace |

## Totals (18 user actions)
- **12** were shown directly by ALEAPP.
- **2** were shown only indirectly by ALEAPP's system artifacts (usage stats, recent activity).
- **3** were found only with manual analysis (the saved login, the deleted to-do and the permanent delete, through logins2.sqlite and Joplin's log.sqlite).
- **1** left no trace (private browsing), which is the expected behaviour.

ALEAPP is very good at showing what is still live in the databases and what Android records by itself, but deleted data and databases it has no parser for need manual analysis or a carving tool.
