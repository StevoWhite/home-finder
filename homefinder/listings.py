"""Read homes from a CSV file and check every row before it is used."""

import csv
from dataclasses import fields
from pathlib import Path

from .models import Listing

WHOLE = {"beds", "sqft", "rent", "deposit", "fee", "special", "utilities", "parking_cost", "transit_minutes"}
YES_NO = {"utilities_included", "pets", "has_address", "pay_first", "owner_away"}
CHECKS = {"Confirmed", "Partly confirmed", "Not confirmed"}


def read_listings(path: Path) -> tuple[list[Listing], list[str]]:
    """Return the good rows, and one message for each row that was left out."""
    homes, problems, seen = [], [], set()
    with open(path, newline="", encoding="utf-8-sig") as file:
        for number, row in enumerate(csv.DictReader(file), start=2):
            try:
                home = parse(row)
                if home.id in seen:
                    raise ValueError(f"the id {home.id!r} is used twice")
            except (ValueError, KeyError, AttributeError) as error:
                problems.append(f"Row {number}: {error}")
                continue
            seen.add(home.id)
            homes.append(home)
    return homes, problems


def parse(row: dict) -> Listing:
    values = {}
    for name in (f.name for f in fields(Listing)):
        text = row[name].strip()
        if name in WHOLE:
            values[name] = int(text)
            if values[name] < 0:
                raise ValueError(f"{name} cannot be negative")
        elif name == "baths":
            values[name] = float(text)
        elif name in YES_NO:
            if text.lower() not in ("yes", "no"):
                raise ValueError(f"{name} must be yes or no, not {text!r}")
            values[name] = text.lower() == "yes"
        else:
            values[name] = text
    if not values["id"] or values["rent"] == 0:
        raise ValueError("an id and a rent are needed")
    if values["check"] not in CHECKS:
        raise ValueError(f"check must be one of {', '.join(sorted(CHECKS))}")
    return Listing(**values)
