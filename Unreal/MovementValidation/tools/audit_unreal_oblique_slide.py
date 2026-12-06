"""Check the approach sweep and tangent slide in the authored oblique fixture."""

import csv
import math

from audit_unreal_movement_validation import require


FIELDS = (
    "wall_face_x", "sphere_radius", "start_x", "start_y", "requested_dx", "requested_dy",
    "approach_x", "approach_y", "approach_hit_fraction", "approach_normal_x", "approach_normal_y",
    "approach_blocking_hit", "approach_start_penetrating", "remaining_fraction", "requested_slide_dx",
    "requested_slide_dy", "final_x", "final_y", "slide_applied_fraction", "slide_blocking_hit",
    "slide_start_penetrating",
)


def audit(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected oblique slide columns")
        rows = list(reader)
    require(len(rows) == 1, "Expected one oblique slide result")
    row = rows[0]
    require(None not in row and None not in row.values(), "Malformed oblique slide result")
    values = [float(row[field]) for field in FIELDS]
    require(all(map(math.isfinite, values)), "Nonfinite oblique slide result")
    (
        face, radius, sx, sy, dx, dy, ax, ay, hit, nx, ny, blocked, start_penetrating,
        remaining, slide_x, slide_y, fx, fy, applied, slide_blocked, slide_penetrating,
    ) = values
    require((face, radius, sx, sy, dx, dy) == (95, 12, 0, 0, 120, 40), "Oblique fixture changed")
    require((blocked, start_penetrating) == (1, 0), "Expected a blocking approach from outside the wall")
    contact_x = face - radius
    require(0 < hit < 1 and contact_x - 2 <= ax <= contact_x + 0.001,
            "Approach finished outside the wall contact band")
    require(math.dist((ax, ay), (sx + dx * hit, sy + dy * hit)) < 0.001,
            "Approach displacement disagrees with hit fraction")
    require(math.dist((nx, ny), (-1, 0)) < 0.001, "Approach normal does not point out of the wall")
    require(abs(remaining - (1 - hit)) < 0.00001, "Slide used the wrong fraction of the original request")
    require(math.dist((slide_x, slide_y), (0, dy * remaining)) < 0.001,
            "Slide request did not preserve exactly the remaining tangent movement")
    require((slide_blocked, slide_penetrating, applied) == (0, 0, 1), "Expected an unobstructed tangent slide")
    require(math.dist((fx, fy), (ax, sy + dy)) < 0.001, "Final position lost tangent movement or crossed the wall")
    return {"approach_hit_fraction": hit, "approach_xy_cm": [ax, ay], "pullback_x_cm": contact_x - ax,
            "tangent_slide_cm": slide_y, "final_xy_cm": [fx, fy]}
