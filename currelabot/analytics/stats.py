import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BotStats:
    total_offers: int
    offers_by_src: list[tuple[str, int]]
    top_companies: list[tuple[str, int]]
    total_alerts: int
    active_alerts: int


def get_stats(db_path: Path, top_n: int = 5) -> BotStats:
    if top_n <= 0:
        raise ValueError("top_n must be greater than 0.")

    with closing(sqlite3.connect(db_path)) as conn:
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM offers")
        total_offers = cur.fetchone()[0]

        cur.execute(
            """
            SELECT src, COUNT(*) AS total
            FROM offers
            GROUP BY src
            ORDER BY total DESC
            """
        )
        offers_by_src = [(row[0], row[1]) for row in cur.fetchall()]

        cur.execute(
            """
            SELECT comp, COUNT(*) AS total
            FROM offers
            WHERE comp IS NOT NULL AND TRIM(comp) != ''
            GROUP BY comp
            ORDER BY total DESC
            LIMIT ?
            """,
            (top_n,),
        )
        top_companies = [(row[0], row[1]) for row in cur.fetchall()]

        cur.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(SUM(CASE WHEN active = 1 THEN 1 ELSE 0 END), 0)
            FROM alerts
            """
        )
        total_alerts, active_alerts = cur.fetchone()

    return BotStats(
        total_offers=total_offers,
        offers_by_src=offers_by_src,
        top_companies=top_companies,
        total_alerts=total_alerts,
        active_alerts=active_alerts,
    )


def format_stats(stats: BotStats, top_n: int = 5) -> str:
    lines = [
        "=== CurrelaBot Statistics ===",
        f"Total stored offers: {stats.total_offers}",
        f"Alerts: {stats.active_alerts} active / {stats.total_alerts} total",
        "",
        "Offers by source:",
    ]

    if not stats.offers_by_src:
        lines.append("  (no offers yet)")
    else:
        for src_name, count in stats.offers_by_src:
            lines.append(f"  - {src_name}: {count}")

    lines.extend(["", f"Top {top_n} companies:"])
    if not stats.top_companies:
        lines.append("  (no comp data yet)")
    else:
        for comp_name, count in stats.top_companies:
            lines.append(f"  - {comp_name}: {count}")

    return "\n".join(lines)
