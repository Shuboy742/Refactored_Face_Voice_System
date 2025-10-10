from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, Dict, List
from datetime import date
import json

DB_PATH = Path("/home/stark/Desktop/Lost---Found-2.0/facial_recognition.db")
EVENTS_JSON_PATH = Path("/home/stark/Desktop/Lost---Found-2.0/data/user_events.json")


def _connect_readonly(db_path: Path) -> sqlite3.Connection:
    # Use read-only mode when possible
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, detect_types=sqlite3.PARSE_DECLTYPES)


def get_user_by_id(user_id: int | str) -> Optional[Dict]:
    """
    Attempt to fetch user by id. Adjust table/columns to schema if different.
    Expected columns: id INTEGER/TEXT, name TEXT, dob TEXT (YYYY-MM-DD), doj TEXT (YYYY-MM-DD)
    Fallback to enrolled_faces/metadata.json if SQLite not available.
    """
    if DB_PATH.exists():
        try:
            con = _connect_readonly(DB_PATH)
            cur = con.cursor()
            # Try the actual employees table with correct column names
            candidates = [
                ("employees", ["employee_id", "name", "dob", "jod"]),  # jod = joining date
            ]
            for table, cols in candidates:
                try:
                    cur.execute(f"SELECT {', '.join(cols)} FROM {table} WHERE employee_id = ?", (str(user_id),))
                    row = cur.fetchone()
                    if row:
                        uid, name, dob_s, doj_s = row
                        return {
                            "id": str(uid),
                            "name": name,
                            "dob": _parse_date(dob_s),
                            "doj": _parse_date(doj_s),
                        }
                except sqlite3.Error:
                    continue
        except sqlite3.Error:
            pass
        finally:
            try:
                con.close()
            except Exception:
                pass

    # Fallback: try enrolled_faces/metadata.json mapping id->name
    meta_path = Path("/home/stark/Desktop/Lost---Found-2.0/enrolled_faces/metadata.json")
    if meta_path.exists():
        try:
            data = json.loads(meta_path.read_text(encoding="utf-8"))
            entry = data.get(str(user_id))
            if entry:
                return {
                    "id": str(user_id),
                    "name": entry.get("name", f"User {user_id}"),
                    "dob": _parse_date(entry.get("date_of_birth")),
                    "doj": _parse_date(entry.get("joining_date")),
                }
        except Exception:
            pass
    return None


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        parts = str(value).split("T")[0]
        y, m, d = map(int, parts.split("-"))
        return date(y, m, d)
    except Exception:
        return None


def get_user_events_for_date(user_id: int | str, date_: date) -> List[Dict]:
    results: List[Dict] = []

    # First, try SQLite table `special_occasions` 
    if DB_PATH.exists():
        try:
            con = _connect_readonly(DB_PATH)
            cur = con.cursor()
            try:
                cur.execute(
                    "SELECT employee_id, occasion_date, message, occasion_type FROM special_occasions WHERE employee_id = ? AND occasion_date = ? AND active = 1",
                    (str(user_id), date_.isoformat()),
                )
                for row in cur.fetchall():
                    results.append(
                        {"user_id": str(row[0]), "date": row[1], "title": row[2], "type": row[3]}
                    )
            except sqlite3.Error:
                pass
        except sqlite3.Error:
            pass
        finally:
            try:
                con.close()
            except Exception:
                pass

    # Fallback: JSON file
    if not results and EVENTS_JSON_PATH.exists():
        try:
            items = json.loads(EVENTS_JSON_PATH.read_text(encoding="utf-8"))
            for item in items if isinstance(items, list) else []:
                if str(item.get("user_id")) == str(user_id) and item.get("date") == date_.isoformat():
                    results.append(
                        {
                            "user_id": str(item.get("user_id")),
                            "date": item.get("date"),
                            "title": item.get("title"),
                            "type": item.get("type"),
                        }
                    )
        except Exception:
            pass

    return results


