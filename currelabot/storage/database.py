import sqlite3
from contextlib import closing
from pathlib import Path

from currelabot.config import DB_PATH
from currelabot.models import Alert, Offer


class Database:
    def __init__(self, path: Path = DB_PATH) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with closing(self._get_connection()) as conn, conn:
            conn.executescript(
                """
                    CREATE TABLE IF NOT EXISTS offers (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ext_id TEXT NOT NULL,
                        src TEXT NOT NULL,
                        title TEXT NOT NULL,
                        comp TEXT NOT NULL,
                        location TEXT NOT NULL,
                        url TEXT NOT NULL,
                        type TEXT NOT NULL,
                        salary TEXT,
                        pub_at TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(ext_id, src)
                    );

                    CREATE TABLE IF NOT EXISTS alerts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        keywords TEXT NOT NULL,
                        location TEXT NOT NULL,
                        type TEXT NOT NULL,
                        send_email INTEGER NOT NULL DEFAULT 0,
                        active INTEGER NOT NULL DEFAULT 1
                    )
                    """
            )

    def save_offer(self, off: Offer) -> bool:
        query = """
        INSERT OR IGNORE INTO offers (ext_id, src, title, comp, location, url, type, salary, pub_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            off.ext_id,
            off.src,
            off.title,
            off.comp,
            off.location,
            off.url,
            off.type,
            off.salary,
            off.pub_at,
        )

        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(query, params)
            return cursor.rowcount > 0

    def get_recent_offers(self, limit: int = 20) -> list[Offer]:
        query = """
        SELECT ext_id, src, title, comp, location, url, type, salary, pub_at
        FROM offers
        ORDER BY created_at DESC
        LIMIT ?
        """
        with closing(self._get_connection()) as conn:
            cursor = conn.execute(query, (limit,))
            rows = cursor.fetchall()
            return [Offer(**row) for row in rows]

    def add_alert(self, a: Alert) -> int:
        query = """
        INSERT INTO alerts (keywords, location, type, send_email, active)
        VALUES (?, ?, ?, ?, ?)
        """
        params = (
            a.keywords,
            a.location,
            a.type,
            int(a.send_email),
            int(a.active),
        )

        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(query, params)
            if cursor.lastrowid is None:
                raise RuntimeError("Failed to insert alert into the database.")
            return cursor.lastrowid

    def get_active_alerts(self) -> list[Alert]:
        query = """
        SELECT id, keywords, location, type, send_email, active
        FROM alerts
        WHERE active = 1
        ORDER BY id ASC
        """
        with closing(self._get_connection()) as conn:
            cursor = conn.execute(query)
            rows = cursor.fetchall()
            return [Alert(**row) for row in rows]
            
    def deactivate_alert(self, id: int) -> bool:
        query = """
        UPDATE alerts
        SET active = 0
        WHERE id = ? AND active = 1
        """ 
        with closing(self._get_connection()) as conn, conn: 
            cursor = conn.execute(query, (id,))
            return cursor.rowcount > 0


    def delete_alert(self, id: int) -> bool:
        query = """
        DELETE FROM alerts 
        WHERE id = ? AND active = 0
        """
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(query, (id,))
            return cursor.rowcount > 0

    def delete_and_deactivate_alerts(self, id: int) -> bool: 
        return self.deactivate_alert(id) and self.delete_alert(id)
    
    def get_deactivated_alerts(self) -> list[Alert]
         query = """
        SELECT id, keywords, location, type, send_email, active
        FROM alerts
        WHERE active = 0
        ORDER BY id ASC
        """
        with closing(self._get_connection()) as conn:
            cursor = conn.execute(query)
            rows = cursor.fetchall()
            return [Alert(**row) for row in rows]
    
    def clear_deactivated_alerts(self) -> int:
        query = """
        DELETE FROM alerts 
        WHERE active = 0
        """ 
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(query)
            return cursor.rowcount

       