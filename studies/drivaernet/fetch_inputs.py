"""Retrieve the small public inputs, including the 5k samples. No meshes or credentials."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from prepare import HERE, SOURCES, verify


def downloads():
    info = json.loads((HERE / "input_checks.json").read_text())
    for split, source in info["official_splits"].items():
        # Pinned upstream files are byte-identical to the authors' Hugging Face copies.
        url = source["url"].replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
        yield split + ".txt", url, SOURCES["splits"][split]
    for name, meta in SOURCES["truth"].items():
        yield name + ".csv", meta["url"], meta
    for name, meta in SOURCES["model"].items():
        yield name, meta["url"], meta
    samples = SOURCES["samples"]
    base = f"https://raw.githubusercontent.com/cloudronin/uqais/{samples['commit']}/{samples['path']}"
    for name, meta in samples["files"].items():
        yield "samples/" + name, base + "/" + name, meta


def fetch(folder):
    folder = folder.resolve()
    if folder.is_relative_to(HERE.parents[1]):
        raise ValueError("Choose a cache outside the checkout.")
    for name, url, meta in downloads():
        dest = folder / name
        if dest.exists():
            verify(dest, meta)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            path = Path(tmp)/"file"
            subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--retry", "2",
                            "--max-time", "180", "--max-filesize", str(meta["bytes"]),
                            "--output", str(path), url], check=True)
            verify(path, meta).rename(dest)
        print("Verified", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    fetch(parser.parse_args().directory)
