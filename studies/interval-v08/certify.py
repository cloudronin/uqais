"""Generate deterministic boxes before audit."""
import json
import time
from pathlib import Path

from enclosure import design, enclose


def witnesses(a, b):
    return sorted({a, b} | {r for r in (2250, 2300, 4000) if a <= r <= b})


def main():
    start = time.monotonic()
    boxes = {}
    for a, b in design["finite"]+design["additional"]:
        if a < 200 or b > 50000:
            boxes[f"{a}-{b}"] = {"reason":"outside domain"}
            continue
        for x, y in [(a, b)]+[(r, r) for r in witnesses(a, b)]:
            key = f"{x}-{y}"
            if key not in boxes:
                try:
                    boxes[key] = enclose(x, y)
                except ArithmeticError as error:
                    boxes[key] = dict(reason=str(error))
    Path("boxes.json").write_text(json.dumps(boxes, allow_nan=False)+"\n")
    print("certification seconds", time.monotonic()-start)


if __name__ == "__main__":
    main()
