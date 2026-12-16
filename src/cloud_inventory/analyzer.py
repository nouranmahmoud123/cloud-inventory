"""Turn a list of servers into a report (counts, costs, warnings, savings)."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple

from .errors import UnknownInstanceType
from .models import Server


def server_cost(server: Server) -> Optional[float]:
    """Monthly cost of one server, or None if its type has no price."""
    try:
        return server.monthly_cost()
    except UnknownInstanceType:
        return None


def estimate_cost(servers: List[Server]) -> Tuple[float, List[Server]]:
    """Return (total monthly cost, servers skipped because of unknown type)."""
    total = 0.0
    unknown = []
    for s in servers:
        cost = server_cost(s)
        if cost is None:
            unknown.append(s)  # skip it in the total
        else:
            total += cost
    return round(total, 2), unknown


def cost_by(servers: List[Server], key: Callable[[Server], str]) -> Dict[str, float]:
    """Group the monthly cost by any key (env, region...), biggest first."""
    groups: Dict[str, float] = {}
    for s in servers:
        cost = server_cost(s)
        if cost is not None:
            groups[key(s)] = groups.get(key(s), 0.0) + cost
    rounded = {k: round(v, 2) for k, v in groups.items()}
    return dict(sorted(rounded.items(), key=lambda item: (-item[1], item[0])))


def build_savings(servers: List[Server]) -> dict:
    stopped = [s.name for s in servers if s.state == "stopped"]
    running = [
        (server_cost(s), s.name)
        for s in servers
        if s.state == "running" and server_cost(s) is not None
    ]
    top = None
    if running:
        cost, name = max(running)
        top = {"name": name, "monthly_cost": cost}
    return {"stopped_servers": stopped, "most_expensive_running": top}


def build_report(servers: List[Server], stop_untagged: bool = False) -> dict:
    total, unknown = estimate_cost(servers)

    warnings = [
        {"type": "missing_env_tag", "server": s.name}
        for s in servers
        if not s.has_env_tag()
    ]
    warnings += [
        {"type": "unknown_type", "server": s.name, "instance_type": s.instance_type}
        for s in unknown
    ]

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_servers": len(servers),
        "by_state": dict(Counter(s.state for s in servers)),
        "by_region": dict(Counter(s.region for s in servers)),
        "monthly_cost": total,
        "cost_by_env": cost_by(servers, lambda s: s.env or "untagged"),
        "cost_by_region": cost_by(servers, lambda s: s.region),
        "warnings": warnings,
        "savings": build_savings(servers),
        "servers": [
            {
                "name": s.name,
                "type": s.instance_type,
                "region": s.region,
                "state": s.state,
                "env": s.env,
                "owner": s.tags.get("owner"),
                "monthly_cost": server_cost(s),
            }
            for s in servers
        ],
    }

    if stop_untagged:
        # this only changes the objects in memory (a what-if simulation)
        untagged = [s for s in servers if not s.has_env_tag()]
        for s in untagged:
            s.stop()
        new_total, _ = estimate_cost(servers)
        report["stop_untagged"] = {
            "stopped": [s.name for s in untagged],
            "new_monthly_cost": new_total,
            "saved": round(total - new_total, 2),
        }
    return report
