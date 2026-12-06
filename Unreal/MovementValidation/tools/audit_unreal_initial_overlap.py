"""Check inward and outward sweeps from the authored shallow wall overlap."""

import csv
import math

from audit_unreal_movement_validation import require


FIELDS = (
    "scenario", "requested_dx_cm", "actor_before_x_cm", "actor_before_y_cm", "actor_before_z_cm",
    "actor_after_x_cm", "actor_after_y_cm", "actor_after_z_cm", "accepted_dx_cm", "initial_overlap",
    "mtd_x", "mtd_y", "mtd_z", "mtd_depth_cm", "movement_dot_mtd", "blocking_hit", "start_penetrating",
    "hit_time", "penetration_depth_cm", "normal_x", "normal_y", "normal_z",
    "impact_normal_x", "impact_normal_y", "impact_normal_z", "hit_wall", "final_overlap",
    "final_mtd_depth_cm",
)


def audit(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames or ()) == FIELDS, "Unexpected initial-overlap columns")
        rows = list(reader)
    require(sorted(row["scenario"] for row in rows) == ["inward", "outward"],
            "Expected one inward case and one outward case")
    results = {}
    for row in rows:
        name = row.pop("scenario")
        require(None not in row and None not in row.values(), f"{name} contains malformed telemetry")
        v = {column: float(value) for column, value in row.items()}
        require(all(map(math.isfinite, v.values())), f"{name} contains nonfinite telemetry")
        inward = name == "inward"
        expected_dx, expected_x = (4, 79) if inward else (-4, 75)
        start = tuple(v[f"actor_before_{axis}_cm"] for axis in "xyz")
        end = tuple(v[f"actor_after_{axis}_cm"] for axis in "xyz")
        require(v["requested_dx_cm"] == expected_dx and math.dist(start, (79, 0, 50)) < 0.001,
                f"{name} has the wrong start or request")
        require(math.dist(end, (expected_x, 0, 50)) < 0.001 and
                abs(v["accepted_dx_cm"] - (end[0] - start[0])) < 0.00001,
                f"{name} accepted the wrong movement")
        require(v["initial_overlap"] == 1 and abs(v["mtd_depth_cm"] - 2) < 0.25,
                f"{name} has the wrong initial depth")
        require(math.dist(tuple(v[f"mtd_{axis}"] for axis in "xyz"), (-1, 0, 0)) < 0.001 and
                abs(v["movement_dot_mtd"] - (-1 if inward else 1)) < 0.001,
                f"{name} has the wrong separation direction")
        flags = ("blocking_hit", "start_penetrating", "hit_wall", "final_overlap")
        require(all(v[flag] == int(inward) for flag in flags) and v["hit_time"] == int(not inward),
                f"{name} has the wrong contact flags or hit time")
        if inward:
            for field in ("penetration_depth_cm", "final_mtd_depth_cm"):
                require(abs(v[field] - v["mtd_depth_cm"]) < 0.25, f"{name} has the wrong {field}")
            for kind in ("normal", "impact_normal"):
                require(math.dist(tuple(v[f"{kind}_{axis}"] for axis in "xyz"), (-1, 0, 0)) < 0.001,
                        f"{name} has the wrong {kind}")
        results[name] = {"accepted_dx_cm": v["accepted_dx_cm"], "start_penetrating": inward,
                         "hit_time": v["hit_time"], "final_overlap": bool(v["final_overlap"])}
    return results
