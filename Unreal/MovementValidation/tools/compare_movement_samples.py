"""Compare explicitly aligned movement samples in a common coordinate frame."""

import argparse
import json
import math
from pathlib import Path


def vector(data, label):
    if not isinstance(data, list) or len(data) != 3 or any(
        type(value) not in (int, float) or not math.isfinite(value) for value in data
    ):
        raise ValueError(f"{label} must have three finite coordinates")
    return data


def dot(left, right):
    return math.fsum(a * b for a, b in zip(left, right))


def finite(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    return value


def coordinate_map(data):
    rows = data["world_axes"]
    if not isinstance(rows, list) or len(rows) != 3:
        raise ValueError("world_axes must contain three orthonormal rows")
    rows = [vector(row, "axis row") for row in rows]
    for i, a in enumerate(rows):
        for j, b in enumerate(rows):
            if abs(dot(a, b) - (i == j)) > 1e-8:
                raise ValueError("world_axes must be orthonormal")
    scale = finite(data["units_to_cm"], "units_to_cm")
    if scale <= 0:
        raise ValueError("units_to_cm must be positive")
    origin = vector(data["translation_cm"], "translation_cm")

    def position(value):
        value = vector(value, "position")
        mapped = [scale * dot(row, value) + offset for row, offset in zip(rows, origin)]
        return vector(mapped, "transformed position")

    return position


def load_samples(document):
    identity = document["alignment_id"]
    if not isinstance(identity, str) or not identity.strip():
        raise ValueError("alignment_id must explicitly identify the matching repeatable stimulus")
    transform = coordinate_map(document["coordinates"])
    samples = {}
    for row in document["samples"]:
        sample, stage, query = row["sample"], row["stage"], row["query"]
        if type(sample) is not int or sample < 0 or type(query) is not int or query < 0:
            raise ValueError("sample and query must be nonnegative integers")
        if stage not in ("actor_commit", "component_sweep"):
            raise ValueError("stage must be actor_commit or component_sweep")
        elapsed = finite(row["sample_time_s"], "sample_time_s")
        if elapsed < 0:
            raise ValueError("sample_time_s must be relative to the beginning of the trace")
        key = sample, stage, query
        if key in samples:
            raise ValueError(f"Duplicate sample key {key}")
        samples[key] = elapsed, transform(row["before"]), transform(row["after"])
    if not samples:
        raise ValueError("Trace contains no samples")
    return identity, samples


def compare(reference, candidate, position_tolerance_cm, time_tolerance_s):
    position_tolerance_cm = finite(position_tolerance_cm, "position tolerance")
    time_tolerance_s = finite(time_tolerance_s, "time tolerance")
    if min(position_tolerance_cm, time_tolerance_s) < 0:
        raise ValueError("Tolerances must be nonnegative")
    ref_id, ref = load_samples(reference)
    cand_id, cand = load_samples(candidate)
    if ref_id != cand_id:
        raise ValueError("Traces describe different stimuli")
    if ref.keys() != cand.keys():
        raise ValueError(f"Unequal sample keys. Missing {sorted(ref.keys() - cand.keys())[:5]}. "
                         f"Unexpected {sorted(cand.keys() - ref.keys())[:5]}.")
    mismatches = []
    maxima = dict(time_error_s=0.0, before_error_cm=0.0, after_error_cm=0.0, displacement_error_cm=0.0)
    for key in sorted(ref):
        rt, rb, ra = ref[key]
        ct, cb, ca = cand[key]
        ref_delta = [after - before for after, before in zip(ra, rb)]
        cand_delta = [after - before for after, before in zip(ca, cb)]
        errors = dict(time_error_s=abs(rt - ct), before_error_cm=math.dist(rb, cb),
                      after_error_cm=math.dist(ra, ca), displacement_error_cm=math.dist(ref_delta, cand_delta))
        for name, error in errors.items():
            maxima[name] = max(maxima[name], finite(error, name))
        if errors["time_error_s"] > time_tolerance_s or any(
            error > position_tolerance_cm for name, error in errors.items() if name != "time_error_s"
        ):
            mismatches.append(dict(sample=key[0], stage=key[1], query=key[2], **errors))
    return dict(alignment_id=ref_id, rows=len(ref), maxima=maxima, mismatches=mismatches, passed=not mismatches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--position-tolerance-cm", type=float, required=True)
    parser.add_argument("--time-tolerance-s", type=float, required=True)
    args = parser.parse_args()
    try:
        result = compare(json.loads(args.reference.read_bytes()), json.loads(args.candidate.read_bytes()),
                         args.position_tolerance_cm, args.time_tolerance_s)
    except (KeyError, OSError, OverflowError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
