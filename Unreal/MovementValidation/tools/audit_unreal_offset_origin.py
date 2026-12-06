"""Validate actor and swept component trajectories in the synthetic plane test."""

import argparse
import csv
import json
import math
from pathlib import Path

from audit_unreal_movement_validation import require


FIELDS = (
    "scenario", "frame", "dt_seconds", "requested_dx", "plane_x", "actor_before_x",
    "actor_after_x", "component_before_x", "component_after_x", "blocking_hit", "hit_time",
)
CASES = {"centered": (0, False), "trailing": (-12, False), "trailing_wall": (-12, True)}
TOLERANCE = 0.01


def crossing_frame(before, after, plane, frame, previous):
    if before < plane <= after:
        require(previous is None, f"Unexpected second plane crossing on frame {frame}")
        return frame
    return previous


def audit_case(name, rows, offset, has_wall):
    require(len(rows) == 28, f"{name} must contain 28 frames")
    actor, component = 0, offset
    actor_crossing = component_crossing = first_hit = None
    for frame, row in enumerate(rows, 1):
        label = f"{name} frame {frame}"
        require(row["frame"] == frame, f"{label} breaks frame order")
        require(abs(row["dt_seconds"] - 1 / 60) < 1e-6, f"{label} has a different timestep")
        require(row["requested_dx"] == 4 and row["plane_x"] == 70, f"{label} has different fixture settings")
        actor_before, actor_after = row["actor_before_x"], row["actor_after_x"]
        component_before, component_after = row["component_before_x"], row["component_after_x"]
        require(abs(actor_before - actor) < TOLERANCE and abs(component_before - component) < TOLERANCE,
                f"{label} breaks trajectory continuity")
        require(abs((component_after - actor_after) - offset) < TOLERANCE, f"{label} changed the component offset")
        blocking = has_wall and frame >= 20
        require(row["blocking_hit"] == int(blocking), f"{label} reports the wrong blocking result")
        fraction = row["hit_time"]
        require(0 <= fraction <= 1 and (blocking or fraction == 1), f"{label} reports the wrong hit fraction")
        require(abs(component_after - component_before - 4 * fraction) < TOLERANCE,
                f"{label} applied the wrong sweep fraction")
        if blocking:
            # The wall face at 83 cm minus the box half-width of 18 cm.
            # Swept movement can retreat slightly from the 65 cm contact.
            require(64 - TOLERANCE <= component_after <= 65 + TOLERANCE, f"{label} escaped the wall boundary")
            if first_hit is None:
                first_hit = frame
        else:
            require(abs(component_after - (4 * frame + offset)) < TOLERANCE, f"{label} lost unobstructed motion")
        actor_crossing = crossing_frame(actor_before, actor_after, 70, frame, actor_crossing)
        component_crossing = crossing_frame(component_before, component_after, 70, frame, component_crossing)
        actor, component = actor_after, component_after

    require(actor_crossing == 18, f"{name} crossed with the actor on the wrong frame")
    expected_component_crossing = None if has_wall else 21 if offset else 18
    require(component_crossing == expected_component_crossing, f"{name} crossed with the component on the wrong frame")
    return {
        "frames": len(rows), "actor_crossing_frame": actor_crossing, "component_crossing_frame": component_crossing,
        "first_blocking_frame": first_hit, "final_actor_x_cm": actor, "final_component_x_cm": component,
    }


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
    return {name: audit_case(name, scenarios[name], *case) for name, case in CASES.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.telemetry), indent=2))
    except ValueError as error:
        parser.exit(1, f"{error}\n")
