"""Synthetic traffic generation.

Generates fake-but-realistic packet sequences for a handful of traffic
categories (video, voip, browsing, file_transfer), so the rest of the AI
pipeline (dataset.py, classifieur.py, ...) can be built and tested before
any real VPN metadata exists.

Each category uses a simple statistical model (lognormal packet sizes,
exponential inter-arrival times) with parameters loosely shaped like real
traffic for that category. These are deliberately simple placeholders,
not a validated traffic model, and should be documented as such in any
report that uses them.
"""

from __future__ import annotations

import random
import uuid
from typing import List

from shared.traffic_schema import Direction, TrafficRecord

# Per-category generation parameters.
# size_mean/size_sigma parametrize a lognormal distribution (bytes).
# iat_mean parametrizes an exponential inter-arrival time (seconds).
# outbound_ratio is the fraction of packets that are outbound.
CATEGORY_PARAMS = {
    "video": {"size_mean": 7.1, "size_sigma": 0.3, "iat_mean": 0.01, "outbound_ratio": 0.05},
    "voip": {"size_mean": 5.0, "size_sigma": 0.15, "iat_mean": 0.02, "outbound_ratio": 0.5},
    "browsing": {"size_mean": 6.2, "size_sigma": 0.6, "iat_mean": 0.08, "outbound_ratio": 0.3},
    "file_transfer": {"size_mean": 7.3, "size_sigma": 0.2, "iat_mean": 0.005, "outbound_ratio": 0.1},
}

MIN_PACKET_SIZE = 40
MAX_PACKET_SIZE = 1500


def _clamp_size(size: float) -> int:
    return max(MIN_PACKET_SIZE, min(MAX_PACKET_SIZE, int(round(size))))


def generate_flow(
    category: str,
    n_packets: int = 100,
    start_time: float = 0.0,
    flow_id: str | None = None,
    rng: random.Random | None = None,
) -> List[TrafficRecord]:
    """Generate one synthetic flow of n_packets for the given category.

    Parameters
    ----------
    category : str
        One of CATEGORY_PARAMS keys.
    n_packets : int
        Number of packets to generate in this flow.
    start_time : float
        Timestamp (seconds) of the first packet.
    flow_id : str, optional
        Flow identifier; a random UUID is used if not provided.
    rng : random.Random, optional
        Random source, for reproducible generation in tests.
    """
    if category not in CATEGORY_PARAMS:
        raise ValueError(
            f"Unknown category {category!r}; expected one of {sorted(CATEGORY_PARAMS)}"
        )

    params = CATEGORY_PARAMS[category]
    rng = rng or random.Random()
    flow_id = flow_id or str(uuid.uuid4())

    records: List[TrafficRecord] = []
    t = start_time
    for _ in range(n_packets):
        size = _clamp_size(rng.lognormvariate(params["size_mean"], params["size_sigma"]))
        direction = (
            Direction.OUTBOUND
            if rng.random() < params["outbound_ratio"]
            else Direction.INBOUND
        )
        records.append(
            TrafficRecord(
                timestamp=t,
                size=size,
                direction=direction,
                flow_id=flow_id,
                label=category,
            )
        )
        t += rng.expovariate(1.0 / params["iat_mean"])

    return records


def generate_dataset(
    n_flows_per_category: int = 20,
    n_packets_per_flow: int = 100,
    seed: int | None = None,
) -> List[TrafficRecord]:
    """Generate a balanced synthetic dataset across all known categories."""
    rng = random.Random(seed)
    all_records: List[TrafficRecord] = []
    t = 0.0

    for category in CATEGORY_PARAMS:
        for _ in range(n_flows_per_category):
            flow = generate_flow(
                category=category,
                n_packets=n_packets_per_flow,
                start_time=t,
                rng=rng,
            )
            all_records.extend(flow)
            # stagger flows so timestamps don't all start at 0
            t = flow[-1].timestamp + rng.expovariate(1.0)

    return all_records


if __name__ == "__main__":
    records = generate_dataset(n_flows_per_category=5, n_packets_per_flow=20, seed=42)
    print(f"Generated {len(records)} synthetic packets across {len(CATEGORY_PARAMS)} categories")
    for r in records[:5]:
        print(r.to_dict())
