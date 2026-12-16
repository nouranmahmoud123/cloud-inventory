# Mini Cloud Inventory: Documentation

**Prepared By** : Nouran Mahmoud

**Track** : CA-47

**Supervised By** : Dr. Josephine Elnahal

---
Version 1.0.0

This document explains what the project does, how to run it, and how every part of the code
works. If you received this folder and want to run it, read sections 3 and 4 first. If you want
to understand the code, read section 8.

## Table of contents

1. [Overview](#1-overview)
2. [Key concepts](#2-key-concepts)
3. [Setup](#3-setup)
4. [Quick start](#4-quick-start)
5. [Input file format](#5-input-file-format)
6. [Command line reference](#6-command-line-reference)
7. [The report (output)](#7-the-report-output)
8. [Code walkthrough](#8-code-walkthrough)
9. [Design decisions](#9-design-decisions)
10. [Error handling](#10-error-handling)
11. [Testing](#11-testing)
12. [Changing and extending the project](#12-changing-and-extending-the-project)
13. [Troubleshooting](#13-troubleshooting)
14. [Limitations and ideas](#14-limitations-and-ideas)

---

## 1. Overview

### The problem

Companies run many servers in the cloud (for example on AWS). A server costs money for every
hour it is running. When there are 10 or 100 servers, nobody knows for sure:

- how many servers are running and how many are stopped
- how much the servers cost per month
- which servers have no owner or no environment label (a "tag")
- which servers have a type that nobody has priced yet

### What this tool does

Mini Cloud Inventory reads a list of servers, checks it, estimates the monthly cost and writes a
report.

| | |
|---|---|
| **Input** | A JSON file with a list of servers (or a live AWS account) |
| **Processing** | Counts servers, estimates the monthly cost, finds problems |
| **Output** | A report file (JSON, and optionally YAML, Markdown or HTML) and a short summary in the terminal |

### Features

- Reads servers from a JSON file or from AWS EC2
- Counts servers by state (running or stopped) and by region
- Estimates the monthly cost, in total and by environment and by region
- Never crashes on an unknown instance type: it skips it and reports a warning
- Finds servers that have no `env` tag
- Lists stopped servers and the most expensive running server (savings section)
- Simulates stopping all untagged servers and shows the new cost
- Shows a clear error message (not a traceback) for a missing file or invalid JSON
- Writes reports as JSON, YAML, Markdown and HTML
- Has 26 automated tests
- The core tool needs no extra libraries (only the Python standard library)

### Project folder

![Figure 1: Project folder](images/01-project-folder.png)

```
mini-cloud-inventory/
├── README.md                    short introduction
├── pyproject.toml               project settings and the cloud-inventory command
├── docs/
│   ├── DOCUMENTATION.md         this document
│   └── images/                  screenshots used in this document
├── examples/
│   └── servers.json             the sample input data (10 servers)
├── scripts/
│   └── check_report.py          checks report.json against the expected result
├── src/cloud_inventory/         the source code (section 8)
│   ├── errors.py
│   ├── pricing.py
│   ├── models.py
│   ├── loader.py
│   ├── analyzer.py
│   ├── reporters.py
│   └── cli.py
└── tests/                       automated tests (section 11)
```

---

## 2. Key concepts

You need these words to understand the project.

| Term | Meaning |
|---|---|
| **Server** (instance) | A virtual computer that you rent from a cloud provider. |
| **Instance type** | The size of the server, for example `t3.small` or `m5.large`. The type decides the price. |
| **Region** | The place where the server runs, for example `us-east-1`. |
| **State** | `running` means the server is on and costs money. `stopped` means it is off and costs nothing for compute. |
| **Tag** | A label attached to a server, like a sticker with a key and a value. Example: `env = prod`. |
| **`env` tag** | The tag that says which environment the server belongs to: `prod`, `staging`, `dev`. A server without it is called "untagged". |
| **Hourly price** | What a running server costs for one hour. |
| **730 hours** | The average number of hours in a month: 24 hours x 365 days / 12 months. |
| **Monthly cost** | `hourly price x 730` for a running server. `0` for a stopped server. |
| **Unknown instance type** | A type that is not in the price table, so its cost cannot be estimated. |
| **Warning** | A problem the tool found in the data. The tool continues and lists it. |
| **Report** | The result file the tool writes (counts, costs, warnings). |

Example of the cost rule:

```
web-01 is a running t3.small. Its price is 0.0208 USD per hour.
0.0208 x 730 = 15.184  ->  rounded to 15.18 USD per month
```

---

## 3. Setup

### Requirements

- Python 3.9 or newer. Check with `python --version`.
- No internet connection is needed to run the tool on the sample file.

### Steps (Windows PowerShell)

Open a terminal inside the project folder (the folder that contains `pyproject.toml`).

```powershell
python -m venv venv
venv\Scripts\activate
pip install -e .
```

### Steps (Linux or macOS)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

What each command does:

| Command | What it does |
|---|---|
| `python -m venv venv` | Creates a private Python environment in a folder named `venv`. Done once. |
| `venv\Scripts\activate` | Turns the environment on. You must do this every time you open a new terminal. `(venv)` appears at the start of the line. |
| `pip install -e .` | Installs the project into the environment and creates the `cloud-inventory` command. The `-e` means "editable": changes you make to the code take effect immediately. Done once. |

![Figure 2: Setup finished](images/2.png)

### Verify the installation

```powershell
cloud-inventory --version
```

Expected output: `cloud-inventory 1.0.0`

### Optional extras

| Command | Installs | Needed for |
|---|---|---|
| `pip install pyyaml` | PyYAML | the `yaml` report format |
| `pip install boto3` | boto3 | reading from AWS (`--source aws`) |
| `pip install -e ".[dev]"` | pytest, ruff, pyyaml, boto3, moto | running the tests |

---

## 4. Quick start

Every time you open a new terminal, activate the environment first (`venv\Scripts\activate`),
then run:

```powershell
cloud-inventory examples/servers.json
```

Expected output:

```
Servers: 10  States: {'running': 7, 'stopped': 3}
Estimated monthly cost: $153.58
Warning (missing_env_tag): test-01
Warning (unknown_type): legacy-01
Report written to .\report.json
```

![Figure 3: First run](images/3.png)

How to read each line:

| Line | Meaning |
|---|---|
| `Servers: 10  States: {...}` | The file has 10 servers. 7 are running and 3 are stopped. |
| `Estimated monthly cost: $153.58` | The total monthly cost of the running servers whose type has a price. |
| `Warning (missing_env_tag): test-01` | The server `test-01` has no `env` tag. |
| `Warning (unknown_type): legacy-01` | The server `legacy-01` has a type (`t2.nano`) that is not in the price table. It is skipped in the total. |
| `Report written to .\report.json` | The report file was created in the current folder. |

Open the report file `report.json` to see all the details (section 7):

![Figure 4: report.json](images/4.png)

For a nicer report, create the HTML version and open it in the browser:

```powershell
cloud-inventory examples/servers.json -f html
start report.html
```

On Linux use `xdg-open report.html` and on macOS use `open report.html`.

![Figure 5: HTML report](images/5.png)
![Figure 5: HTML report](images/5.1.png)
> **Important:** a report file is a snapshot. It is created when you run the tool. If you change
> the prices or the data, run the tool again to create a new report. The old file does not update
> by itself.

---

## 5. Input file format

The input is a JSON file. See `examples/servers.json`.

![Figure 6: The input file](images/6.png)

The file is one object with a key named `servers`. Its value is a list. Each item is one server:

```json
{
  "servers": [
    {
      "name": "web-01",
      "instance_id": "i-c6bbc9fd715fe76ca",
      "type": "t3.small",
      "region": "us-east-1",
      "availability_zone": "us-east-1a",
      "state": "running",
      "private_ip": "10.0.1.14",
      "launch_time": "2026-01-12T08:15:42+00:00",
      "tags": { "env": "prod", "owner": "web-team", "Name": "web-01" }
    }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | Human name of the server |
| `type` | yes | Instance type. Decides the price |
| `region` | yes | Where the server runs |
| `state` | yes | `running` or `stopped` |
| `tags` | no | Dictionary of labels. The tool uses `env` and `owner` |
| `instance_id`, `availability_zone`, `private_ip`, `launch_time` | no | Stored on the server object but not used in the calculations |

The two deliberate problems in the sample data:

| Server | Problem |
|---|---|
| `test-01` | Its `tags` have no `env` key |
| `legacy-01` | Its type `t2.nano` is not in the price table |

---

## 6. Command line reference

```
cloud-inventory [input] [options]
```

| Option | Default | Meaning |
|---|---|---|
| `input` | `servers.json` | Path of the input JSON file |
| `--source json` or `aws` | `json` | Read from a JSON file or from a live AWS account |
| `--region NAME` | AWS default | AWS region to read (only with `--source aws`) |
| `-f`, `--format` | `json` | One or more formats: `json`, `yaml`, `md`, `html`. JSON is always written |
| `-o`, `--output-dir` | see below | Folder where the report files are written |
| `--stop-untagged` | off | Simulate stopping servers without an `env` tag and show the new cost |
| `--fail-on-warnings` | off | Exit with code 2 if there is at least one warning |
| `--version` | | Show the version |
| `-h`, `--help` | | Show help |

### Where the report is written

The tool chooses the output folder in this order:

1. the `--output-dir` option
2. the environment variable `OUTPUT_DIR`
3. the current folder

PowerShell: `$env:OUTPUT_DIR = "out"`. Linux and macOS: `export OUTPUT_DIR=out`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | Error (for example the file is missing). A message starting with `Error:` is shown |
| 2 | Success but there are warnings, and `--fail-on-warnings` was used |

### Command cheat sheet

```powershell
cloud-inventory examples/servers.json                              # basic run
cloud-inventory examples/servers.json -f html                      # add an HTML report
cloud-inventory examples/servers.json -f md html yaml -o out       # all formats in the folder out
cloud-inventory examples/servers.json --stop-untagged             # what if we stop untagged servers
cloud-inventory examples/servers.json --fail-on-warnings          # exit code 2 if warnings
cloud-inventory --source aws --region us-east-1                    # read from a real AWS account
python -m cloud_inventory examples/servers.json                    # same as cloud-inventory
```

### Example: all formats

![Figure 7: All report formats](images/7.png)

### Example: stop untagged servers (simulation)

```
Servers: 10  States: {'running': 7, 'stopped': 3}
Estimated monthly cost: $153.58
Warning (missing_env_tag): test-01
Warning (unknown_type): legacy-01
Stopped untagged servers: test-01
New monthly cost: $123.21 (saved $30.37)
Report written to .\report.json
```

![Figure 8: Stop untagged simulation](images/8.png)

This is a **simulation**. The tool changes the server objects in the computer's memory only.
Nothing is changed in the input file or in AWS.

---

## 7. The report (output)

The report is a dictionary. `report.json` contains it exactly. The other formats show the same
data.

| Key | Type | Meaning |
|---|---|---|
| `generated_at` | text | When the report was created (UTC) |
| `total_servers` | number | Number of servers |
| `by_state` | dictionary | Count per state, for example `{"running": 7, "stopped": 3}` |
| `by_region` | dictionary | Count per region |
| `monthly_cost` | number | Estimated total monthly cost in USD |
| `cost_by_env` | dictionary | Monthly cost per environment. Servers without a tag are grouped as `untagged` |
| `cost_by_region` | dictionary | Monthly cost per region |
| `warnings` | list | Problems found (see below) |
| `savings` | dictionary | `stopped_servers` and `most_expensive_running` |
| `servers` | list | One entry per server with its name, type, region, state, env, owner and monthly cost |
| `stop_untagged` | dictionary | Only with `--stop-untagged`: the servers stopped, the new cost and the money saved |

Warning types:

| `type` | Extra keys | Meaning |
|---|---|---|
| `missing_env_tag` | `server` | The server has no `env` tag |
| `unknown_type` | `server`, `instance_type` | The server is running and its type has no price |

Excerpt of `report.json` for the sample data:

```json
{
  "total_servers": 10,
  "by_state": { "running": 7, "stopped": 3 },
  "by_region": { "us-east-1": 4, "eu-west-1": 3, "us-west-2": 3 },
  "monthly_cost": 153.58,
  "cost_by_env": { "prod": 108.03, "untagged": 30.37, "staging": 15.18, "dev": 0.0 },
  "warnings": [
    { "type": "missing_env_tag", "server": "test-01" },
    { "type": "unknown_type", "server": "legacy-01", "instance_type": "t2.nano" }
  ],
  "savings": {
    "stopped_servers": ["dev-01", "dev-02", "batch-01"],
    "most_expensive_running": { "name": "db-01", "monthly_cost": 70.08 }
  }
}
```

Report formats:

| Format | File | Best for |
|---|---|---|
| `json` | `report.json` | Programs and tests. Always written |
| `yaml` | `report.yaml` | Configuration style tools. Needs PyYAML |
| `md` | `report.md` | Reading in a text editor or pasting in documents |
| `html` | `report.html` | Reading in a browser (summary cards, cost bars, tables) |

---

## 8. Code walkthrough

### How the pieces fit

The code has three stages. Each stage lives in its own file(s), so a change in one stage does not
break the others.

```
  READ                      ANALYZE                      WRITE
  ----                      -------                      -----
  servers.json  --+
                  +-->  loader.py  -->  list of Server  -->  analyzer.py  -->  report         -->  reporters.py  -->  report.json
  AWS EC2       --+                    objects                                 dictionary                              report.html ...
                                            ^                      ^
                                       models.py             pricing.py
                                       (Server)              (prices)

  cli.py connects everything: it reads the command line, calls the stages in order and prints the summary.
```

What each file does and does not do:

| File | Job | Reads from | Writes to | Never does |
|---|---|---|---|---|
| `errors.py` | Defines the custom errors | nothing | nothing | anything else |
| `pricing.py` | Price table and the 730 constant | nothing | nothing | read files, add up costs |
| `models.py` | The `Server` class and the cost rule of one server | nothing outside the object | nothing | read files, talk to AWS |
| `loader.py` | Gets the data and builds `Server` objects | a JSON file or AWS EC2 | nothing | calculate costs, write reports |
| `analyzer.py` | Counts, adds up costs, finds warnings | `Server` objects in memory | nothing | read or write files |
| `reporters.py` | Turns the report into files | the report dictionary | report files in the output folder | calculate numbers |
| `cli.py` | Connects everything | command line options and the `OUTPUT_DIR` variable | the terminal | business logic |

The examples below use the Python console. To open it, activate the environment, stay in the
project folder and run `python`. Type `exit()` to leave.

---

### 8.1 `errors.py` and `pricing.py`

#### `errors.py`

Defines two custom errors.

| Error | When it is raised | Who handles it |
|---|---|---|
| `InventoryError` | A problem the user should see as a clear message: missing file, invalid JSON, AWS problem, cannot write the report | `cli.py` prints `Error: ...` and exits with code 1 |
| `UnknownInstanceType` | An instance type has no price | `analyzer.py` catches it and records a warning |

**Why:** custom errors let the code tell the difference between "expected problem with a clear
message" and "unexpected bug". Only expected problems are turned into friendly messages.

#### `pricing.py`

![Figure 9: pricing.py](images/9.png)

Contains two constants and one function.

- `HOURS_PER_MONTH = 730`
- `PRICES`: a dictionary with the price per hour (USD, on-demand Linux, us-east-1) of each known
  instance type.

| Type | Price per hour | Monthly cost (x 730, rounded) |
|---|---|---|
| `t3.micro` | 0.0104 | 7.59 |
| `t3.small` | 0.0208 | 15.18 |
| `t3.medium` | 0.0416 | 30.37 |
| `t3.large` | 0.0832 | 60.74 |
| `m5.large` | 0.096 | 70.08 |
| `m5.xlarge` | 0.192 | 140.16 |
| `c5.large` | 0.085 | 62.05 |

##### `hourly_price(instance_type)`

| | |
|---|---|
| **Input** | The instance type as text, for example `"t3.small"` |
| **Output** | The price per hour as a number |
| **Raises** | `UnknownInstanceType` if the type is not in `PRICES` |
| **Reads from** | the `PRICES` dictionary in memory |

**Why it exists:** the prices change often and are separate from the logic. To update a price
you edit one line in `PRICES` and nothing else. Raising a dedicated error (instead of returning
a guess) forces the caller to decide what to do with an unknown type.

**Try it yourself:**

```python
>>> from cloud_inventory.pricing import hourly_price
>>> hourly_price("m5.large")
0.096
>>> hourly_price("t2.nano")
cloud_inventory.errors.UnknownInstanceType: t2.nano
```

![Figure 10: Try pricing](images/10.png)

---

### 8.2 `models.py`

![Figure 11: models.py](images/11.png)
![Figure 11: models.py](images/11.1.png)
Defines the class `Server`. Every server in the input becomes one `Server` object.

**Why a class and not a dictionary?** With a class every server has the same fields, the code
is easier to read (`server.state` instead of `server["state"]`), and the rules about one server
(its cost, its tag) live next to its data.

`Server` is a Python `dataclass`. The `@dataclass` line makes Python write the `__init__`
function automatically.

| Field | Type | Default |
|---|---|---|
| `name` | text | required |
| `instance_type` | text | required |
| `region` | text | required |
| `state` | text | required |
| `tags` | dictionary | empty dictionary |
| `instance_id`, `availability_zone`, `private_ip`, `launch_time` | text | `None` |

Note: the JSON key is `type` but the field is `instance_type`, because `type` is a built-in name
in Python.

##### `Server.from_dict(data)`

| | |
|---|---|
| **Input** | One dictionary (one server entry from the JSON file) |
| **Output** | A `Server` object |
| **Raises** | `KeyError` if `name`, `type`, `region` or `state` is missing |
| **Reads from** | only the dictionary it receives |

**Why it exists:** it is the single place that converts raw data into a `Server`. `loader.py`
catches the `KeyError` and turns it into a clear message.

##### `Server.env` (property)

| | |
|---|---|
| **Input** | none (uses the object's own tags) |
| **Output** | The value of the `env` tag, or `None` if it is missing or empty |

##### `Server.has_env_tag()`

| | |
|---|---|
| **Input** | none |
| **Output** | `True` if the server has a non-empty `env` tag, otherwise `False` |

**Why it exists:** it is the check behind the `missing_env_tag` warning. An empty `env` counts
as missing.

##### `Server.monthly_cost()`

| | |
|---|---|
| **Input** | none (uses the object's own state and type) |
| **Output** | The monthly cost in USD, rounded to 2 decimals |
| **Raises** | `UnknownInstanceType` if the server is running and its type has no price |

The rule, step by step:

1. If the state is not `running`, return `0.0`. The price is not even looked up.
2. Otherwise ask `hourly_price()` for the price of the type.
3. Multiply by 730 and round to 2 decimals.

**Why it exists:** this is the main business rule of the project, kept in one place and covered
by tests.

##### `Server.stop()`

| | |
|---|---|
| **Input** | none |
| **Output** | nothing |
| **Effect** | Sets the state to `stopped` in memory |

**Why it exists:** it makes the `--stop-untagged` simulation possible. After `stop()`,
`monthly_cost()` returns 0. It never changes the input file or AWS.

**Try it yourself:**

```python
>>> from cloud_inventory.models import Server
>>> s = Server("web-01", "t3.small", "us-east-1", "running", {"env": "prod"})
>>> s.monthly_cost()
15.18
>>> s.has_env_tag()
True
>>> s.stop()
>>> s.state
'stopped'
>>> s.monthly_cost()
0.0
```

![Figure 12: Try models](images/12.png)

---

### 8.3 `loader.py`

![Figure 13: loader.py](images/13.png)

This is the only file that reads data from outside the program. It returns a list of `Server`
objects, whatever the source is. It does not calculate costs and does not write reports.

##### `load_servers_from_json(path)`

| | |
|---|---|
| **Input** | The path of the JSON file, for example `"examples/servers.json"` |
| **Output** | A list of `Server` objects |
| **Raises** | `InventoryError` with a clear message (see below) |
| **Reads from** | the JSON file |

Steps:

1. Open the file and parse the JSON.
2. For every item in `data["servers"]`, call `Server.from_dict`.
3. Return the list.

Errors it turns into a clear message:

| Situation | Message |
|---|---|
| File does not exist | `File not found: <path>` |
| File is not valid JSON | `<path> is not valid JSON (<details>)` |
| JSON is valid but the structure is wrong (no `servers` key, or a server misses a required field) | `Unexpected structure in <path>: problem with '<field>'` |

**Why it exists:** a user who gives a wrong file name should read one clear sentence, not 20
lines of traceback.

##### `load_servers_from_aws(region=None)`

| | |
|---|---|
| **Input** | The AWS region name, or nothing to use the default region of your AWS configuration |
| **Output** | A list of `Server` objects, the same type as the JSON loader returns |
| **Raises** | `InventoryError` if boto3 is not installed or AWS returns an error (for example no credentials) |
| **Reads from** | the AWS EC2 API (`describe_instances`) |

Steps:

1. Import `boto3`. If it is missing, raise `InventoryError` with the install command.
2. Ask EC2 for all instances. The paginator handles accounts with many instances.
3. For each instance convert the AWS tag list into a dictionary of tags.
4. Use the `Name` tag as the server name, or the instance ID if there is no `Name` tag.
5. Build a `Server` object from the instance data.

**Why it exists:** the same tool can work on real data. Nothing else in the code had to change,
because the rest of the code only sees `Server` objects. The function is **read only**: it needs
only the `ec2:DescribeInstances` permission and never changes anything in AWS.

**Try it yourself:**

```python
>>> from cloud_inventory.loader import load_servers_from_json
>>> servers = load_servers_from_json("examples/servers.json")
>>> len(servers)
10
>>> servers[0].name
'web-01'
>>> load_servers_from_json("nofile.json")
cloud_inventory.errors.InventoryError: File not found: nofile.json
```

![Figure 14: Try loader](images/14.png)

---

### 8.4 `analyzer.py`

![Figure 15: analyzer.py](images/15.png)
![Figure 15: analyzer.py](images/15.1.png)
This is the "brain". It receives a list of `Server` objects and returns the report dictionary.
It does not read or write files.

##### `server_cost(server)`

| | |
|---|---|
| **Input** | One `Server` |
| **Output** | Its monthly cost, or `None` if the type has no price |

**Why it exists:** it wraps `monthly_cost()` and turns the `UnknownInstanceType` error into
`None`. Other functions can then use a simple `if cost is None` check.

##### `estimate_cost(servers)`

| | |
|---|---|
| **Input** | A list of `Server` objects |
| **Output** | Two things: the total monthly cost, and the list of servers skipped because of an unknown type |

**Why it exists:** one unknown server must not stop the whole report. The server is left out of
the total and returned, so it can be listed as a warning.

##### `cost_by(servers, key)`

| | |
|---|---|
| **Input** | A list of servers and a function that gives the group of a server (for example its `env`) |
| **Output** | A dictionary `{group: cost}`, sorted from the most expensive group to the cheapest |

**Why it exists:** a total alone does not say who is spending the money. It is used for
`cost_by_env` and `cost_by_region`. Servers with no `env` are grouped as `untagged`.

##### `build_savings(servers)`

| | |
|---|---|
| **Input** | A list of servers |
| **Output** | A dictionary with `stopped_servers` (names) and `most_expensive_running` (name and cost) |

**Why it exists:** it points to places where money can be saved: stopped servers that could be
deleted and the biggest running cost.

##### `build_report(servers, stop_untagged=False)`

| | |
|---|---|
| **Input** | A list of servers and the `stop_untagged` option |
| **Output** | The report dictionary (section 7) |

Steps:

1. Estimate the total cost.
2. Build the warnings: first all `missing_env_tag`, then all `unknown_type`.
3. Count servers by state and by region.
4. Add `cost_by_env`, `cost_by_region`, `savings` and the list of servers.
5. If `stop_untagged` is on: stop the untagged servers in memory, estimate the cost again and add
   a `stop_untagged` section. The main numbers (`monthly_cost`, warnings, ...) always describe
   the real situation **before** the simulation.

**Try it yourself:**

```python
>>> from cloud_inventory.loader import load_servers_from_json
>>> from cloud_inventory.analyzer import estimate_cost, cost_by, build_savings
>>> servers = load_servers_from_json("examples/servers.json")
>>> total, unknown = estimate_cost(servers)
>>> total
153.58
>>> [s.name for s in unknown]
['legacy-01']
>>> cost_by(servers, lambda s: s.env or "untagged")
{'prod': 108.03, 'untagged': 30.37, 'staging': 15.18, 'dev': 0.0}
>>> build_savings(servers)
{'stopped_servers': ['dev-01', 'dev-02', 'batch-01'], 'most_expensive_running': {'name': 'db-01', 'monthly_cost': 70.08}}
```

![Figure 16: Try analyzer](images/16.png)

---

### 8.5 `reporters.py`

![Figure 17: reporters.py](images/17.png)

Turns the report dictionary into files. It does not calculate any number. It only formats.

| Function | Input | Output |
|---|---|---|
| `render_json(report)` | report dictionary | JSON text |
| `render_yaml(report)` | report dictionary | YAML text. Raises `InventoryError` if PyYAML is not installed |
| `render_markdown(report)` | report dictionary | Markdown text with tables |
| `render_html(report)` | report dictionary | A complete HTML page. All values are escaped so special characters cannot break the page |

##### `write_reports(report, output_dir, formats)`

| | |
|---|---|
| **Input** | The report, the output folder and a list of formats |
| **Output** | The list of file paths that were written |
| **Writes to** | `report.json`, `report.yaml`, `report.md`, `report.html` in the output folder |
| **Raises** | `InventoryError` if the folder or file cannot be written |

Steps:

1. Create the output folder if it does not exist.
2. Write `json` first, always, then the other requested formats (no duplicates).
3. Return the list of paths so `cli.py` can print them.

**Why it exists:** one function decides which files are written. To add a new format you write
a `render_...` function and add it to the `RENDERERS` table.

---

### 8.6 `cli.py`

![Figure 18: cli.py](images/18.png)

The "command line interface". It connects all the parts and talks to the user.

##### `build_parser()`

| | |
|---|---|
| **Input** | none |
| **Output** | An `argparse` parser that knows all the options of section 6 |

##### `print_summary(report, paths)`

| | |
|---|---|
| **Input** | The report and the list of written file paths |
| **Output** | nothing (it prints) |

It prints the summary lines, the warnings, the stop-untagged result if present, and one
`Report written to ...` line per file.

##### `main(argv=None)`

| | |
|---|---|
| **Input** | The command line options |
| **Output** | The exit code: 0, 1 or 2 |

Steps:

1. Read the command line options.
2. Load the servers (`loader.py`), from JSON or AWS.
3. Build the report (`analyzer.py`).
4. Choose the output folder: `--output-dir`, then `OUTPUT_DIR`, then the current folder.
5. Write the report files (`reporters.py`).
6. If any of steps 2 to 5 raised an `InventoryError`: print `Error: <message>` and return 1.
7. Print the summary.
8. Return 2 if there are warnings and `--fail-on-warnings` was used. Otherwise return 0.

**Why it exists:** `main` contains no business rules. It only calls the other parts in the right
order. That is why the other parts can be tested without a terminal.

Example of an error shown to the user:

```
Error: File not found: nofile.json
```

![Figure 19: Clear error message](images/19.png)

---

## 9. Design decisions

| Decision | Reason |
|---|---|
| **Separate read, analyze and write** | Each part can be tested alone and replaced. The AWS source was added without touching the analyzer. |
| **730 hours per month** | The average month has 24 x 365 / 12 = 730 hours. This is the usual convention for cloud cost estimates. |
| **Round each server, then add** | Each server's cost is rounded to cents, like a line on a bill, and then the rounded costs are added. For the sample data the exact sum is 153.592 (which would show 153.59). Adding the rounded costs gives the expected 153.58. |
| **Skip unknown types instead of failing** | One unknown server should not stop a report about 100 servers. It is listed as a warning so someone can fix it. |
| **Custom errors** | Expected problems become short clear messages. Real bugs still show a traceback. |
| **Stopped servers cost 0** | Cloud providers do not charge compute for a stopped server. (Attached disks still cost money. See limitations.) |
| **`--stop-untagged` is a simulation** | The tool only reads data. It never changes a real server. |
| **AWS access is read only** | It needs only `ec2:DescribeInstances`, so it is safe to try on a real account. |
| **No required libraries** | The core tool uses only the Python standard library. YAML and AWS support are optional extras. |
| **Prices in one table** | Prices change. Changing them means editing one dictionary. |

---

## 10. Error handling

| Situation | What the user sees | Exit code |
|---|---|---|
| Input file does not exist | `Error: File not found: <path>` | 1 |
| Input file is not valid JSON | `Error: <path> is not valid JSON (<details>)` | 1 |
| JSON has the wrong structure | `Error: Unexpected structure in <path>: problem with '<field>'` | 1 |
| YAML requested but PyYAML is missing | `Error: PyYAML is not installed. Run: pip install pyyaml` | 1 |
| `--source aws` but boto3 is missing | `Error: boto3 is not installed. Run: pip install boto3` | 1 |
| AWS rejects the request (for example no credentials) | `Error: AWS error: <details>` | 1 |
| Output folder cannot be written | `Error: Cannot write report to <folder>: <details>` | 1 |
| A running server has an unknown type | The server is skipped in the total and shown as `Warning (unknown_type)` | 0 |
| A server has no `env` tag | `Warning (missing_env_tag)` | 0 |
| Warnings and `--fail-on-warnings` | Normal output | 2 |

---

## 11. Testing

Install the test tools once, then run `pytest`:

```powershell
pip install -e ".[dev]"
pytest
```

Expected result: `26 passed`.

![Figure 20: Tests](images/20.png)

| Test file | Tests | What it checks |
|---|---|---|
| `tests/test_models.py` | 7 | Cost of a running server (15.18), a stopped server (0), unknown type raises an error, stopped server with unknown type does not raise, env tag check, `stop()`, missing required field |
| `tests/test_loader.py` | 5 | Loading the sample file, missing file, invalid JSON, wrong structure, reading EC2 instances (using a fake AWS called moto, so no real account is needed) |
| `tests/test_analyzer.py` | 6 | Expected counts and cost (153.58), warnings, unknown type skipped, cost breakdowns add up to the total, savings section, stop-untagged simulation |
| `tests/test_cli.py` | 6 | Summary lines, output folder from `OUTPUT_DIR`, all formats, error exit code 1, `--fail-on-warnings` exit code 2, new cost after `--stop-untagged` |
| `tests/test_reporters.py` | 2 | Markdown content, HTML escaping of special characters |

### Report check script

`scripts/check_report.py` checks the generated `report.json` against the expected result for
the sample data (10 servers, 7 running, 3 stopped, cost 153.58, the two warnings).

```powershell
cloud-inventory examples/servers.json
python scripts/check_report.py
```

Expected: seven lines starting with `PASS`.

![Figure 21: Report check](images/21.png)

If you wrote the report to another folder, tell the script where it is:
`$env:OUTPUT_DIR = "out"` then run it again.

---

## 12. Changing and extending the project

| I want to... | What to do |
|---|---|
| Change a price | Edit the number in `PRICES` in `pricing.py`, then run the tool again to get a new report. Some tests and `check_report.py` expect the sample numbers, so update them too. |
| Add a new instance type | Add a line to `PRICES`. For example adding `"t2.nano": 0.0058` removes the `legacy-01` warning. |
| Use another input file | `cloud-inventory my-file.json`. It must follow section 5. |
| Add a new report format | Write `render_xxx(report)` in `reporters.py` and add it to `RENDERERS`. The command line option accepts it automatically. |
| Add a new warning rule | Add it to the `warnings` list in `build_report` in `analyzer.py`, and a test in `tests/test_analyzer.py`. |
| Read from AWS | `pip install boto3`, set up AWS credentials, then `cloud-inventory --source aws --region us-east-1`. |

Code changes take effect immediately because the project was installed with `pip install -e .`.

---

## 13. Troubleshooting

| Problem | Cause | Solution |
|---|---|---|
| `cloud-inventory` is not recognized | The environment is not active, or the project is not installed in it | Run `venv\Scripts\activate`, then `pip install -e .` once. Or use `python -m cloud_inventory ...` |
| `venv\Scripts\activate` is blocked on Windows | PowerShell execution policy | Run `Set-ExecutionPolicy -Scope Process Bypass` then activate again |
| `Error: File not found` | Wrong path or you are in the wrong folder | Run the command from the project folder and check the file name |
| `Error: PyYAML is not installed` | The YAML format needs an extra library | `pip install pyyaml` |
| `Error: boto3 is not installed` | AWS mode needs an extra library | `pip install boto3` |
| `AWS error: Unable to locate credentials` | No AWS credentials are configured | Configure credentials (for example with `aws configure`) |
| The HTML report shows old numbers | A report is a snapshot | Run the tool again, then refresh the browser page |
| Tests fail after changing prices | The tests expect the sample numbers | Update the expected numbers in the tests |
| `ModuleNotFoundError: cloud_inventory` in the Python console | The environment is not active or the project is not installed | Activate the environment and run `pip install -e .` |
| The green Run button in VS Code fails | The files are part of a package and cannot be run alone | Run the project from the terminal with the commands of this document |

---

## 14. Limitations and ideas

### Limitations

- Prices are fixed on-demand Linux prices for `us-east-1`. Real prices differ by region and
  change over time. The result is an estimate, not a bill.
- Only compute cost is estimated. Disks, network traffic, load balancers and databases are not
  included. A stopped server still pays for its disks in real life.
- Only EC2 instances are supported for AWS, one region per run.
- A stopped server with an unknown type does not produce a warning, because it costs nothing.
- Reports are snapshots: they are not updated automatically.

### Ideas for the next version

- Read prices from the AWS Price List API instead of a fixed table
- Include disks (EBS) and other services
- Warn about servers that were stopped for a long time
- Scan several regions in one run
- Run the tests automatically on every change (continuous integration)
- Package the tool as a container image
