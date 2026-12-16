# Mini Cloud Inventory

A small command line tool that reads a list of cloud servers, checks it, estimates the monthly
cost and writes a report. It works on a JSON file or on a live AWS account.

**Full documentation:** [docs/DOCUMENTATION.md](docs/DOCUMENTATION.md) explains how to run the
project and how every part of the code works.
##
**Prepared By:** Nouran Mahmoud

**Track:** CA-47

**Supervised By:** Dr. Josephine Elnahal
##
## What it does

- Loads servers from `servers.json` (or from AWS EC2 with `--source aws`)
- Shows a clear message, not a traceback, for a missing file or invalid JSON
- Counts servers by state and by region
- Estimates the monthly cost: running servers cost `price per hour x 730`, stopped servers cost 0
- Skips an unknown instance type in the total and lists it in the warnings
- Finds servers without an `env` tag
- Shows cost by environment and by region, and a savings section
- Writes the report as JSON (always), and optionally YAML, Markdown or HTML

## How it works

```mermaid
flowchart LR
    A[servers.json] --> L[loader]
    B[AWS EC2 API] --> L
    L -->|Server objects| N[analyzer]
    P[pricing table] --> N
    N -->|report dict| R[reporters]
    R --> J[report.json / report.html / report.md / report.yaml]
    R --> T[terminal summary + warnings]
```

## Setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -e .
```

On Linux or macOS activate with `source venv/bin/activate`.

## Run

```powershell
cloud-inventory examples/servers.json
```

Expected output for the provided data:

```
Servers: 10  States: {'running': 7, 'stopped': 3}
Estimated monthly cost: $153.58
Warning (missing_env_tag): test-01
Warning (unknown_type): legacy-01
Report written to .\report.json
```

More options:

```powershell
# all report formats in a folder (YAML needs: pip install pyyaml)
cloud-inventory examples/servers.json -f md html yaml -o out

# the output folder can also come from an environment variable
$env:OUTPUT_DIR = "out"

# what if we stop every server without an env tag?
cloud-inventory examples/servers.json --stop-untagged

# exit code 2 if there are warnings
cloud-inventory examples/servers.json --fail-on-warnings

# live AWS account (needs: pip install boto3, and AWS credentials)
cloud-inventory --source aws --region us-east-1
```

AWS mode is read only (it needs only `ec2:DescribeInstances`).
`--stop-untagged` is a simulation and never changes anything in AWS.

## Important: reports are snapshots

A report file (like `report.html`) is created when you run the tool.

<img width="1830" height="1023" alt="image" src="https://github.com/user-attachments/assets/603f4370-482e-4715-9e15-079ac206a689" />

## Tests

```powershell
pip install -e ".[dev]"
pytest
python scripts/check_report.py
```

## Project structure

```
src/cloud_inventory/
    models.py      Server class and the cost rule
    pricing.py     price table and the 730 hours constant
    loader.py      JSON and AWS loaders
    analyzer.py    counts, costs, warnings, savings
    reporters.py   JSON / YAML / Markdown / HTML output
    cli.py         command line
tests/             pytest tests
scripts/           check_report.py
examples/          sample servers.json
docs/              DOCUMENTATION.md and its screenshots
```

## Design decisions

- **730 hours per month**: the average month is 24 x 365 / 12 hours.
- **Round each server, then sum**: gives the expected $153.58 for the example data.
- **Skip unknown types instead of failing**: one unknown server should not block the report.
- **Separate loading, analysis and output**: each part can be tested and changed alone.

## Ideas for the next version
- Read prices from the AWS Price List API instead of a fixed table
- Include disks (EBS) and other services
- Warn about servers that were stopped for a long time
- Scan several regions in one run
- Run the tests automatically on every change (continuous integration)
- Package the tool as a container image
