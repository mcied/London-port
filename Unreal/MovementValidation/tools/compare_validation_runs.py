"""Compare two completed runs of the same authored MovementValidation suite."""

import argparse
import csv
import json
import math
from pathlib import Path

from verify_validation_run import CSV_DIRECTORY, SUITE, verify


SECONDS = {"dt_seconds", "submitted_dt", "tick_dt", "world_time"}
FRACTIONS = {"input_x", "input_y", "hit_time"}
FLAGS = {"blocking_hit", "gate_overlap", "start_penetrating", "hit_wall"}
POSITION_PREFIXES = (
    "actor_", "component_", "collision_", "requested_d", "accepted_d", "projection_",
)
POSITION_FIELDS = {"plane_x", "tangent_projection_cm"}


def field_unit(name):
    if name in FLAGS:
        return "exact"
    if name in SECONDS:
        return "seconds"
    if name in FRACTIONS or name.startswith(("normal_", "impact_normal_")):
        return "unitless"
    if name in POSITION_FIELDS or name.startswith(POSITION_PREFIXES):
        return "cm"
    raise ValueError(f"No comparison rule for column {name!r}")


def read_rows(path):
    rows = {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames or []
        if len(set(header)) != len(header) or "frame" not in header:
            raise ValueError(f"{path.name} has an invalid header")
        columns = {name: field_unit(name) for name in header if name not in ("scenario", "frame")}
        for row in reader:
            key = row.get("scenario", ""), int(float(row["frame"]))
            if key in rows:
                raise ValueError(f"{path.name} repeats scenario and frame {key}")
            values = {name: float(row[name]) for name in columns}
            if not all(map(math.isfinite, values.values())):
                raise ValueError(f"{path.name} has nonfinite values at {key}")
            rows[key] = values
    return columns, rows


def compare(reference, candidate, tolerances):
    for label, run in (("Reference", reference), ("Candidate", candidate)):
        try:
            verify(run)
        except (AttributeError, KeyError, OSError, ValueError) as error:
            raise ValueError(f"{label} run failed verification: {error}") from error

    tests = {}
    differences = []
    for test, filename, _, _ in SUITE:
        columns, ref = read_rows(reference / CSV_DIRECTORY / filename)
        candidate_columns, cand = read_rows(candidate / CSV_DIRECTORY / filename)
        if columns != candidate_columns or ref.keys() != cand.keys():
            raise ValueError(f"{test} has different fields or scenario/frame keys")
        maxima = {unit: 0.0 for unit in tolerances}
        count_before = len(differences)
        for scenario, frame in sorted(ref):
            for column, unit in columns.items():
                old = ref[scenario, frame][column]
                new = cand[scenario, frame][column]
                error = abs(old - new)
                if not math.isfinite(error):
                    raise ValueError(f"{test} frame {frame} has an unrepresentable difference in {column}")
                maxima[unit] = max(maxima[unit], error)
                if error > tolerances[unit]:
                    differences.append({
                        "test": test, "scenario": scenario or None, "frame": frame, "column": column,
                        "reference": old, "candidate": new, "absolute_difference": error, "unit": unit,
                    })
        tests[test] = {"rows": len(ref), "max_absolute_difference": maxima,
                       "exceedances": len(differences) - count_before}
    return {"passed": not differences, "tests": tests, "tolerances": tolerances, "differences": differences}


def nonnegative(value):
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("expected a finite, nonnegative tolerance")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--position-tolerance-cm", type=nonnegative, default=0.0)
    parser.add_argument("--time-tolerance-s", type=nonnegative, default=0.0)
    parser.add_argument("--unitless-tolerance", type=nonnegative, default=0.0)
    args = parser.parse_args()
    tolerances = {"cm": args.position_tolerance_cm, "seconds": args.time_tolerance_s,
                  "unitless": args.unitless_tolerance, "exact": 0.0}
    try:
        result = compare(args.reference, args.candidate, tolerances)
    except (KeyError, OSError, OverflowError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
