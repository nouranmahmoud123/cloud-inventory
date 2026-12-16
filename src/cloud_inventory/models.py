"""The Server model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .pricing import HOURS_PER_MONTH, hourly_price


@dataclass
class Server:
    name: str
    instance_type: str
    region: str
    state: str
    tags: dict = field(default_factory=dict)
    instance_id: Optional[str] = None
    availability_zone: Optional[str] = None
    private_ip: Optional[str] = None
    launch_time: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Server":
        # name, type, region and state are required (KeyError if missing)
        return cls(
            name=data["name"],
            instance_type=data["type"],
            region=data["region"],
            state=data["state"],
            tags=data.get("tags") or {},
            instance_id=data.get("instance_id"),
            availability_zone=data.get("availability_zone"),
            private_ip=data.get("private_ip"),
            launch_time=data.get("launch_time"),
        )

    @property
    def env(self) -> Optional[str]:
        return self.tags.get("env") or None

    def has_env_tag(self) -> bool:
        return self.env is not None

    def monthly_cost(self) -> float:
        """Running servers cost price x 730. Anything else costs 0.

        Raises UnknownInstanceType for a running server with no known price.
        """
        if self.state != "running":
            return 0.0
        return round(hourly_price(self.instance_type) * HOURS_PER_MONTH, 2)

    def stop(self) -> None:
        self.state = "stopped"
