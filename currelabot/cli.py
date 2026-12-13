import argparse
import json
import os
from typing import Any

from currelabot.analytics.stats import format_stats, get_stats
from currelabot.bot.scheduler import calculate_interval_seconds, run_periodic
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
from currelabot.sources.writer import build_source_dict, save_source_config
from currelabot.storage.database import Database
from currelabot.utils.logger import setup_logging


def _get_db() -> Database:
    db = Database(DB_PATH)
    db.init_db()
    return db


def _prompt_text(label: str, default: str = "", required: bool = False) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = input(f"{label}{suffix}: ").strip()
        if value:
            return value
        if default:
            return default
        if not required:
            return ""
        print("  This field is required.")


def _prompt_bool(label: str, default: bool = True) -> bool:
    hint = "Y/n" if default else "y/N"
    while True:
        raw = input(f"{label} [{hint}]: ").strip().lower()
        if not raw:
            return default
        if raw in {"y", "yes", "s", "si", "sí"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("  Please answer 'y' or 'n'.")


def _parse_scalar(raw: str) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _prompt_kv_dict(title: str) -> dict[str, Any]:
    print(f"\n{title} (press Enter with empty key to finish):")
    result: dict[str, Any] = {}
    while True:
        key = input("  Key: ").strip()
        if not key:
            break
        raw_val = input(f"  Value for '{key}': ").strip()
        result[key] = _parse_scalar(raw_val)
    return result


def _collect_source_interactively() -> dict[str, Any]:
    print("=== Interactive REST API Source Wizard ===\n")
    name = _prompt_text("Source name (e.g. Remotive)", required=True)
    url = _prompt_text("Endpoint URL (use {api_key} if key goes in URL)", required=True)
    method = _prompt_text("HTTP method (GET or POST)", default="GET").upper()

    api_key = (
        _prompt_text(".env variable name for API key (e.g. JOOBLE_API_KEY)", required=True)
        if "{api_key}" in url
        else None
    )

    auth_env: list[str] | None = None
    if _prompt_bool("Uses HTTP Basic Auth (user/pass in .env)?", default=False):
        auth_env = [
            _prompt_text(".env variable for username", required=True),
            _prompt_text(".env variable for password", required=True),
        ]

    params = _prompt_kv_dict("Query parameters (params)") if method == "GET" else None
    json_body = _prompt_kv_dict("JSON request body (json_body)") if method == "POST" else None

    print("\n--- JSON field mapping (press Enter to accept default) ---")
    mapping: dict[str, str] = {
        "items_path": _prompt_text("Path to offers list (e.g. jobs)", default=""),
        "external_id": _prompt_text("External ID field", default="id"),
        "title": _prompt_text("Title field", default="title"),
        "company": _prompt_text("Company field", default="company"),
        "location": _prompt_text("Location field", default="location"),
        "job_type": _prompt_text("Contract type field", default="job_type"),
        "url": _prompt_text("Offer URL field", default="url"),
    }
    salary = _prompt_text("Salary field (optional)", default="")
    if salary:
        mapping["salary"] = salary
    published_at = _prompt_text("Published date field (optional)", default="")
    if published_at:
        mapping["published_at"] = published_at

    enabled = _prompt_bool("\nEnable this source immediately?", default=True)

    return build_source_dict(
        name=name,
        url=url,
        mapping=mapping,
        method=method,
        params=params,
        json_body=json_body,
        api_key=api_key,
        auth_env=auth_env,
        enabled=enabled,
    )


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
        print("\nNo new coincidences for active alerts.")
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


def cmd_auto(args: argparse.Namespace) -> None:
    try:
        interval_seconds = calculate_interval_seconds(
            times_per_day=args.times_per_day,
            interval_minutes=args.interval_minutes,
        )
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return

    print(
        f"Auto mode started (every {interval_seconds / 60:.1f} minutes). "
        "Press Ctrl+C to stop."
    )
    run_periodic(task=lambda: cmd_run(args), interval_seconds=interval_seconds)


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
    try:
        if args.interactive or not args.name or not args.url:
            source_data = _collect_source_interactively()
        else:
            params = json.loads(args.params) if args.params else None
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

            source_data = build_source_dict(
                name=args.name,
                url=args.url,
                mapping=mapping,
                method=args.method,
                params=params,
            )
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"Invalid source data: {exc}")
        return

    print("\nGenerated JSON preview:")
    print(json.dumps(source_data, indent=2, ensure_ascii=False))

    if not _prompt_bool("\nSave this source?", default=True):
        print("Operation cancelled.")
        return

    try:
        saved_path = save_source_config(source_data, SOURCES_DIR, overwrite=args.overwrite)
    except FileExistsError:
        if _prompt_bool("A source with that name already exists. Overwrite?", default=False):
            saved_path = save_source_config(source_data, SOURCES_DIR, overwrite=True)
        else:
            print("Operation cancelled.")
            return

    print(f"Source '{source_data['name']}' saved on {saved_path}.")

