"""Verify a saved MovementValidation run with Python's standard library."""

import argparse
import hashlib
import json
from pathlib import Path
import re

import audit_unreal_angled_contact
import audit_unreal_directional_plane
import audit_unreal_movement_validation
import audit_unreal_offset_origin
import audit_unreal_wall_release
import audit_unreal_world_tick


SUITE = (
    ("Sequence", "telemetry.csv", 96, audit_unreal_movement_validation.audit),
    ("OffsetOrigin", "offset_origin_telemetry.csv", 84, audit_unreal_offset_origin.audit),
    ("DirectionalPlane", "directional_plane_telemetry.csv", 84, audit_unreal_directional_plane.audit),
    ("WorldTick", "world_tick_telemetry.csv", 192, audit_unreal_world_tick.audit),
    ("WallRelease", "wall_release_telemetry.csv", 48, audit_unreal_wall_release.audit),
    ("WorldTickHitch", "world_tick_hitch_telemetry.csv", 48, audit_unreal_world_tick.audit),
    ("AngledContactNormal", "angled_contact_normal_telemetry.csv", 56, audit_unreal_angled_contact.audit),
)
PREFIX = "MovementValidation.Collision."
RESULT = re.compile(
    r"LogAutomationController: Display: Test Completed\. Result=\{([^}]+)\} "
    r"Name=\{[^}]+\} Path=\{(" + re.escape(PREFIX) + r"[^}]+)\}"
)
CSV_DIRECTORY = Path("Saved/MovementValidation")


def verify(run):
    log_name = "UnrealAutomation.log"
    log = (run / log_name).read_text(encoding="utf-8-sig", errors="replace")
    expected = sorted(("Success", PREFIX + name) for name, _, _, _ in SUITE)
    queue = rf"LogAutomationCommandLine: Display: \.\.\.Automation Test Queue Empty {len(SUITE)} tests performed\."
    if sorted(RESULT.findall(log)) != expected or not re.search(queue, log):
        raise ValueError("Automation log does not report exactly one success for each suite test")

    tests = []
    details = {}
    for name, filename, expected_rows, audit in SUITE:
        relative = CSV_DIRECTORY / filename
        path = run / relative
        raw = path.read_bytes()
        rows = len(raw.splitlines()) - 1
        if rows != expected_rows:
            raise ValueError(f"{filename} has {rows} data rows, expected {expected_rows}")
        try:
            details[name] = audit(path, hitch=True) if name == "WorldTickHitch" else audit(path)
        except (KeyError, ValueError) as error:
            raise ValueError(f"{filename}: {error}") from error
        tests.append({
            "test": PREFIX + name, "csv": relative.as_posix(),
            "rows": rows, "sha256": hashlib.sha256(raw).hexdigest(),
        })

    receipt_path = run / "verification.json"
    has_receipt = receipt_path.is_file()
    if has_receipt:
        receipt = json.loads(receipt_path.read_bytes())
        if (receipt.get("schema_version") != 1 or receipt.get("automation_log") != log_name
                or receipt.get("tests") != tests):
            raise ValueError("Existing automation receipt disagrees with the log or telemetry")

    return {"passed": True, "checked_receipt": has_receipt, "automation_log": log_name,
            "total_rows": sum(test["rows"] for test in tests), "tests": tests, "audits": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="saved ValidationRun directory")
    args = parser.parse_args()
    try:
        result = verify(args.run)
    except (AttributeError, KeyError, OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
