"""Dataset creation and labeling.

Turns synthetic traffic (traffic/generateur.py) into a labeled dataset
file (CSV) that downstream feature-extraction and classifier code can
load with pandas, independent of how the records were produced.
"""

from __future__ import annotations

import csv
import os
from typing import Iterable, List

from shared.traffic_schema import SCHEMA_FIELDS, TrafficRecord
from traffic.generateur import generate_dataset


def save_dataset(records: Iterable[TrafficRecord], path: str) -> None:
    """Write TrafficRecords to a CSV file using the shared schema columns."""
    os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SCHEMA_FIELDS)
        writer.writeheader()
        for record in records:
            writer.writerow(record.to_dict())


def load_dataset(path: str) -> List[TrafficRecord]:
    """Read TrafficRecords back from a CSV file written by save_dataset."""
    records: List[TrafficRecord] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(TrafficRecord.from_dict(row))
    return records


def build_default_dataset(
    output_path: str = "dataset/synthetic_dataset.csv",
    n_flows_per_category: int = 20,
    n_packets_per_flow: int = 100,
    seed: int = 42,
) -> str:
    """Generate a balanced synthetic dataset and save it to output_path."""
    records = generate_dataset(
        n_flows_per_category=n_flows_per_category,
        n_packets_per_flow=n_packets_per_flow,
        seed=seed,
    )
    save_dataset(records, output_path)
    return output_path


if __name__ == "__main__":
    path = build_default_dataset()
    reloaded = load_dataset(path)
    print(f"Saved {len(reloaded)} records to {path}")
    labels = sorted({r.label for r in reloaded})
    print(f"Labels present: {labels}")
