"""Shared traffic-metadata schema.

This is the one contract both workstreams agree on:

- Iheb's VPN core (network/, client.py, server.py) exports real packet
  metadata in this shape once the tunnel is working.
- Yassine's traffic-analysis pipeline (traffic/, dataset/, ai/) generates
  synthetic records in this same shape, so the classifier trained on
  synthetic data can later be pointed at real VPN metadata with no
  reformatting.

Keep this file dependency-free (standard library only) so either side can
import it without pulling in the other side's requirements.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Any, Dict


class Direction(str, Enum):
    """Direction of a packet relative to the local VPN endpoint."""

    INBOUND = "inbound"
    OUTBOUND = "outbound"


@dataclass(frozen=True)
class TrafficRecord:
    """One packet (or padded/smoothed pseudo-packet) of metadata.

    Fields
    ------
    timestamp : float
        Unix epoch seconds (float, sub-second precision) when the packet
        was observed or generated.
    size : int
        Packet size in bytes, after any padding has been applied.
    direction : Direction
        Whether the packet is inbound or outbound relative to the local
        VPN endpoint.
    flow_id : str
        Identifier grouping packets that belong to the same logical flow
        (e.g. one TCP/UDP session, or one synthetic traffic sample).
    label : str
        Traffic category. For synthetic/training data this is the ground
        truth class (e.g. "video", "voip", "browsing", "file_transfer").
        For real captured VPN metadata this may be "unknown" until the
        classifier assigns a predicted label downstream.
    """

    timestamp: float
    size: int
    direction: Direction
    flow_id: str
    label: str

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a plain dict (e.g. for JSON or a DataFrame row)."""
        data = asdict(self)
        data["direction"] = self.direction.value
        return data

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "TrafficRecord":
        """Build a TrafficRecord from a plain dict (inverse of to_dict)."""
        return TrafficRecord(
            timestamp=float(data["timestamp"]),
            size=int(data["size"]),
            direction=Direction(data["direction"]),
            flow_id=str(data["flow_id"]),
            label=str(data["label"]),
        )


# The canonical column order, useful when writing CSVs or building
# DataFrames so both sides produce files with matching columns.
SCHEMA_FIELDS = ["timestamp", "size", "direction", "flow_id", "label"]
