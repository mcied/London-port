"""Check the synthetic Unreal wall release and recontact telemetry."""

import argparse
import csv
import json
import math
from pathlib import Path

from audit_unreal_movement_validation import require


FIELDS = (
    "frame", "requested_dx_cm", "actor_before_x_cm", "actor_after_x_cm",
    "accepted_dx_cm", "blocking_hit", "hit_time",
)
POSITION_TOLERANCE_CM = 0.00001
CONTACT_X_CM = 100 - 5 - 18


def audit(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected telemetry columns")
        rows = list(reader)
    require(len(rows) == 48, "Expected 48 movement samples")
    previous = 0.0
    contact_frames = []
    for frame, row in enumerate(rows, 1):
        label = f"Frame {frame}"
        require(None not in row and None not in row.values(), f"{label} has malformed telemetry")
        index, requested, before, after, accepted, hit, fraction = [float(row[field]) for field in FIELDS]
        require(all(math.isfinite(value) for value in (index, requested, before, after, accepted, hit, fraction)),
                f"{label} has nonfinite values")
        require(index == frame, f"{label} is out of order")
        expected_request = {25: -4, 26: -4, 27: -4, 28: -2}.get(frame, 4)
        require(requested == expected_request, f"{label} has an incorrect request")
        require(abs(before - previous) <= POSITION_TOLERANCE_CM, f"{label} has a position discontinuity")
        require(abs(accepted - (after - before)) <= POSITION_TOLERANCE_CM,
                f"{label} has an incorrect accepted displacement")

        # A requested endpoint beyond the contact face crosses the box wall.
        # The planned steps never end exactly at the face.
        crosses_face = requested > 0 and before + requested > CONTACT_X_CM
        require(hit == int(crosses_face), f"{label} has an incorrect blocking result")
        if crosses_face:
            contact_frames.append(frame)
            require(0 <= fraction < 1, f"{label} has an incorrect blocking fraction")
            require(0 <= accepted <= requested, f"{label} moved outside the requested interval")
            require(abs(accepted - requested * fraction) <= POSITION_TOLERANCE_CM,
                    f"{label} displacement disagrees with its blocking fraction")
            require(CONTACT_X_CM - 1 <= after <= CONTACT_X_CM + POSITION_TOLERANCE_CM,
                    f"{label} rested outside the contact band")
        else:
            require(fraction == 1, f"{label} retained a blocking fraction")
            require(abs(accepted - requested) <= POSITION_TOLERANCE_CM, f"{label} clipped a clear move")
        previous = after

    require(contact_frames == [*range(20, 25), *range(32, 49)], "Contact onset or release changed")
    return {
        "rows": len(rows), "first_contact_frame": contact_frames[0], "first_clear_frame": 25,
        "recontact_frame": 32, "final_x_cm": previous, "blocking_samples": len(contact_frames),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("telemetry", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.telemetry), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
