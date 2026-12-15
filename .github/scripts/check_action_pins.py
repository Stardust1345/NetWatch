from __future__ import annotations

import re
import sys
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / "workflows"
ACTION_LINE = re.compile(r"^\s*uses:\s*([^\s#]+)", re.MULTILINE)
PINNED_ACTION = re.compile(r"^[^/@\s]+/[^@\s]+@[0-9a-f]{40}$")


def main() -> int:
    failures: list[str] = []
    for workflow in sorted(WORKFLOWS.glob("*.yml")):
        for action in ACTION_LINE.findall(workflow.read_text(encoding="utf-8")):
            if action.startswith("./"):
                continue
            if not PINNED_ACTION.fullmatch(action):
                failures.append(f"{workflow.relative_to(WORKFLOWS.parent.parent)}: {action}")

    if failures:
        print("Workflow actions must use full commit SHAs:", file=sys.stderr)
        print("\n".join(failures), file=sys.stderr)
        return 1
    print("All third-party workflow actions use full commit SHAs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
