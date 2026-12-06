"""Convert one synthetic DirectionalPlane case to movement comparator JSON.

Sample times are nominal step endpoints summed from the CSV's nine-decimal
dt_seconds values. Both stages share the endpoint label. The CSV does not
measure execution times within a step or record Z.
"""

import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path

from audit_unreal_directional_plane import CASES, FIELDS


def finite(value, field):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite")
    return number


def convert(path, scenario, alignment_id, authored_z_cm):
    if not alignment_id.strip():
        raise ValueError("alignment_id must identify the matching repeatable stimulus")
    if scenario not in CASES:
        raise ValueError(f"Unknown DirectionalPlane scenario {scenario!r}")
    z = finite(authored_z_cm, "authored_z_cm")
    samples = []
    elapsed = Decimal(0)
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected DirectionalPlane telemetry columns")
        for row in reader:
            if None in row or None in row.values() or row["scenario"] not in CASES:
                raise ValueError(f"Malformed DirectionalPlane row {reader.line_num}")
            if row["scenario"] != scenario:
                continue
            frame = int(row["frame"])
            if frame != len(samples) // 2 + 1:
                raise ValueError(f"{scenario} frame {frame} breaks frame order")
            if finite(row["dt_seconds"], "dt_seconds") <= 0:
                raise ValueError(f"{scenario} frame {frame} must have positive dt_seconds")
            elapsed += Decimal(row["dt_seconds"])
            timestamp = finite(elapsed, "sample_time_s")
            blocking_hit = int(row["blocking_hit"])
            if blocking_hit not in (0, 1):
                raise ValueError(f"{scenario} frame {frame} has an invalid blocking_hit")
            for stage, subject in (("component_sweep", "component"), ("actor_commit", "actor")):
                sample = dict(sample=frame, stage=stage, query=0, sample_time_s=timestamp)
                for phase in ("before", "after"):
                    fields = [f"{subject}_{phase}_{axis}" for axis in "xy"]
                    sample[phase] = [finite(row[field], field) for field in fields] + [z]
                if subject == "component":
                    sample["requested_delta_cm"] = [
                        finite(row[field], field) for field in ("requested_dx", "requested_dy")
                    ] + [0.0]
                    sample["blocking_hit"] = bool(blocking_hit)
                samples.append(sample)
    if len(samples) != 56:
        raise ValueError(f"{scenario} must contain 28 frames")
    return {
        "alignment_id": alignment_id,
        "coordinates": {
            "world_axes": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "units_to_cm": 1,
            "translation_cm": [0, 0, 0],
        },
        "provenance": {
            "fixture": "Unreal DirectionalPlane",
            "scenario": scenario,
            "authored_z_cm": z,
            "xy_decimal_places": 6,
            "dt_decimal_places": 9,
            "sample_time_basis": "sum of printed step durations; nominal step endpoint",
        },
        "samples": samples,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    parser.add_argument("--scenario", choices=CASES, required=True)
    parser.add_argument("--alignment-id", required=True)
    parser.add_argument("--authored-z-cm", type=float, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(convert(args.telemetry, args.scenario, args.alignment_id, args.authored_z_cm), indent=2))
    except (InvalidOperation, OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
