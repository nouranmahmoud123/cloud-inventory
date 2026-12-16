"""Write the report as JSON, YAML, Markdown or HTML."""

from __future__ import annotations

import html
import json
import os
from typing import List

from .errors import InventoryError


def _money(value) -> str:
    return "n/a" if value is None else f"${value:,.2f}"


def render_json(report: dict) -> str:
    return json.dumps(report, indent=2) + "\n"


def render_yaml(report: dict) -> str:
    try:
        import yaml
    except ImportError:
        raise InventoryError("PyYAML is not installed. Run: pip install pyyaml") from None
    return yaml.safe_dump(report, sort_keys=False)


def render_markdown(report: dict) -> str:
    lines = [
        "# Cloud Inventory Report",
        "",
        f"Generated at {report['generated_at']}",
        "",
        f"- **Servers:** {report['total_servers']}",
        f"- **States:** {report['by_state']}",
        f"- **Estimated monthly cost:** {_money(report['monthly_cost'])}",
        "",
        "## Cost by environment",
        "",
        "| Environment | Monthly cost |",
        "|---|---|",
    ]
    lines += [f"| {k} | {_money(v)} |" for k, v in report["cost_by_env"].items()]

    lines += ["", "## Warnings", ""]
    if report["warnings"]:
        lines += [f"- `{w['type']}`: {w['server']}" for w in report["warnings"]]
    else:
        lines.append("No warnings.")

    lines += [
        "",
        "## Servers",
        "",
        "| Name | Type | Region | State | Env | Owner | Monthly cost |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in report["servers"]:
        lines.append(
            f"| {s['name']} | {s['type']} | {s['region']} | {s['state']} "
            f"| {s['env'] or '-'} | {s['owner'] or '-'} | {_money(s['monthly_cost'])} |"
        )
    return "\n".join(lines) + "\n"


_CSS = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f6f8;color:#1f2933}
main{max-width:980px;margin:0 auto;padding:32px 20px}
h1{margin:0 0 4px}h2{margin-top:32px}
.muted{color:#6b7785;font-size:14px}
.cards{display:flex;gap:16px;flex-wrap:wrap;margin-top:20px}
.card{background:#fff;border-radius:10px;padding:16px 20px;flex:1;min-width:180px;
box-shadow:0 1px 3px rgba(0,0,0,.08)}
.card b{display:block;font-size:28px;margin-top:4px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;
overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid #e4e7eb;font-size:14px}
th{background:#eef1f4}
.bar{background:#e4e7eb;border-radius:6px;height:14px}
.bar span{display:block;background:#2f6fed;height:14px;border-radius:6px}
.stopped{color:#9aa5b1}.warn{background:#fff4e5;border-left:4px solid #f59e0b;
padding:8px 12px;margin:6px 0;border-radius:4px}
"""


def render_html(report: dict) -> str:
    e = html.escape

    biggest = max(report["cost_by_env"].values(), default=0) or 1
    env_rows = "".join(
        f"<tr><td>{e(k)}</td><td>{_money(v)}</td>"
        f"<td style='width:50%'><div class='bar'><span style='width:{v / biggest * 100:.0f}%'>"
        f"</span></div></td></tr>"
        for k, v in report["cost_by_env"].items()
    )

    warnings = "".join(
        f"<div class='warn'><b>{e(w['type'])}</b>: {e(w['server'])}</div>"
        for w in report["warnings"]
    ) or "<p>No warnings.</p>"

    server_rows = "".join(
        f"<tr class='{'stopped' if s['state'] == 'stopped' else ''}'>"
        f"<td>{e(s['name'])}</td><td>{e(s['type'])}</td><td>{e(s['region'])}</td>"
        f"<td>{e(s['state'])}</td><td>{e(s['env'] or '-')}</td>"
        f"<td>{e(s['owner'] or '-')}</td><td>{_money(s['monthly_cost'])}</td></tr>"
        for s in report["servers"]
    )

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Cloud Inventory Report</title><style>{_CSS}</style></head>
<body><main>
<h1>Cloud Inventory Report</h1>
<div class="muted">Generated at {e(report['generated_at'])}</div>
<div class="cards">
<div class="card">Servers<b>{report['total_servers']}</b></div>
<div class="card">Estimated monthly cost<b>{_money(report['monthly_cost'])}</b></div>
<div class="card">Warnings<b>{len(report['warnings'])}</b></div>
</div>
<h2>Cost by environment</h2>
<table><tr><th>Environment</th><th>Monthly cost</th><th></th></tr>{env_rows}</table>
<h2>Warnings</h2>{warnings}
<h2>Servers</h2>
<table><tr><th>Name</th><th>Type</th><th>Region</th><th>State</th><th>Env</th>
<th>Owner</th><th>Monthly cost</th></tr>{server_rows}</table>
</main></body></html>
"""


RENDERERS = {
    "json": ("report.json", render_json),
    "yaml": ("report.yaml", render_yaml),
    "md": ("report.md", render_markdown),
    "html": ("report.html", render_html),
}
FORMATS = list(RENDERERS)


def write_reports(report: dict, output_dir: str, formats: List[str]) -> List[str]:
    """Write the report in every requested format. JSON is always written."""
    try:
        os.makedirs(output_dir, exist_ok=True)
        paths = []
        for fmt in dict.fromkeys(["json", *formats]):
            filename, render = RENDERERS[fmt]
            path = os.path.join(output_dir, filename)
            with open(path, "w", encoding="utf-8") as f:
                f.write(render(report))
            paths.append(path)
        return paths
    except OSError as e:
        raise InventoryError(f"Cannot write report to {output_dir}: {e}") from None
