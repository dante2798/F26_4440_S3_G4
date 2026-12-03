"""Steam evidence on the ATTACKER device for the integration scenario -> steam_findings.csv

Reads one extracted Steam stage folder (after the attacker logged in to the victim's
account) and writes rows with the columns:  time_utc,event,details,tool,source

Rows it can produce (only when the evidence exists):
  steam_auth_changed   Steam's own log (files/current.txt, previous.txt) says the login
                       state changed and login cookies were set. The log is in UTC.
  login_cookie_set     Earliest creation time of the steamLoginSecure web login cookie
                       (app_webview/.../Cookies). Close to the login time on a fresh login.
  account_in_storage   RKStorage holds a login session (AuthContext_1). With --show-account
                       the account name (username) is written; tokens are NEVER read out.
  profile_name_logged  Steam's log recorded the profile name (m_strPlayerName).
  marker_in_cache      A marker such as stolen_by_g4 was found in the decoded WebView cache
                       (needs --decoded from decode_webview_cache.py); time = cache file time.

All databases are opened as temporary copies. Token values, SteamIDs and cookie values
are never printed or written.

Usage (project folder):
  python -I integration/scripts/steam_findings.py <stage folder> --out integration/output/steam_findings.csv
         [--show-account] [--decoded <decode_webview_cache output folder> --marker stolen_by_g4]
"""
import argparse
import csv
import json
import re
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PKG = "com.valvesoftware.android.steam.community"
LOG_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\.\d+ \w: (.*)$")


def app_dir(stage: Path) -> Path:
    return stage / PKG if (stage / PKG).exists() else stage


def mtime_utc(p: Path) -> str:
    return datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def copy_db(src: Path, tmp: str) -> Path:
    for f in src.parent.glob(src.name + "*"):
        shutil.copy2(f, tmp)
    return Path(tmp) / src.name


def from_logs(app: Path):
    rows = []
    for name in ("previous.txt", "current.txt"):
        log = app / "files" / name
        if not log.exists():
            continue
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            m = LOG_LINE.match(line)
            if not m:
                continue
            t, msg = m.groups()
            src = f"{PKG}/files/{name}"
            if msg.startswith("Clearing cookies (auth changed)") or re.match(r"Set \d+ cookies across", msg):
                rows.append([t, "steam_auth_changed", msg, "log file", src])
            pm = re.search(r'"m_strPlayerName":"([^"]*)"', msg)
            if pm:
                rows.append([t, "profile_name_logged", f"profile name {pm.group(1)}", "log file", src])
    return rows


def from_cookies(app: Path):
    db = next((p for p in (app / "app_webview" / "Default" / "Cookies", app / "app_webview" / "Cookies") if p.exists()), None)
    if not db:
        return []
    with tempfile.TemporaryDirectory() as tmp:
        con = sqlite3.connect(f"file:{copy_db(db, tmp)}?mode=ro", uri=True)
        rows = con.execute("select creation_utc from cookies where name='steamLoginSecure'").fetchall()
        con.close()
    if not rows:
        return []
    first = min(r[0] for r in rows) / 1_000_000 - 11644473600  # Chromium time: microseconds since 1601
    t = datetime.fromtimestamp(first, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    rel = db.relative_to(app).as_posix()
    return [[t, "login_cookie_set", f"steamLoginSecure login cookie set for {len(rows)} Steam sites",
             "sqlite3", f"{PKG}/{rel}"]]


def from_rkstorage(app: Path, show_account: bool):
    db = app / "databases" / "RKStorage"
    if not db.exists():
        return []
    with tempfile.TemporaryDirectory() as tmp:
        con = sqlite3.connect(f"file:{copy_db(db, tmp)}?mode=ro", uri=True)
        row = con.execute("select value from catalystLocalStorage where key='AuthContext_1'").fetchone()
        con.close()
    if not row:
        return []
    names = []
    try:
        for ctx in (json.loads(row[0]).get("userContexts") or {}).values():
            if isinstance(ctx, dict) and ctx.get("accountName"):
                names.append(ctx["accountName"])
    except (ValueError, AttributeError):
        pass
    who = ", ".join(names) if (show_account and names) else f"{len(names)} account(s), name hidden"
    return [[mtime_utc(db), "account_in_storage",
             f"logged-in session stored in AuthContext_1 ({who}); refresh and access tokens present, values not read",
             "sqlite3", f"{PKG}/databases/RKStorage"]]


def from_cache(app: Path, decoded: Path, marker: str):
    rows = []
    raw_dir = next(app.glob("cache/WebView/Default/HTTP Cache/Cache_Data"), None)
    # Profile edit page opened (the save itself is a POST and is never cached).
    index = decoded / "index.csv"
    if index.exists():
        with index.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if re.search(r"steamcommunity\.com/(profiles/\d+|id/[^/]+)/edit/", r.get("url", "")):
                    raw = raw_dir / r["entry"] if raw_dir else None
                    t = mtime_utc(raw) if raw and raw.exists() else ""
                    rows.append([t, "profile_edit_page_opened", "Steam profile edit page was loaded (cached)",
                                 "decode_webview_cache.py", f"{PKG}/cache/WebView/Default/HTTP Cache/Cache_Data/{r['entry']}"])
    for body in sorted(decoded.glob("*.body")):
        if marker.encode() not in body.read_bytes():
            continue
        entry = body.name[: -len(".body")]
        raw = raw_dir / entry if raw_dir else None
        t = mtime_utc(raw) if raw and raw.exists() else ""
        rows.append([t, "marker_in_cache", f"'{marker}' found in WebView cache entry {entry}",
                     "decode_webview_cache.py", f"{PKG}/cache/WebView/Default/HTTP Cache/Cache_Data/{entry}"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--show-account", action="store_true", help="write the account name (username), never tokens")
    ap.add_argument("--decoded", type=Path, help="output folder of decode_webview_cache.py")
    ap.add_argument("--marker", default="stolen_by_g4")
    a = ap.parse_args()
    app = app_dir(a.stage)
    if not (app / "databases").exists() and not (app / "files").exists():
        raise SystemExit(f"No extracted Steam data in {a.stage} - extract the tar first "
                         f"(tar -xf collected\\<name>.tar -C {a.stage}).")
    if a.decoded and not any(a.decoded.glob("*.body")):
        print(f"Warning: no decoded cache entries in {a.decoded} - run decode_webview_cache.py on the extracted Cache_Data first.")
    rows =from_logs(app) + from_cookies(app) + from_rkstorage(app, a.show_account)
    if a.decoded:
        rows += from_cache(app, a.decoded, a.marker)
    rows = [list(r) for r in dict.fromkeys(tuple(r) for r in rows)]  # drop exact duplicates
    rows.sort(key=lambda r: r[0])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["time_utc", "event", "details", "tool", "source"])
        w.writerows(rows)
    for r in rows:
        print(" | ".join(r[:3]))
    print(f"{len(rows)} row(s) -> {a.out}")


if __name__ == "__main__":
    main()
