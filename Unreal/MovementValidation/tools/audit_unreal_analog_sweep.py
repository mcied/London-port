"""Check analog input, native pawn ticks and wall response in an authored fixture."""

import csv
import math

from audit_unreal_movement_validation import require


FIELDS = ("frame", "submitted_axis", "processed_axis", "consumed_axis", "tick_dt",
          "before_x_cm", "after_x_cm", "blocking_hit", "hit_time")
SCHEDULE = {1: 0.1, 2: 0.5, 23: 0, 24: -1, 25: -0.6, 26: 0.1, 29: 0, 30: -0.1}
CONTACT_X = 77
POSITION_TOLERANCE = 1e-5


def audit(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected analog sweep columns")
        rows = list(reader)
    require(len(rows) == 30, "Expected 30 analog sweep samples")
    prior_x = 0
    hit_frames = []
    for step, row in enumerate(rows, 1):
        label = f"Frame {step}"
        require(None not in row and None not in row.values(), f"{label} is malformed")
        values = [float(row[field]) for field in FIELDS]
        require(all(map(math.isfinite, values)), f"{label} contains nonfinite values")
        frame, submitted, processed, consumed, tick_dt, before, after, hit, fraction = values
        require(frame == step and submitted == SCHEDULE.get(step, 1), f"{label} has the wrong event")
        require(abs(tick_dt - 1 / 60) < 1e-7, f"{label} received the wrong native tick")
        axis = math.copysign(max(abs(submitted) - 0.2, 0) / 0.8, submitted)
        require(abs(processed - axis) < 1e-6 and abs(consumed - axis) < 1e-6,
                f"{label} consumed the wrong movement input")
        require(abs(before - prior_x) < POSITION_TOLERANCE, f"{label} has discontinuous movement")
        requested_dx = 240 * tick_dt * axis
        expected_hit = requested_dx > 0 and before + requested_dx > CONTACT_X
        require(hit == int(expected_hit), f"{label} has the wrong wall result")
        require(0 <= fraction < 1 if expected_hit else fraction == 1, f"{label} has the wrong hit fraction")
        require(abs(after - before - requested_dx * fraction) < POSITION_TOLERANCE,
                f"{label} displacement disagrees with its input and hit")
        require(after <= CONTACT_X + POSITION_TOLERANCE, f"{label} passed through the wall")
        if expected_hit:
            hit_frames.append(step)
            require(after >= CONTACT_X - 1, f"{label} stops too far before the wall")
        prior_x = after
    require(hit_frames == [21, 22, 28], "Wall contact, release or recontact shifted")
    return {"rows": len(rows), "blocking_frames": hit_frames, "final_x_cm": prior_x}
