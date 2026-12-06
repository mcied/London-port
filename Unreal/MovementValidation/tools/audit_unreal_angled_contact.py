"""Check both sides of the authored angled obstacle using captured Unreal telemetry."""

import argparse
import csv
import json
import math
from pathlib import Path

from audit_unreal_movement_validation import require


NORMAL = (0.6, 0.8, 0.0)
TANGENT = (-0.8, 0.6, 0.0)
CASES = {"front": (0, 1), "back": (200, -1)}


def dot(left, right):
    return math.fsum(a * b for a, b in zip(left, right))


def audit_case(name, records):
    start, direction = CASES[name]
    origin = (start * NORMAL[0], start * NORMAL[1], 50.0)
    request = tuple(direction * 4 * value for value in NORMAL)
    face = 100 - direction * (5 + 18)
    expected_normal = tuple(-direction * value for value in NORMAL)
    require(len(records) == 28, f"{name} must have 28 frames")
    previous = origin
    first_block = None
    for frame, row in enumerate(records, 1):
        label = f"{name} frame {frame}"
        before = tuple(row[f"actor_before_{axis}_cm"] for axis in "xyz")
        after = tuple(row[f"actor_after_{axis}_cm"] for axis in "xyz")
        accepted = tuple(row[f"accepted_d{axis}_cm"] for axis in "xyz")
        requested = tuple(row[f"requested_d{axis}_cm"] for axis in "xyz")
        require(row["frame"] == frame and math.dist(previous, before) < 1e-5, f"{label} is discontinuous")
        require(math.dist(requested, request) < 1e-5, f"{label} has the wrong sweep request")
        fraction = row["hit_time"]
        predicted = tuple(value * fraction for value in request)
        require(math.dist(accepted, predicted) < 1e-5, f"{label} has an inconsistent hit fraction")
        require(math.dist(accepted, tuple(b - a for a, b in zip(before, after))) < 1e-5,
                f"{label} has inconsistent endpoints")
        projection = dot(after, NORMAL)
        require(abs(projection - row["projection_after_cm"]) < 1e-5 and
                abs(dot(before, NORMAL) - row["projection_before_cm"]) < 1e-5 and
                abs(dot(after, TANGENT) - row["tangent_projection_cm"]) < 1e-5,
                f"{label} has inconsistent projections")
        require(abs(dot(after, TANGENT)) < 0.001 and abs(after[2] - 50) < 0.001,
                f"{label} moved out of its lane")
        blocked = direction * (dot(before, NORMAL) + direction * 4 - face) > 0
        require(row["blocking_hit"] == int(blocked) and row["hit_wall"] == int(blocked) and
                row["start_penetrating"] == 0, f"{label} has a wrong contact result")
        if blocked:
            require(0 <= fraction < 1 and -0.01 <= direction * (face - projection) <= 1,
                    f"{label} moved beyond the contact band")
            for kind in ("normal", "impact_normal"):
                normal = tuple(row[f"{kind}_{axis}"] for axis in "xyz")
                require(abs(math.hypot(*normal) - 1) < 0.001 and math.dist(normal, expected_normal) < 0.001,
                        f"{label} has a wrong {kind}")
            if first_block is None:
                first_block = frame
        else:
            require(fraction == 1, f"{label} clipped a clear sweep")
        previous = after
    require(first_block == 20, f"{name} changed first contact")
    return {"rows": len(records), "first_blocking_frame": first_block,
            "final_projection_cm": dot(previous, NORMAL), "expected_normal": expected_normal}


def audit(path):
    cases = {name: [] for name in CASES}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            name = row.pop("scenario")
            require(name in cases and None not in row and None not in row.values(),
                    "Malformed contact telemetry row")
            values = {field: float(value) for field, value in row.items()}
            require(all(map(math.isfinite, values.values())), "Nonfinite contact telemetry")
            cases[name].append(values)
    return {name: audit_case(name, records) for name, records in cases.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.telemetry), indent=2))
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
