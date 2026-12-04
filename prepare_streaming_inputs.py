"""Extract and hash-check three streaming research inputs from a local ISO."""

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("output", type=Path, help="New directory outside the Git checkout")
    args = parser.parse_args()
    inputs = json.loads(Path(__file__).with_name("streaming_inputs.json").read_text())["inputs"]
    blobs = {}
    with args.iso.open("rb") as disc:
        for item in inputs:
            disc.seek(item["offset"])
            data = disc.read(item["size"])
            if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise SystemExit(f"Input mismatch for {item['file']}. Check the disc revision.")
            blobs[item["file"]] = data

    args.output.mkdir()
    for name, data in blobs.items():
        with (args.output / name).open("xb") as output:
            output.write(data)
    print(f"Verified and extracted {len(blobs)} inputs to {args.output}")


if __name__ == "__main__":
    main()
