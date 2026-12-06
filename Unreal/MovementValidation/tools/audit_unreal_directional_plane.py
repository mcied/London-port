"""Check rotated-plane direction and trajectory using synthetic Unreal telemetry."""

import argparse
import csv
import json
import math
from pathlib import Path

from audit_unreal_movement_validation import require


FIELDS = (
    "scenario", "frame", "dt_seconds", "requested_dx", "requested_dy",
    "actor_before_x", "actor_before_y", "actor_after_x", "actor_after_y",
    "component_before_x", "component_before_y", "component_after_x", "component_after_y", "blocking_hit",
)
NORMAL = (0.6, 0.8)
TANGENT = (-0.8, 0.6)
PLANE = 70
TOLERANCE = 0.01
CASES = {
    "forward": (0, NORMAL, (18, 21), "negative_to_positive"),
    "reverse": (112, (-0.6, -0.8), (11, 8), "positive_to_negative"),
    "tangent": (68, TANGENT, (None, None), None),
}


def distance(point):
    return math.fsum(a * b for a, b in zip(point, NORMAL)) - PLANE


def audit_case(name, rows):
    start, direction, expected_frames, expected_direction = CASES[name]
    require(len(rows) == 28, f"{name} must contain 28 frames")
    crossings = {"actor": [], "component": []}
    points = {}
    for frame, row in enumerate(rows, 1):
        label = f"{name} frame {frame}"
        require(row["frame"] == frame, f"{label} breaks frame order")
        require(abs(row["dt_seconds"] - 1 / 60) < 1e-6, f"{label} has a different timestep")
        delta = tuple(4 * v for v in direction)
        require(math.dist(delta, (row["requested_dx"], row["requested_dy"])) < TOLERANCE,
                f"{label} has the wrong requested displacement")
        require(row["blocking_hit"] == 0, f"{label} encountered unexpected blocking")
        for kind, initial_n in (("actor", start), ("component", start - 12)):
            before = tuple(row[f"{kind}_before_{axis}"] for axis in "xy")
            after = tuple(row[f"{kind}_after_{axis}"] for axis in "xy")
            initial = tuple(initial_n * v for v in NORMAL)
            expected_before = tuple(origin + (frame - 1) * step for origin, step in zip(initial, delta))
            expected_after = tuple(origin + frame * step for origin, step in zip(initial, delta))
            require(math.dist(before, expected_before) < TOLERANCE and math.dist(after, expected_after) < TOLERANCE,
                    f"{label} changed the {kind} trajectory")
            before_d, after_d = distance(before), distance(after)
            if (before_d < 0) != (after_d < 0):
                direction_name = "negative_to_positive" if before_d < 0 else "positive_to_negative"
                crossings[kind].append((frame, direction_name))
            points[kind] = round(after_d, 6)
    for kind, expected in zip(crossings, expected_frames):
        require(crossings[kind] == ([(expected, expected_direction)] if expected else []),
                f"{name} has unexpected {kind} crossing events")
    return {"frames": len(rows), "crossings": crossings, "final_signed_distance_cm": points}


def audit(path):
    scenarios = {name: [] for name in CASES}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected telemetry columns")
        for row in reader:
            name = row.pop("scenario")
            require(name in scenarios, f"Unexpected scenario {name!r}")
            require(None not in row and None not in row.values(), f"Malformed row {reader.line_num}")
            values = {key: float(value) for key, value in row.items()}
            require(all(map(math.isfinite, values.values())), f"Nonfinite value on row {reader.line_num}")
            scenarios[name].append(values)
    return {name: audit_case(name, rows) for name, rows in scenarios.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.telemetry), indent=2))
    except ValueError as error:
        parser.exit(1, f"{error}\n")
