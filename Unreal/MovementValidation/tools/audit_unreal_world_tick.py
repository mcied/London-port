"""Check tick timing and displacement in the synthetic Unreal world-tick test."""

import argparse
import csv
import json
import math
from pathlib import Path

from audit_unreal_movement_validation import require


FIELDS = (
    "scenario", "frame", "submitted_dt", "tick_dt", "world_time", "actor_before_x",
    "actor_after_x", "blocking_hit", "hit_time",
)
FIXED = (1 / 60,)
MIXED = (1 / 120, 1 / 60, 1 / 40)
HITCH = FIXED * 18 + (1 / 30, 1 / 120, 1 / 120) + FIXED * 27
CASES = {
    "free_fixed": (FIXED, False), "free_mixed": (MIXED, False),
    "wall_fixed": (FIXED, True), "wall_mixed": (MIXED, True),
}


def audit_case(name, rows, steps, has_wall, first_blocking_frame=20):
    require(len(rows) == 48, f"{name} must contain 48 frames")
    elapsed = previous_x = 0.0
    first_block = None
    for frame, row in enumerate(rows, 1):
        label = f"{name} frame {frame}"
        require(row["frame"] == frame, f"{label} breaks frame order")
        dt = steps[(frame - 1) % len(steps)]
        elapsed += dt
        require(abs(dt - row["submitted_dt"]) < 1e-6 and abs(dt - row["tick_dt"]) < 1e-6,
                f"{label} did not receive the submitted interval")
        require(abs(elapsed - row["world_time"]) < 1e-5, f"{label} has inconsistent elapsed world time")
        x_before, x_after = row["actor_before_x"], row["actor_after_x"]
        require(abs(x_before - previous_x) < 0.01, f"{label} breaks position continuity")
        previous_x = x_after
        blocking = has_wall and frame >= first_blocking_frame
        require(row["blocking_hit"] == int(blocking), f"{label} has the wrong blocking result")
        fraction = row["hit_time"]
        require(0 <= fraction <= 1 and (blocking or fraction == 1), f"{label} has invalid hit fraction")
        require(abs(x_after - x_before - 240 * row["tick_dt"] * fraction) < 0.01,
                f"{label} displacement disagrees with received time and accepted movement fraction")
        if blocking:
            # The wall's near face is 95 cm and the box extends 18 cm ahead.
            require(76 <= x_after <= 77.01, f"{label} escaped the wall boundary")
            if first_block is None:
                first_block = (frame, fraction)
        else:
            require(abs(x_after - 240 * elapsed) < 0.01, f"{label} lost unobstructed movement")
    return {
        "frames": len(rows), "elapsed_world_seconds": rows[-1]["world_time"],
        "final_x_cm": previous_x,
        "first_blocking_frame": first_block[0] if first_block else None,
        "first_blocking_fraction": first_block[1] if first_block else None,
    }


def audit(path, hitch=False):
    expected = {"wall_hitch": (HITCH, True, 19)} if hitch else CASES
    scenarios = {name: [] for name in expected}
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

    return {name: audit_case(name, scenarios[name], *case) for name, case in expected.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    parser.add_argument("--hitch", action="store_true", help="check the separate hitch run")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.telemetry, args.hitch), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
