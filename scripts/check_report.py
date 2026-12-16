"""Verify report.json against the expected result for the provided data."""

import json
import os
import sys

output_dir = os.environ.get("OUTPUT_DIR", ".")
path = os.path.join(output_dir, "report.json")

try:
    with open(path, encoding="utf-8") as f:
        report = json.load(f)
except FileNotFoundError:
    print(f"FAIL: {path} not found. Run inventory.py first.")
    sys.exit(1)

warnings = {(w["type"], w["server"]) for w in report.get("warnings", [])}

checks = [
    ("total_servers is 10", report.get("total_servers") == 10),
    ("by_state is running 7 and stopped 3",
     report.get("by_state") == {"running": 7, "stopped": 3}),
    ("by_region is us-east-1 4, eu-west-1 3, us-west-2 3",
     report.get("by_region") ==
     {"us-east-1": 4, "eu-west-1": 3, "us-west-2": 3}),
    ("monthly_cost is 153.58", report.get("monthly_cost") == 153.58),
    ("warning missing_env_tag for test-01",
     ("missing_env_tag", "test-01") in warnings),
    ("warning unknown_type for legacy-01",
     ("unknown_type", "legacy-01") in warnings),
    ("exactly 2 warnings", len(warnings) == 2),
]

failed = 0
for label, ok in checks:
    print(("PASS" if ok else "FAIL"), "-", label)
    failed += not ok

sys.exit(1 if failed else 0)
