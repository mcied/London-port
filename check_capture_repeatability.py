"""Compare two observed runs before interpreting motion or collision differences."""

import argparse
import json
import math
from pathlib import Path
import re

def finite(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{label} must be finite")
    return value


def vector(data, label):
    if not isinstance(data, list) or len(data) != 3:
        raise ValueError(f"{label} must have three finite coordinates")
    return [finite(value, label) for value in data]


IDENTITY = ("executable_sha256", "emulator", "settings", "starting_state")
INPUTS = ("pad_hex", "dt_s")
POSITIONS = ("component_after", "actor_after")


def load_capture(path):
    data = json.loads(path.read_bytes())
    metadata = data["metadata"]
    frames = data["frames"]
    if not isinstance(metadata, dict) or not isinstance(frames, list) or not frames:
        raise ValueError("Expected a metadata object and at least one frame")
    executable = metadata.get("executable_sha256")
    if executable is not None:
        if not isinstance(executable, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", executable):
            raise ValueError("executable_sha256 must be a 64-digit hexadecimal digest")
        metadata["executable_sha256"] = executable.lower()
    for field in ("emulator", "starting_state"):
        value = metadata.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{field} must be a nonempty string when known")
    if metadata.get("settings") is not None and not isinstance(metadata["settings"], dict):
        raise ValueError("settings must be an object when known")
    for step, frame in enumerate(frames):
        if type(frame["step"]) is not int or frame["step"] != step:
            raise ValueError("Frames must use consecutive step indexes starting at zero")
        pad = frame.get("pad_hex")
        if pad is not None:
            if not isinstance(pad, str) or not re.fullmatch(r"(?:[0-9a-fA-F]{2})+", pad):
                raise ValueError(f"Step {step} pad_hex must contain complete bytes")
            frame["pad_hex"] = pad.lower()
        elapsed = frame.get("dt_s")
        if elapsed is not None and finite(elapsed, f"Step {step} dt_s") < 0:
            raise ValueError(f"Step {step} dt_s cannot be negative")
        for field in POSITIONS:
            if frame.get(field) is not None:
                vector(frame[field], f"Step {step} {field}")
    return metadata, frames


def compare(first, second, time_tolerance, position_tolerance):
    left_meta, left_frames = first
    right_meta, right_frames = second
    missing = []
    differences = []

    def check(field, left, right, step=None, tolerance=None):
        location = {"field": field, "step": step}
        if left is None or right is None:
            missing.append({**location, "missing_from": [
                name for name, value in (("first", left), ("second", right)) if value is None
            ]})
            return
        if tolerance is None:
            if field == "settings":
                changed = json.dumps(left, sort_keys=True) != json.dumps(right, sort_keys=True)
            else:
                changed = left != right
        else:
            error = math.dist(left, right) if field in POSITIONS else abs(left - right)
            changed = finite(error, field) > tolerance
        if changed:
            differences.append({**location, "first": left, "second": right})

    for field in IDENTITY:
        check(field, left_meta.get(field), right_meta.get(field))
    check("frame_count", len(left_frames), len(right_frames))
    for step, (left, right) in enumerate(zip(left_frames, right_frames)):
        check("pad_hex", left.get("pad_hex"), right.get("pad_hex"), step)
        check("dt_s", left.get("dt_s"), right.get("dt_s"), step, time_tolerance)
        for field in POSITIONS:
            check(field, left.get(field), right.get(field), step, position_tolerance)

    input_fields = (*IDENTITY, *INPUTS, "frame_count")
    input_difference = next((row for row in differences if row["field"] in input_fields), None)
    inputs_match = input_difference is None and not any(row["field"] in input_fields for row in missing)
    return {"passed": not (differences or missing), "inputs_match": inputs_match,
            "compared_frames": min(len(left_frames), len(right_frames)),
            "first_difference": differences[0] if differences else None,
            "first_input_difference": input_difference, "differences": differences, "missing": missing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--time-tolerance-s", type=float, default=0.0)
    parser.add_argument("--position-tolerance", type=float, default=0.0,
                        help="distance tolerance in the shared source coordinate units")
    args = parser.parse_args()
    try:
        tolerances = (finite(args.time_tolerance_s, "Time tolerance"),
                      finite(args.position_tolerance, "Position tolerance"))
        if min(tolerances) < 0:
            raise ValueError("Tolerances cannot be negative")
        result = compare(load_capture(args.first), load_capture(args.second), *tolerances)
    except (KeyError, OSError, OverflowError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
