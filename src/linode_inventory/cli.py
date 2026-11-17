"""Command-line interface for Linode inventory."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from linode_api4.errors import ApiError
from requests.exceptions import RequestException

from .inventory import InventoryItem, fetch_inventory, filter_inventory, load_inventory


def render_table(items: list[InventoryItem]) -> str:
    if not items:
        return "No instances found."
    rows = [("ID", "LABEL", "REGION", "STATUS", "PLAN")]
    rows.extend(
        (str(item.id), item.label, item.region, item.status, item.plan or "-")
        for item in items
    )
    widths = [max(map(len, column)) for column in zip(*rows)]
    return "\n".join(
        "  ".join(value.ljust(width) for value, width in zip(row, widths)).rstrip()
        for row in rows
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="linode-inventory", description="List, filter, and export Linode instances."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="Show instances from Linode or a local JSON file.")
    listing.add_argument("--region", help="Match an exact Linode region ID.")
    listing.add_argument("--status", help="Match an exact status, such as running or offline.")
    listing.add_argument("--format", choices=("table", "json"), default="table")
    listing.add_argument("--from-file", type=Path, metavar="JSON", help="Use local JSON without calling the API.")
    args = parser.parse_args(argv)

    if args.from_file is not None:
        try:
            items = load_inventory(args.from_file)
        except (OSError, ValueError) as error:
            print(f"Could not read inventory file: {error}", file=sys.stderr)
            return 1
    else:
        token = os.environ.get("LINODE_TOKEN", "").strip()
        if not token:
            print("Set LINODE_TOKEN or use --from-file for offline mode.", file=sys.stderr)
            return 2
        try:
            items = fetch_inventory(token)
        except ApiError as error:
            if error.status in (401, 403):
                print("Linode access denied. Check the token and its read-only Linodes permissions.", file=sys.stderr)
            else:
                print(f"Linode API request failed (HTTP {error.status}).", file=sys.stderr)
            return 1
        except (RequestException, RuntimeError, ValueError):
            print("Could not retrieve inventory. Check the connection or try again later.", file=sys.stderr)
            return 1

    selected = filter_inventory(items, region=args.region, status=args.status)
    if args.format == "json":
        print(json.dumps([asdict(item) for item in selected], indent=2))
    else:
        print(render_table(selected))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
