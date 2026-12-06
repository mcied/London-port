"""Check the authored input-stack dead zone and signed movement telemetry."""

import csv
import math

from audit_unreal_movement_validation import require


FIELDS = ("frame", "submitted_axis", "raw_axis", "processed_axis", "consumed_axis", "before_x_cm",
          "after_x_cm")
SCHEDULE = (0, 0.1, 0.5, 0.5, 1, 0, -0.1, -0.6, -1, 0)
DEAD_ZONE = 0.2
STEP_CM = 4


def audit(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected analog input columns")
        rows = list(reader)
    require(len(rows) == len(SCHEDULE), "Unexpected analog input sample count")

    previous_x = 0
    for step, (row, expected_input) in enumerate(zip(rows, SCHEDULE), 1):
        label = f"Frame {step}"
        require(None not in row and None not in row.values(), f"{label} is malformed")
        data = [float(row[column]) for column in FIELDS]
        require(all(map(math.isfinite, data)), f"{label} has nonfinite values")
        frame, submitted, raw, processed, consumed, before, after = data
        require(frame == step and submitted == expected_input and raw == submitted,
                f"{label} has the wrong input or ordering")
        expected_axis = math.copysign(max(abs(raw) - DEAD_ZONE, 0) / (1 - DEAD_ZONE), raw)
        require(abs(processed - expected_axis) < 1e-6 and abs(consumed - processed) < 1e-6,
                f"{label} has the wrong processed or consumed axis")
        require(abs(before - previous_x) < 1e-5 and abs(after - before - STEP_CM * expected_axis) < 1e-5,
                f"{label} has inconsistent movement")
        previous_x = after
    return {"rows": len(rows), "dead_zone": DEAD_ZONE, "final_x_cm": previous_x}
