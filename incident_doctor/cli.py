"""Command line entry point.

    incident-doctor examples/ --root examples        # audit, exit 0 clean
    incident-doctor records/                         # every record under the path
    incident-doctor records/2026-11-18-outage.md     # one record, whatever its name
    incident-doctor --today 2026-12-26 records/      # judge overdue items as of a date
    incident-doctor --format json records/
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .checks import check, find_records, tally

RULE_WIDTH = 22   # the longest rule name, so the columns line up


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="incident-doctor",
        description="Evidence gate for incident records: every number sourced, "
                    "every action owned, dated and verifiable.")
    ap.add_argument("paths", nargs="+", help="record files or directories")
    ap.add_argument("--root", default=".",
                    help="where sources resolve (default: the current directory)")
    ap.add_argument("--today", default=date.today().isoformat(),
                    help="judge an open action item as overdue as of this date (YYYY-MM-DD)")
    ap.add_argument("--format", default="text", choices=["text", "json"])
    args = ap.parse_args(argv)

    try:
        today = date.fromisoformat(args.today)
    except ValueError:
        ap.error("--today must be a date written YYYY-MM-DD")
    for raw in args.paths:
        if not Path(raw).exists():
            print("cannot read %s" % raw, file=sys.stderr)
            return 2

    records = find_records(args.paths)
    if not records:
        print("no incident records found under the given path(s). A record is named "
              "YYYY-MM-DD-<slug>.md; a format without a filled-in record proves nothing.",
              file=sys.stderr)
        return 2

    findings = []
    for record in records:
        findings.extend(check(record, args.root, today))
    findings.sort(key=lambda f: (f.file, f.line, f.rule))
    closed, open_ = tally(records)

    if args.format == "json":
        print(json.dumps({"scanned": len(records), "root": str(Path(args.root).resolve()),
                          "today": today.isoformat(), "closed": closed, "open": open_,
                          "findings": [f.__dict__ for f in findings]}, indent=2))
    else:
        for f in findings:
            where = "%s:%d" % (f.file, f.line) if f.line else f.file
            print("%-*s %s" % (RULE_WIDTH, f.rule, where))
            print("%*s %s" % (RULE_WIDTH, "", f.detail))
        if findings:
            counts = {}
            for f in findings:
                counts[f.rule] = counts.get(f.rule, 0) + 1
            print("%d record(s) scanned, %d finding(s): %s"
                  % (len(records), len(findings),
                     ", ".join("%d %s" % (n, rule) for rule, n in sorted(counts.items()))))
        else:
            print("%d record(s) scanned, no findings: every number sourced, every action "
                  "owned, dated and verifiable (%d closed, %d open), overdue judged as of %s"
                  % (len(records), closed, open_, today.isoformat()))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
