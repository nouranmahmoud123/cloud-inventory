"""Load servers from a JSON file or from a live AWS account."""

from __future__ import annotations

import json
from typing import List, Optional

from .errors import InventoryError
from .models import Server


def load_servers_from_json(path: str) -> List[Server]:
    """Read the JSON file and return a list of Server objects."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise InventoryError(f"File not found: {path}") from None
    except json.JSONDecodeError as e:
        raise InventoryError(f"{path} is not valid JSON ({e})") from None

    try:
        return [Server.from_dict(item) for item in data["servers"]]
    except (KeyError, TypeError) as e:
        raise InventoryError(f"Unexpected structure in {path}: problem with {e}") from None


def load_servers_from_aws(region: Optional[str] = None) -> List[Server]:
    """Read EC2 instances from a real AWS account (needs boto3 and credentials)."""
    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError:
        raise InventoryError(
            "boto3 is not installed. Run: pip install boto3"
        ) from None

    try:
        ec2 = boto3.client("ec2", region_name=region)
        servers = []
        for page in ec2.get_paginator("describe_instances").paginate():
            for reservation in page["Reservations"]:
                for inst in reservation["Instances"]:
                    tags = {t["Key"]: t["Value"] for t in inst.get("Tags", [])}
                    servers.append(
                        Server(
                            name=tags.get("Name", inst["InstanceId"]),
                            instance_type=inst["InstanceType"],
                            region=ec2.meta.region_name,
                            state=inst["State"]["Name"],
                            tags=tags,
                            instance_id=inst["InstanceId"],
                            availability_zone=inst["Placement"]["AvailabilityZone"],
                            private_ip=inst.get("PrivateIpAddress"),
                            launch_time=inst["LaunchTime"].isoformat(),
                        )
                    )
        return servers
    except (BotoCoreError, ClientError) as e:
        raise InventoryError(f"AWS error: {e}") from None
