"""Remember homes, their price history and the ones you saved, in one SQLite file."""

import sqlite3
from pathlib import Path

from .models import Listing

SCHEMA = """
CREATE TABLE IF NOT EXISTS homes (
    id         TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prices (
    home_id TEXT NOT NULL REFERENCES homes(id),
    seen_on TEXT NOT NULL,
    rent    INTEGER NOT NULL,
    PRIMARY KEY (home_id, seen_on)
);
CREATE TABLE IF NOT EXISTS saved (
    home_id  TEXT PRIMARY KEY REFERENCES homes(id),
    saved_on TEXT NOT NULL
);
"""


class HomeStore:
    def __init__(self, path: Path | str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def record(self, homes: list[Listing], today: str):
        """Save each home, and add a price row only when the rent has changed."""
        with self.db:
            for home in homes:
                self.db.execute(
                    """INSERT INTO homes VALUES (?, ?, ?, ?)
                       ON CONFLICT(id) DO UPDATE SET title = excluded.title, last_seen = excluded.last_seen""",
                    (home.id, home.title, today, today))
                last = self.db.execute(
                    "SELECT rent FROM prices WHERE home_id = ? ORDER BY seen_on DESC LIMIT 1", (home.id,)).fetchone()
                if last is None or last[0] != home.rent:
                    self.db.execute(
                        """INSERT INTO prices VALUES (?, ?, ?)
                           ON CONFLICT(home_id, seen_on) DO UPDATE SET rent = excluded.rent""",
                        (home.id, today, home.rent))

    def set_saved(self, home_id: str, saved: bool, today: str) -> bool:
        """Save or unsave a home. Returns False if the home is not known."""
        with self.db:
            if not self.db.execute("SELECT 1 FROM homes WHERE id = ?", (home_id,)).fetchone():
                return False
            if saved:
                self.db.execute("INSERT OR IGNORE INTO saved VALUES (?, ?)", (home_id, today))
            else:
                self.db.execute("DELETE FROM saved WHERE home_id = ?", (home_id,))
        return True

    def saved_ids(self) -> set[str]:
        return {row[0] for row in self.db.execute("SELECT home_id FROM saved")}

    def price_drops(self) -> dict[str, int]:
        """How far each home is below its first recorded rent, for homes that got cheaper."""
        rows = self.db.execute("""
            SELECT homes.id, first.rent - latest.rent
            FROM homes
            JOIN prices AS first  ON first.home_id = homes.id
                AND first.seen_on = (SELECT MIN(seen_on) FROM prices WHERE home_id = homes.id)
            JOIN prices AS latest ON latest.home_id = homes.id
                AND latest.seen_on = (SELECT MAX(seen_on) FROM prices WHERE home_id = homes.id)
            WHERE latest.rent < first.rent""")
        return dict(rows.fetchall())
