"""Build, run and audit the Unreal movement suite on macOS."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from verify_validation_run import SUITE, verify


def run(engine_root, project_dir):
    engine = engine_root.resolve() / "Engine"
    builder = engine / "Build/BatchFiles/RunUBT.sh"
    editor = engine / "Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    project = project_dir / "MovementValidation.uproject"
    for path in (builder, editor, project):
        if not path.is_file():
            raise FileNotFoundError(f"Expected file missing: {path}")

    saved = project_dir / "Saved"
    saved.mkdir(exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="ValidationRun-Mac-", dir=saved))
    print(f"Run directory {run_dir}", flush=True)

    build = ["bash", str(builder), "MovementValidationEditor", "Mac", "Development",
             f"-Project={project}", "-WaitMutex"]
    build_log = run_dir / "UnrealBuild.log"
    with build_log.open("wb") as log:
        subprocess.run(build, check=True, stdout=log, stderr=subprocess.STDOUT)

    command = [
        str(editor), str(project), "-unattended", "-NullRHI", "-nosplash", "-NoSound", "-nop4", "-stdout",
        f"-UserDir={run_dir}", f"-abslog={run_dir / 'UnrealAutomation.log'}",
        "-ExecCmds=Automation RunTests MovementValidation.Collision", "-TestExit=Automation Test Queue Empty",
    ]
    with (run_dir / "UnrealEditor.stdout.log").open("wb") as stdout, (
        run_dir / "UnrealEditor.stderr.log"
    ).open("wb") as stderr:
        subprocess.run(command, check=True, timeout=300, stdout=stdout, stderr=stderr)

    report = verify(run_dir)
    if len(report["tests"]) != len(SUITE):
        raise ValueError(f"Expected the current {len(SUITE)}-test suite")
    receipt = {
        "schema_version": 1, "build_skipped": False,
        "automation_log": report["automation_log"], "tests": report["tests"],
    }
    receipt_path = run_dir / "verification.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine_root", type=Path, help="Unreal install directory containing Engine")
    args = parser.parse_args()
    try:
        print(f"Verified run receipt {run(args.engine_root, Path(__file__).resolve().parents[1])}")
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
