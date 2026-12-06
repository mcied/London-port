"""Verify a saved MovementValidation run with Python's standard library."""

import argparse
import hashlib
import json
from pathlib import Path
import re

import audit_unreal_angled_contact
import audit_unreal_analog_input
import audit_unreal_analog_sweep
import audit_unreal_directional_plane
import audit_unreal_initial_overlap
import audit_unreal_movement_validation
import audit_unreal_oblique_slide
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
    ("InitialOverlap", "initial_overlap_telemetry.csv", 2, audit_unreal_initial_overlap.audit),
    ("ObliqueSlide", "oblique_slide_telemetry.csv", 1, audit_unreal_oblique_slide.audit),
    ("AnalogInput", "analog_input_telemetry.csv", 10, audit_unreal_analog_input.audit),
    ("AnalogSweep", "analog_sweep_telemetry.csv", 30, audit_unreal_analog_sweep.audit),
)
PREFIX = "MovementValidation.Collision."
VALID_SUITE_SIZES = (4, 5, 6, 7, 9, 10, 11)
RESULT = re.compile(
    r"LogAutomationController: Display: Test Completed\. Result=\{([^}]+)\} "
    r"Name=\{[^}]+\} Path=\{(" + re.escape(PREFIX) + r"[^}]+)\}"
)
QUEUE = re.compile(r"LogAutomationCommandLine: Display: \.\.\.Automation Test Queue Empty (\d+) tests performed\.")
ENGINE_VERSION = re.compile(r"LogInit: Engine Version: ([^\r\n]+)")
PLATFORM = re.compile(r"LogInit: OS: (Windows|macOS|Mac OS X|Mac OS|Linux)", re.IGNORECASE)
CSV_DIRECTORY = Path("Saved/MovementValidation")


def verify(run):
    log_name = "UnrealAutomation.log"
    log_bytes = (run / log_name).read_bytes()
    log = log_bytes.decode("utf-8-sig", errors="replace")
    counts = [int(count) for count in QUEUE.findall(log)]
    if len(counts) != 1 or counts[0] not in VALID_SUITE_SIZES:
        raise ValueError("Automation log does not report a supported completed suite")
    suite = SUITE[:counts[0]]
    expected = sorted(("Success", PREFIX + name) for name, _, _, _ in suite)
    if sorted(RESULT.findall(log)) != expected:
        raise ValueError("Automation log does not report exactly one success for each suite test")

    tests = []
    details = {}
    for name, filename, expected_rows, audit in suite:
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
    build_skipped = None
    if has_receipt:
        receipt = json.loads(receipt_path.read_bytes())
        if (receipt.get("schema_version") != 1 or receipt.get("automation_log") != log_name
                or receipt.get("tests") != tests):
            raise ValueError("Existing automation receipt disagrees with the log or telemetry")
        build_skipped = receipt.get("build_skipped")

    engine_version = ENGINE_VERSION.search(log)
    platform = PLATFORM.search(log)
    return {"passed": True, "checked_receipt": has_receipt, "automation_log": log_name,
            "engine_version": engine_version[1].strip() if engine_version else None,
            "platform": platform[1] if platform else None,
            "log_sha256": hashlib.sha256(log_bytes).hexdigest(), "build_skipped": build_skipped,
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
