"""Fetch or load a read-only snapshot of Linode instances."""

import json
from dataclasses import dataclass
from pathlib import Path

from linode_api4 import LinodeClient


@dataclass(frozen=True)
class InventoryItem:
    id: int
    label: str
    region: str
    status: str
    plan: str | None


def fetch_inventory(token: str) -> list[InventoryItem]:
    """Use the SDK's paginated instance listing and keep only inventory fields."""
    client = LinodeClient(token, retry_max=2, user_agent="linode-cloud-inventory")
    return [
        InventoryItem(
            id=instance.id,
            label=instance.label,
            region=instance.region.id,
            status=instance.status,
            plan=instance.type.id if instance.type is not None else None,
        )
        for instance in client.linode.instances()
    ]


def load_inventory(path: Path) -> list[InventoryItem]:
    """Load an offline fixture or a previously exported JSON inventory."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("inventory JSON must contain an array of instances")

    inventory = []
    for index, row in enumerate(data, start=1):
        if (
            not isinstance(row, dict)
            or type(row.get("id")) is not int
            or not all(isinstance(row.get(field), str) for field in ("label", "region", "status"))
            or (row.get("plan") is not None and not isinstance(row["plan"], str))
        ):
            raise ValueError(f"instance {index} has invalid id, label, region, status, or plan")
        inventory.append(
            InventoryItem(
                id=row["id"],
                label=row["label"],
                region=row["region"],
                status=row["status"],
                plan=row.get("plan"),
            )
        )
    return inventory


def filter_inventory(
    inventory: list[InventoryItem], *, region: str | None, status: str | None
) -> list[InventoryItem]:
    """Match exact region and status values, ignoring case."""
    region = region.casefold() if region else None
    status = status.casefold() if status else None
    return sorted(
        (
            item
            for item in inventory
            if (region is None or item.region.casefold() == region)
            and (status is None or item.status.casefold() == status)
        ),
        key=lambda item: item.id,
    )
