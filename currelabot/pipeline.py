import logging
from dataclasses import dataclass, field
from pathlib import Path

import requests

from currelabot.analytics.filters import filter_offs_for_alerts
from currelabot.models import Alert, Offer
from currelabot.sources.loader import build_srcs, load_src_configs
from currelabot.storage.database import Database

logger = logging.getLogger(__name__)

@dataclass
class PipelineResult:
    fetched_c: int = 0
    new_offs: list[Offer] = field(default_factory=list)
    matches: list[tuple[Alert, list[Offer]]] = field(default_factory=list)
    errs: list[str] = field(default_factory=list)

def run_pipeline(db: Database, src_dir: Path) -> PipelineResult:
    result = PipelineResult()

    cfgs = load_src_configs(src_dir)
    srcs = build_srcs(cfgs)

    for src in srcs:
        try:
            offs = src.fetch_offers()
        except(requests.RequestException, ValueError) as exc:
            msg = f"Source error (on '{src.cfg.name}'): {exc}"
            logger.warning(msg)
            result.errs.append(msg)
            continue

        result.fetched_c += len(offs)

        for o in offs:
            if db.save_offer(o):
                result.new_offs.append(o)

    if not result.new_offs:
        return result

    active_a = db.get_active_alerts()
    for a in active_a:
        matched_offs = filter_offs_for_alerts(result.new_offs, a)
        if matched_offs:
            result.matches.append((a, matched_offs))

    return result
