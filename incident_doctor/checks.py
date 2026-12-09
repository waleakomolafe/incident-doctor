"""The rules.

Each one is a fact a machine can check. None of them can judge whether a
source is truthful; that stays the reviewer's job. The gate exists to make
that review possible instead of necessary twice.

A record is a markdown file named `YYYY-MM-DD-<slug>.md` with eight header
fields (`- Name: value` at the left margin) and four sections. Sources are
matched by shape (directory/file.ext), not by comma splitting: the prose
after a path may contain commas, and did.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

RECORD_FILE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+\.md$")
STATUSES = ("open", "closed")
DETECTORS = ("alert", "engineer", "customer", "audit")
FOUND_FROM_OUTSIDE = ("customer", "audit")
DETECTION_WORDS = re.compile(r"alert|detect|monitor", re.I)
HEADER_FIELDS = ("Status", "Severity by consequence", "Started (UTC)",
                 "Detected (UTC)", "Restored (UTC)", "Detected by",
                 "Emergency PRs", "Evidence")
TIMES = ("Started", "Detected", "Restored")
SECTIONS = ("Impact", "Timeline (UTC)", "Contributing factors", "Action items")
ACTION_COLUMNS = ("action", "owner", "due", "status", "verified by")
STAMP = "%Y-%m-%d %H:%M"
DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PATH_SHAPE = re.compile(r"(?:[\w.-]+/)+[\w.-]+\.[A-Za-z]+")
PR_REF = re.compile(r"^(#\d+|.*\/pull\/\d+.*)$")
IMPACT_EVIDENCE = re.compile(r"^\s+- Evidence:\s*(.*?)\s*$")
SEVERITY_MIN = 30    # "SEV-2" is five characters; a consequence needs a sentence
FACTORS_MIN = 2      # one factor is the trigger; the second is why it mattered


@dataclass
class Finding:
    rule: str
    file: str
    line: int      # 1-based; 0 when the finding is about the whole record
    detail: str


def is_record(path: Path) -> bool:
    return bool(RECORD_FILE.match(Path(path).name))


def find_records(paths) -> list:
    """Every record under the given files and directories, in order, once each.

    A file given directly counts whatever its name. Under a directory only
    files named like a record do, so a template or a README beside them is
    left alone, and so are hidden trees such as .git.
    """
    found = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for q in sorted(p.rglob("*.md")):
                if any(part.startswith(".") for part in q.parts):
                    continue
                if is_record(q):
                    found.append(q)
        elif p.suffix.lower() == ".md":
            found.append(p)
    return list(dict.fromkeys(found))


def _header(text, name):
    """(value, line number) of a `- Name: value` line at the left margin, with
    its indented continuation lines joined. (None, None) when it is absent."""
    lines = text.splitlines()
    for n, line in enumerate(lines):
        m = re.match(r"^- %s:[ \t]*(.*)$" % re.escape(name), line)
        if not m:
            continue
        value = m.group(1).strip()
        for following in lines[n + 1:]:
            if following.startswith("  ") and following.strip():
                value += " " + following.strip()
            else:
                break
        return value, n + 1
    return None, None


def _section(text, title):
    """(body, line number of the body's first line) of a `## Title` section."""
    lines = text.splitlines()
    for n, line in enumerate(lines):
        if re.match(r"^## %s[ \t]*$" % re.escape(title), line):
            body = []
            for following in lines[n + 1:]:
                if following.startswith("## "):
                    break
                body.append(following)
            return "\n".join(body), n + 2
    return None, None


def _table(body):
    """(line number inside the body, cells) of every table row."""
    return [(i, [c.strip() for c in line.strip().strip("|").split("|")])
            for i, line in enumerate(body.split("\n")) if line.lstrip().startswith("|")]


def _stamp(value):
    try:
        return datetime.strptime(value[:16], STAMP)
    except (ValueError, TypeError):
        return None


def _dangling(source, root: Path) -> str:
    """First path-shaped thing in `source` that is not a file under the root."""
    for p in PATH_SHAPE.findall(source):
        if not (root / p).exists():
            return p
    return ""


def _display(path: Path, root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return str(path)


def check(path, root=".", today=None) -> list:
    """Every finding in one record. `root` is where sources resolve; `today`
    is the date an open action item is judged overdue against."""
    path, root = Path(path), Path(root)
    today = today or date.today()
    findings = []

    def add(rule, line, detail):
        findings.append(Finding(rule, _display(path, root), line or 0, detail))

    text = path.read_text(encoding="utf-8", errors="replace")
    fields = {name: _header(text, name) for name in HEADER_FIELDS}
    bodies = {title: _section(text, title) for title in SECTIONS}

    for name, (value, _line) in fields.items():
        if value is None:
            add("missing-field", 0, "missing the '%s:' header field" % name)
    for title, (body, _top) in bodies.items():
        if body is None:
            add("missing-field", 0, "missing the '## %s' section" % title)
    order = []
    for title in SECTIONS:
        at = re.search(r"^## %s[ \t]*$" % re.escape(title), text, re.M)
        order.append(text.count("\n", 0, at.start()) if at else None)
    if None not in order and order != sorted(order):
        add("missing-field", min(order) + 1,
            "sections out of order: expected %s" % ", then ".join(SECTIONS))

    status, status_line = fields["Status"]
    detector, detector_line = fields["Detected by"]
    severity, severity_line = fields["Severity by consequence"]
    if status is not None and status not in STATUSES:
        add("bad-value", status_line,
            "Status %r is not from the fixed set %s" % (status[:30], STATUSES))
    if detector is not None and detector not in DETECTORS:
        add("bad-value", detector_line,
            "Detected by %r is not from the fixed set %s" % (detector[:30], DETECTORS))
    if severity is not None and len(severity) < SEVERITY_MIN:
        add("severity-label", severity_line,
            "the Severity by consequence is %d chars - a label says who was "
            "paged, not who was hurt" % len(severity))

    stamps = {}
    for label in TIMES:
        raw, line = fields[label + " (UTC)"]
        stamps[label] = _stamp(raw) if raw is not None else None
        if raw is not None and stamps[label] is None:
            add("clock", line, "%s (UTC) %r is not a UTC time (YYYY-MM-DD HH:MM)"
                % (label, raw[:20]))
    if all(stamps.values()) and not stamps["Started"] <= stamps["Detected"] <= stamps["Restored"]:
        add("clock", fields["Started (UTC)"][1],
            "times out of order (Started %s, Detected %s, Restored %s) - a record "
            "whose clock runs backwards is a wrong record"
            % tuple(stamps[k].strftime(STAMP) for k in TIMES))

    evidence, evidence_line = fields["Evidence"]
    if evidence is not None:
        missing = _dangling(evidence, root)
        if not evidence:
            add("dangling-source", evidence_line,
                "the Evidence field is empty - the record names no measurement")
        elif missing:
            add("dangling-source", evidence_line,
                "Evidence cites %s which is not a file under the root" % missing)

    prs, prs_line = fields["Emergency PRs"]
    if prs is not None:
        for ref in [p.strip() for p in prs.split(",") if p.strip()]:
            if prs.strip().lower() != "none" and not PR_REF.match(ref):
                add("emergency-pr", prs_line,
                    "Emergency PRs names %r which is not a pull request - the late "
                    "review of a change merged first must be findable from the record"
                    % ref[:40])

    for m in re.finditer(r"human error", text, re.I):
        add("human-error", text.count("\n", 0, m.start()) + 1,
            "says 'human error' - name the condition that made the action "
            "reasonable, not the person")
        break

    impact, top = bodies["Impact"]
    if impact is not None:
        lines = impact.split("\n")
        for i, line in enumerate(lines):
            if not line.strip() or not re.search(r"\d", line):
                continue
            if line.lstrip().startswith("- Evidence:"):
                continue  # a date inside a source is the source's own
            following = lines[i + 1] if i + 1 < len(lines) else ""
            m = IMPACT_EVIDENCE.match(following)
            if not m:
                add("number-without-source", top + i,
                    "Impact has a number without a source (%r) - a number without "
                    "a source is a guess" % line.strip()[:50])
                continue
            missing = _dangling(m.group(1), root)
            if missing:
                add("dangling-source", top + i + 1,
                    "Impact cites %s which is not a file under the root" % missing)

    timeline, top = bodies["Timeline (UTC)"]
    if timeline is not None:
        start_date = (fields["Started (UTC)"][0] or "")[:10]
        times = []
        rows = _table(timeline)[2:]
        for n, (i, cells) in enumerate(rows, 1):
            if len(cells) < 3:
                add("timeline", top + i,
                    "timeline row %d needs three cells: time, event, source" % n)
                continue
            full = cells[0] if " " in cells[0] else "%s %s" % (start_date, cells[0])
            when = _stamp(full)
            if when is None:
                add("timeline", top + i,
                    "timeline row %d time %r does not parse (HH:MM, or YYYY-MM-DD HH:MM)"
                    % (n, cells[0][:20]))
            else:
                times.append(when)
            if not cells[2]:
                add("timeline", top + i,
                    "timeline row %d names no source - an event with no source is a memory" % n)
        if times and times != sorted(times):
            add("timeline", top, "the timeline runs backwards")
        if stamps["Detected"] is not None and times and times[0] > stamps["Detected"]:
            add("timeline", top,
                "the timeline starts at %s, after detection at %s - it describes the "
                "response, not the incident"
                % (times[0].strftime("%H:%M"), stamps["Detected"].strftime("%H:%M")))
        if stamps["Restored"] is not None and times and times[-1] < stamps["Restored"]:
            add("timeline", top,
                "the timeline ends at %s, before the restore at %s - the record is "
                "missing its ending"
                % (times[-1].strftime("%H:%M"), stamps["Restored"].strftime("%H:%M")))

    factors, top = bodies["Contributing factors"]
    if factors is not None:
        bullets = re.findall(r"^\s*-\s+\S", factors, re.M)
        if len(bullets) < FACTORS_MIN:
            add("single-factor", top,
                "Contributing factors has %d bullet(s) - one factor is the trigger; the "
                "second is the condition that let it matter" % len(bullets))

    actions, top = bodies["Action items"]
    open_items = 0
    if actions is not None:
        rows = _table(actions)
        head = rows[0][1] if rows else None
        if head is None or tuple(c.lower() for c in head) != ACTION_COLUMNS:
            add("action", top, "Action items must be a table with the columns %s"
                % ", ".join(ACTION_COLUMNS))
        else:
            for n, (i, cells) in enumerate(rows[2:], 1):
                where = top + i
                if len(cells) != len(ACTION_COLUMNS):
                    add("action", where, "action %d has %d cells, expected %d"
                        % (n, len(cells), len(ACTION_COLUMNS)))
                    continue
                action, owner, due, state, verifier = cells
                if not owner:
                    add("action", where, "action %d has no owner - an action item without "
                        "an owner is a wish" % n)
                if not DATE_ONLY.match(due) or _stamp(due + " 00:00") is None:
                    add("action", where, "action %d due %r is not a date (YYYY-MM-DD)"
                        % (n, due[:20]))
                elif state == "open" and date.fromisoformat(due) < today:
                    add("overdue", where, "action %d is open and was due %s - an action item "
                        "past its due date with nothing changed is how the next incident "
                        "gets written" % (n, due))
                if state not in STATUSES:
                    add("action", where, "action %d status %r is not open or closed"
                        % (n, state[:20]))
                elif state == "open":
                    open_items += 1
                if not verifier:
                    add("action", where, "action %d has no verifier - say how you will know "
                        "it worked (a file under the root, or self)" % n)
                elif verifier != "self" and not PATH_SHAPE.search(verifier):
                    add("action", where, "action %d is verified by %r which is neither self "
                        "nor a file path" % (n, verifier[:40]))
                elif verifier != "self":
                    missing = _dangling(verifier, root)
                    if missing:
                        add("dangling-source", where, "action %d is verified by %s which is "
                            "not a file under the root" % (n, missing))
            if status == "closed" and open_items:
                add("closed-open", status_line,
                    "the record is closed but %d action item(s) are still open - a closure "
                    "nobody can check" % open_items)

    if detector in FOUND_FROM_OUTSIDE and actions is not None:
        done = [cells[0] for _i, cells in _table(actions)[2:] if cells and cells[0]]
        if not any(DETECTION_WORDS.search(a) for a in done):
            add("no-detection-action", detector_line,
                "found by %s and no action item changes detection - the next customer to "
                "notice will be the alert" % detector)

    findings.sort(key=lambda f: (f.line, f.rule))
    return findings


def tally(records) -> tuple:
    """(closed, open) by each record's Status line."""
    closed = open_ = 0
    for record in records:
        status, _line = _header(Path(record).read_text(encoding="utf-8", errors="replace"), "Status")
        if status == "closed":
            closed += 1
        else:
            open_ += 1
    return closed, open_
