"""Check the synthetic Unreal wall and trigger telemetry against box geometry."""

import argparse
import csv
import json
import math
from pathlib import Path


COLUMNS = (
    "scenario", "frame", "dt_seconds", "input_x", "input_y",
    "actor_x", "actor_y", "actor_z", "collision_x", "collision_y", "collision_z",
    "blocking_hit", "hit_time", "gate_overlap",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(path):
    scenarios = {"wall": [], "trigger": []}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == COLUMNS, "Unexpected telemetry columns")
        for row in reader:
            name = row.pop("scenario")
            require(name in scenarios, f"Unexpected scenario {name!r}")
            require(None not in row and None not in row.values(), f"Malformed row {reader.line_num}")
            values = {key: float(value) for key, value in row.items()}
            require(all(map(math.isfinite, values.values())), f"Nonfinite value on row {reader.line_num}")
            scenarios[name].append(values)

    results = {}
    for scenario, rows in scenarios.items():
        require(len(rows) == 48, f"{scenario} must contain 48 frames")
        hit_frames = []
        overlap_frames = []
        previous_x = 0.0
        for frame, row in enumerate(rows, 1):
            label = f"{scenario} frame {frame}"
            require(row["frame"] == frame, f"{label} breaks frame order")
            require(abs(row["dt_seconds"] - 1 / 60) < 1e-6, f"{label} has a different timestep")
            require((row["input_x"], row["input_y"]) == (1, 0), f"{label} has different input")
            require(row["blocking_hit"] in (0, 1) and row["gate_overlap"] in (0, 1), f"{label} has invalid flags")
            require(0 <= row["hit_time"] <= 1, f"{label} has invalid hit time")
            require(row["blocking_hit"] or row["hit_time"] == 1, f"{label} has an invalid no-hit sentinel")
            position = tuple(row[f"actor_{axis}"] for axis in "xyz")
            component = tuple(row[f"collision_{axis}"] for axis in "xyz")
            require(math.dist(position, component) < 0.01, f"{label} actor and centered component disagree")
            x, y, z = position
            require(abs(y - (0 if scenario == "wall" else 175)) < 0.01 and abs(z - 50) < 0.01,
                    f"{label} left its expected lane")
            require(x >= previous_x - 0.01, f"{label} moved backward")
            require(abs((x - previous_x) - 4 * row["hit_time"]) < 0.01,
                    f"{label} displacement differs from its reported movement fraction")
            previous_x = x

            # The wall's near face is at 95 cm and the pawn's half-width is
            # 18 cm. Allow one centimeter of engine sweep pullback at contact.
            wall_contact = scenario == "wall" and frame >= 20
            if wall_contact:
                require(76 <= x <= 77.01, f"{label} escaped the blocking boundary")
            else:
                require(abs(x - 4 * frame) < 0.01, f"{label} differs from unobstructed motion")
            require(bool(row["blocking_hit"]) == wall_contact, f"{label} has a wrong blocking result")
            if wall_contact:
                hit_frames.append(frame)

            # Trigger X extents are [80, 100] and the pawn has radius 18 on X.
            gate_overlap = scenario == "trigger" and 62 < 4 * frame < 118
            require(bool(row["gate_overlap"]) == gate_overlap, f"{label} has a wrong overlap result")
            if gate_overlap:
                overlap_frames.append(frame)

        results[scenario] = {
            "frames": len(rows), "final_x_cm": previous_x,
            "first_blocking_frame": hit_frames[0] if hit_frames else None,
            "first_blocking_fraction": rows[hit_frames[0] - 1]["hit_time"] if hit_frames else None,
            "overlap_frames": overlap_frames,
        }
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.telemetry), indent=2))
    except ValueError as error:
        parser.exit(1, f"{error}\n")
