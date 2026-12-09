"""One defect per fixture.

Each entry is the worked example with edits that add exactly one defect, and
the rule the single finding must carry. The test suite builds each copy from
this table, and checks that the copies committed under tests/fixtures/broken
are the same text, because CI runs the installed command on those files.
"""

EXAMPLE = "2026-11-18-settlement-extract-late.md"

# name -> (edits, rule). An edit is (text in the example, what replaces it);
# the text must occur exactly once.
DEFECTS = {
    "f01-missing-header-field": (
        [("- Detected by: customer\n", "")], "missing-field"),
    "f02-status-not-in-set": (
        [("- Status: closed", "- Status: resolved")], "bad-value"),
    "f03-severity-is-a-label": (
        [("- Severity by consequence: one clearing partner received its settlement\n"
          "  extract 47 minutes past the contractual deadline. No payment was lost; the\n"
          "  partner's own end-of-day run was delayed by the same 47 minutes.\n",
          "- Severity by consequence: SEV-2\n")], "severity-label"),
    "f04-times-out-of-order": (
        [("- Detected (UTC): 2026-11-18 09:31", "- Detected (UTC): 2026-11-18 09:05")],
        "clock"),
    "f05-number-without-source": (
        [("  - Evidence: queries/promql/volume-saturation-ratio.promql\n", "")],
        "number-without-source"),
    "f06-evidence-dangling": (
        [("- Evidence: queries/promql/volume-saturation-ratio.promql \u2014 read after the",
          "- Evidence: queries/promql/volume-growth-ratio.promql \u2014 read after the")],
        "dangling-source"),
    "f07-timeline-runs-backwards": (
        [("| 09:31 | The clearing partner reports", "| 09:45 | The clearing partner reports")],
        "timeline"),
    "f08-timeline-row-without-source": (
        [("batch node. | scheduler log |", "batch node. |  |")], "timeline"),
    "f09-timeline-starts-after-detection": (
        [("| 08:30 | The nightly extract starts on the settlement batch node. | scheduler log |\n"
          "| 09:14 | The node's volume reaches 0.90 used. The extract's temporary writes begin to stall. | queries/promql/volume-saturation-ratio.promql |\n"
          "| 09:15 | The contractual deadline passes. Nothing alerts: no rule watches the deadline and no rule watches the volume. | this row is the finding |\n"
          "| 09:31 | The clearing partner reports that the file has not arrived. | partner email |\n",
          "")], "timeline"),
    "f10-human-error": (
        [("## Contributing factors\n\n",
          "## Contributing factors\n\n- Human error: the engineer let the disk fill.\n")],
        "human-error"),
    "f11-single-factor": (
        [("- The 09:15 deadline lived in the partner's contract and in nobody's\n"
          "  telemetry. The job had a start time and no finish-by time, so a stalled job\n"
          "  looked the same as a slow one.\n"
          "- The batch image wrote verbose logs with no rotation and no cap, and nothing\n"
          "  measured the volume's growth. The disk had been filling for nineteen days.\n",
          "")], "single-factor"),
    "f12-action-without-verifier": (
        [("| platform on-call lead | 2026-12-02 | closed | queries/promql/volume-saturation-ratio.promql |",
          "| platform on-call lead | 2026-12-02 | closed |  |")], "action"),
    # Two edits, one defect: the item is open and overdue in a record that is
    # itself open, so the overdue line is the only finding.
    "f13-open-item-past-due": (
        [("- Status: closed", "- Status: open"),
         ("| settlement batch owner | 2026-11-25 | closed | self |",
          "| settlement batch owner | 2020-01-01 | open | self |")], "overdue"),
    "f14-closed-over-open-item": (
        [("| settlement batch owner | 2026-11-25 | closed | self |",
          "| settlement batch owner | 2999-01-01 | open | self |")], "closed-open"),
    "f15-emergency-pr-unlinked": (
        [("- Emergency PRs: #214", "- Emergency PRs: the cleanup merged first")],
        "emergency-pr"),
    "f16-customer-found-no-detection-action": (
        [("| Alert when volume-saturation-ratio is above 0.85",
          "| Page the on-call when volume-saturation-ratio is above 0.85")],
        "no-detection-action"),
    "f17-verifier-dangling": (
        [("| 2026-11-25 | closed | queries/promql/volume-saturation-ratio.promql |",
          "| 2026-11-25 | closed | queries/promql/saturation-ratio.promql |")],
        "dangling-source"),
    "f18-due-not-a-date": (
        [("| platform on-call lead | 2026-12-02 | closed |",
          "| platform on-call lead | next sprint | closed |")], "action"),
}


def apply(example, name):
    """The example with one fixture's edits; refuses an edit that no longer fits."""
    text = example
    for old, new in DEFECTS[name][0]:
        if text.count(old) != 1:
            raise ValueError("%s: the worked example no longer contains %r exactly once"
                             % (name, old[:60]))
        text = text.replace(old, new)
    return text
