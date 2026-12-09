"""Write the broken copies CI feeds to the doctor.

    python tests/make_fixtures.py

Each copy is the worked example with one defect, from the table in
defects.py. Run this when the example or the table changes, and commit the
result.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import defects  # noqa: E402


def main():
    example = (ROOT / "examples" / defects.EXAMPLE).read_text(encoding="utf-8")
    out = ROOT / "tests" / "fixtures" / "broken"
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*.md"):
        if stale.stem not in defects.DEFECTS:
            stale.unlink()
    for name in defects.DEFECTS:
        (out / (name + ".md")).write_text(defects.apply(example, name), encoding="utf-8")
    print("wrote %d broken copies of %s into %s"
          % (len(defects.DEFECTS), defects.EXAMPLE, out.relative_to(ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
