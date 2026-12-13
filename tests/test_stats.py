import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from currelabot.analytics.stats import BotStats, format_stats, get_stats


def _create_test_db(db_path: Path) -> None:
    with closing(sqlite3.connect(db_path)) as conn:
        conn.executescript(
            """
            CREATE TABLE offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                src TEXT NOT NULL,
                comp TEXT
            );
            CREATE TABLE alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                active INTEGER NOT NULL
            );
            """
        )
        conn.commit()


class TestStats(unittest.TestCase):
    def test_get_stats_empty_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "empty.db"
            _create_test_db(db_path)

            stats = get_stats(db_path, top_n=5)

            self.assertEqual(stats.total_offers, 0)
            self.assertEqual(stats.offers_by_src, [])
            self.assertEqual(stats.top_companies, [])
            self.assertEqual(stats.total_alerts, 0)
            self.assertEqual(stats.active_alerts, 0)

    def test_get_stats_populated_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "populated.db"
            _create_test_db(db_path)

            with closing(sqlite3.connect(db_path)) as conn:
                conn.executemany(
                    "INSERT INTO offers (src, comp) VALUES (?, ?)",
                    [
                        ("Jooble", "Acme"),
                        ("Jooble", "Acme"),
                        ("Remotive", "Acme"),
                        ("Remotive", "Beta"),
                        ("Jooble", ""),
                        ("Jooble", None),
                    ],
                )
                conn.executemany(
                    "INSERT INTO alerts (active) VALUES (?)",
                    [(1,), (1,), (0,)],
                )
                conn.commit()

            stats = get_stats(db_path, top_n=1)

            self.assertEqual(stats.total_offers, 6)
            self.assertEqual(stats.offers_by_src, [("Jooble", 4), ("Remotive", 2)])
            # Excluye empresas vacías/NULL y respeta top_n=1
            self.assertEqual(stats.top_companies, [("Acme", 3)])
            self.assertEqual(stats.total_alerts, 3)
            self.assertEqual(stats.active_alerts, 2)

    def test_get_stats_invalid_top_n(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test.db"
            _create_test_db(db_path)

            with self.assertRaises(ValueError):
                get_stats(db_path, top_n=0)

    def test_format_stats_output(self) -> None:
        stats = BotStats(
            total_offers=3,
            offers_by_src=[("Jooble", 2), ("Remotive", 1)],
            top_companies=[("Acme", 2)],
            total_alerts=2,
            active_alerts=1,
        )

        text = format_stats(stats, top_n=5)

        self.assertIn("Total stored offers: 3", text)
        self.assertIn("Alerts: 1 active / 2 total", text)
        self.assertIn("- Jooble: 2", text)
        self.assertIn("- Acme: 2", text)


if __name__ == "__main__":
    unittest.main()