def cmd_stats(args: argparse.Namespace) -> None:
    _get_db()
    try:
        stats = get_stats(DB_PATH, top_n=args.top)
    except ValueError as exc:
        print(f"Error: {exc}")
        return

    print(format_stats(stats, top_n=args.top))

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="currelabot",
        description="CurrelaBot: modular tracker for job offers.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_run = subparsers.add_parser("run", help="Executes pipeline and notifies coincidences.")
    p_run.add_argument("--no-email", action="store_true", help="Doesn't send emails.")
    p_run.add_argument("--limit", type=int, default=5, help="Maximum job offers shown per alert.")
    p_run.set_defaults(func=cmd_run)

    p_auto = subparsers.add_parser("auto", help="Runs pipeline periodically in a loop.")
    p_auto.add_argument(
        "--times-per-day",
        type=int,
        default=3,
        help="How many times per day to run (default: 3).",
    )
    p_auto.add_argument(
        "--interval-minutes",
        type=float,
        default=None,
        help="Exact interval in minutes (overrides --times-per-day).",
    )
    p_auto.add_argument("--no-email", action="store_true", help="Doesn't send emails.")
    p_auto.add_argument("--limit", type=int, default=5, help="Maximum job offers shown per alert.")
    p_auto.set_defaults(func=cmd_auto)

    p_list_alerts = subparsers.add_parser("list-alerts", help="List active alerts.")
    p_list_alerts.set_defaults(func=cmd_list_alerts)

    p_add_alert = subparsers.add_parser("add-alert", help="Creates new alert.")
    p_add_alert.add_argument("--keywords", required=True, help="Keywords separated with commas.")
    p_add_alert.add_argument("--location", default="", help="Location filter (optional).")
    p_add_alert.add_argument("--type", default="", help="Contract type filter (optional).")
    p_add_alert.add_argument("--email", action="store_true", help="Activates email alert.")
    p_add_alert.set_defaults(func=cmd_add_alert)

    p_del_alert = subparsers.add_parser("delete-alert", help="Deletes an alert from ID.")
    p_del_alert.add_argument("alert_id", type=int, help="ID number of alert.")
    p_del_alert.set_defaults(func=cmd_delete_alert)

    p_list_sources = subparsers.add_parser("list-sources", help="Lists JSON loaded sources.")
    p_list_sources.set_defaults(func=cmd_list_sources)

    p_stats = subparsers.add_parser("stats", help="Shows SQLite statistics for offers and alerts.")
    p_stats.add_argument( "--top", type=int, default=5, help="Number of top companies to display (default: 5).", )
    p_stats.set_defaults(func=cmd_stats)

    p_add_source = subparsers.add_parser("add-source", help="Adds a REST API source in JSON.")
    p_add_source.add_argument("-i", "--interactive", action="store_true", help="Launch interactive wizard.")
    p_add_source.add_argument("--name", default="", help="Visible name of source.")
    p_add_source.add_argument("--url", default="", help="URL of REST endpoint.")
    p_add_source.add_argument("--method", default="GET", help="HTTP method (default: GET).")
    p_add_source.add_argument("--params", default="", help="Query parameters in JSON format.")
    p_add_source.add_argument("--items-path", default="", help="Path to offer list in JSON.")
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
