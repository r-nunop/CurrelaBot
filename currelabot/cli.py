import argparse
import json
import os
import re
from pathlib import Path

from currelabot.config import (
    DB_PATH,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USER,
    SOURCES_DIR,
)
from currelabot.models import Alert
from currelabot.notifications.email_sender import EmailNotifier
from currelabot.pipeline import run_pipeline
from currelabot.sources.loader import load_src_configs
from currelabot.storage.database import Database
from currelabot.utils.logger import setup_logging


def _get_db() -> Database:
    db = Database(DB_PATH)
    db.init_db()
    return db


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return slug or "custom_source"


def cmd_run(args: argparse.Namespace) -> None:
    db = _get_db()
    result = run_pipeline(db, SOURCES_DIR)

    print(f"Downloaded Offers: {result.fetched_c}")
    print(f"New Saved Offers: {len(result.new_offs)}")

    if result.errs:
        print("\nErrors on sources:")
        for err in result.errs:
            print(f"  - {err}")

    if not result.matches:
        print("\nNo new coindicendes for new alert matches.")
        return

    print("\nFound coincidences:")
    for alert, offers in result.matches:
        print(f"  Alert #{alert.id} ('{alert.keywords}') -> {len(offers)} offer(s):")
        for offer in offers[: args.limit]:
            print(f"    * [{offer.src}] {offer.title} ({offer.comp}) -> {offer.url}")

    if args.no_email:
        print("\nOmitted mail delivery (--no-email).")
        return

    recipient = os.getenv("SMTP_TO", "") or SMTP_USER
    notifier = EmailNotifier(
        host=SMTP_HOST,
        port=SMTP_PORT,
        usr=SMTP_USER,
        passwd=SMTP_PASSWORD,
        recipient=recipient,
    )
    sent = notifier.notify_matches(result.matches)
    print(f"\nSent emails: {sent}")


def cmd_list_alerts(_args: argparse.Namespace) -> None:
    db = _get_db()
    alerts = db.get_active_alerts()
    if not alerts:
        print("No active alerts.")
        return

    for alert in alerts:
        email_flag = "Yes" if alert.send_email else "No"
        print(
            f"#{alert.id} | keywords='{alert.keywords}' | "
            f"location='{alert.location or 'Any'}' | "
            f"type='{alert.type or 'Any'}' | email={email_flag}"
        )


def cmd_add_alert(args: argparse.Namespace) -> None:
    db = _get_db()
    alert = Alert(
        id=None,
        keywords=args.keywords,
        location=args.location,
        type=args.type,
        send_email=args.email,
        active=True,
    )
    db.add_alert(alert)
    print(f"Created alert for '{alert.keywords}' (email={'Yes' if alert.send_email else 'No'}).")


def cmd_delete_alert(args: argparse.Namespace) -> None:
    db = _get_db()
    deleted = db.delete_alert(args.alert_id)
    if deleted is False:
        print(f"No alert found w/ ID {args.alert_id}.")
    else:
        print(f"Deleted alert #{args.alert_id}.")


def cmd_list_sources(_args: argparse.Namespace) -> None:
    configs = load_src_configs(SOURCES_DIR)
    if not configs:
        print(f"No sources configured on {SOURCES_DIR}.")
        return

    for cfg in configs:
        estado = "ACTIVE" if cfg.enabled else "INACTIVE"
        print(f"- {cfg.name} [{estado}] ({cfg.method} {cfg.url})")


def cmd_add_source(args: argparse.Namespace) -> None:
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    file_path: Path = SOURCES_DIR / f"{_slugify(args.name)}.json"

    if file_path.exists() and not args.overwrite:
        print(f"Already exists '{file_path.name}'. Use --overwrite if you want to replacen it.")
        return

    try:
        params = json.loads(args.params) if args.params else {}
    except json.JSONDecodeError as exc:
        print(f"Error on --params (must be valid JSON): {exc}")
        return

    mapping = {
        "items_path": args.items_path,
        "external_id": args.external_id,
        "title": args.title,
        "company": args.company,
        "location": args.location,
        "job_type": args.job_type,
        "url": args.offer_url,
    }
    if args.salary:
        mapping["salary"] = args.salary
    if args.published_at:
        mapping["published_at"] = args.published_at

    source_data = {
        "name": args.name,
        "type": "rest_api",
        "method": args.method.upper(),
        "url": args.url,
        "params": params,
        "mapping": mapping,
        "enabled": True,
    }

    with file_path.open("w", encoding="utf-8") as f:
        json.dump(source_data, f, indent=2, ensure_ascii=False)

    print(f"Source '{args.name}' saved on {file_path}.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="currelabot",
        description="CurrelaBot: modular tracker for job offers.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_run = subparsers.add_parser("run", help="Executes pipeline and notifies coincidences.")
    p_run.add_argument("--no-email", action="store_true", help="Doesn't send emails.")
    p_run.add_argument("--limit", type=int, default=5, help="Maximun job offers showed per alert.")
    p_run.set_defaults(func=cmd_run)

    p_list_alerts = subparsers.add_parser("list-alerts", help="List active alerts.")
    p_list_alerts.set_defaults(func=cmd_list_alerts)

    p_add_alert = subparsers.add_parser("add-alert", help="Creates new alert.")
    p_add_alert.add_argument("--keywords", required=True, help="Key words separated with commas.")
    p_add_alert.add_argument("--location", default="", help="Location filter (optional).")
    p_add_alert.add_argument("--type", default="", help="Contract type filter (optional).")
    p_add_alert.add_argument("--email", action="store_true", help="Activates email alert.")
    p_add_alert.set_defaults(func=cmd_add_alert)

    p_del_alert = subparsers.add_parser("delete-alert", help="Deletes an alert from ID.")
    p_del_alert.add_argument("alert_id", type=int, help="ID number of alert.")
    p_del_alert.set_defaults(func=cmd_delete_alert)

    p_list_sources = subparsers.add_parser("list-sources", help="Lists JSON loaded sources.")
    p_list_sources.set_defaults(func=cmd_list_sources)

    p_add_source = subparsers.add_parser("add-source", help="Adds a REST API source on JSON.")
    p_add_source.add_argument("--name", required=True, help="Visible name of source.")
    p_add_source.add_argument("--url", required=True, help="URL of endpoint REST.")
    p_add_source.add_argument("--method", default="GET", help="HTTP method (default: GET).")
    p_add_source.add_argument("--params", default="", help="Query parametres on JSON format.")
    p_add_source.add_argument("--items-path", default="", help="Route to offer list on JSON.")
    p_add_source.add_argument("--external-id", default="id", help="External ID field.")
    p_add_source.add_argument("--title", default="title", help="Title field.")
    p_add_source.add_argument("--company", default="company", help="Company field.")
    p_add_source.add_argument("--location", default="location", help="Company location.")
    p_add_source.add_argument("--job-type", default="job_type", help="Contract type field.")
    p_add_source.add_argument("--offer-url", default="url", help="URL offer field.")
    p_add_source.add_argument("--salary", default="", help="Salary field (optional).")
    p_add_source.add_argument("--published-at", default="", help="Published date field (optional).")
    p_add_source.add_argument("--overwrite", action="store_true", help="Overwrites if already exists.")
    p_add_source.set_defaults(func=cmd_add_source)

    return parser


def main() -> None:
    setup_logging()
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
