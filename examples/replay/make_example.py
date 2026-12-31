"""Write only fabricated inputs into a new directory."""
from pathlib import Path
from uqais.replay.pack import DATASETS, fabricate

if __name__ == "__main__":
    root = Path(__file__).parent / "packs"
    root.mkdir()
    for dataset in DATASETS:
        for name, data in fabricate(dataset).items():
            dest = root / dataset / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
