import json
import shutil
from datetime import date
from pathlib import Path

import pytest

import defects
from incident_doctor import __version__, cli
from incident_doctor.checks import check, find_records, tally

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
EXAMPLE = EXAMPLES / defects.EXAMPLE
BROKEN = ROOT / "tests" / "fixtures" / "broken"
READ = date(2026, 12, 9)   # every due date in the example is before this


def one_defect(tmp_path, name):
    record = tmp_path / defects.EXAMPLE
    record.write_text(defects.apply(EXAMPLE.read_text(encoding="utf-8"), name), encoding="utf-8")
    return record


def test_version():
    assert __version__ == "0.1.0"


def test_the_example_is_clean():
    assert check(EXAMPLE, EXAMPLES, READ) == []


@pytest.mark.parametrize("name", sorted(defects.DEFECTS))
def test_each_broken_copy_fails_for_exactly_one_reason(tmp_path, name):
    findings = check(one_defect(tmp_path, name), EXAMPLES, READ)
    assert [f.rule for f in findings] == [defects.DEFECTS[name][1]], \
        [f.detail for f in findings]


@pytest.mark.parametrize("name", sorted(defects.DEFECTS))
def test_the_committed_copies_match_the_table(name):
    """CI runs the installed command on the committed files, so they must be
    the text the table describes."""
    assert (BROKEN / (name + ".md")).read_text(encoding="utf-8") == \
        defects.apply(EXAMPLE.read_text(encoding="utf-8"), name)


def test_the_table_has_more_copies_than_rules_and_every_rule_is_covered():
    rules = {rule for _edits, rule in defects.DEFECTS.values()}
    assert len(defects.DEFECTS) == 18
    assert len(rules) == 14
    assert rules == {
        "missing-field", "bad-value", "severity-label", "clock", "number-without-source",
        "dangling-source", "timeline", "human-error", "single-factor", "action", "overdue",
        "closed-open", "emergency-pr", "no-detection-action"}


def test_under_a_directory_only_dated_files_are_records(tmp_path):
    for name in ("TEMPLATE.md", "README.md", "notes.md"):
        (tmp_path / name).write_text("not a record\n", encoding="utf-8")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "2026-01-01-hidden.md").write_text("hidden\n", encoding="utf-8")
    dated = tmp_path / "2026-11-18-late.md"
    shutil.copy(EXAMPLE, dated)
    assert find_records([tmp_path]) == [dated]


def test_a_file_given_directly_is_checked_whatever_its_name(tmp_path):
    odd = tmp_path / "postmortem.md"
    shutil.copy(EXAMPLE, odd)
    assert find_records([odd, odd]) == [odd]
    assert check(odd, EXAMPLES, READ) == []


def test_sources_resolve_under_the_root(tmp_path):
    record = tmp_path / defects.EXAMPLE
    shutil.copy(EXAMPLE, record)
    findings = check(record, tmp_path, READ)   # a root that has no queries
    assert {f.rule for f in findings} == {"dangling-source"}
    assert len(findings) == 4   # the header's source, one number's source, two verifiers


def test_overdue_is_judged_as_of_a_date(tmp_path):
    record = tmp_path / defects.EXAMPLE
    record.write_text(EXAMPLE.read_text(encoding="utf-8")
                      .replace("- Status: closed", "- Status: open")
                      .replace("| settlement batch owner | 2026-11-25 | closed | self |",
                               "| settlement batch owner | 2026-12-25 | open | self |"),
                      encoding="utf-8")
    assert check(record, EXAMPLES, date(2026, 12, 24)) == []
    assert [f.rule for f in check(record, EXAMPLES, date(2026, 12, 26))] == ["overdue"]


def test_a_finding_names_the_line_it_is_about(tmp_path):
    record = one_defect(tmp_path, "f05-number-without-source")
    (finding,) = check(record, EXAMPLES, READ)
    assert record.read_text(encoding="utf-8").splitlines()[finding.line - 1] \
        .startswith("- The batch node's volume sat")


def test_tally():
    assert tally([EXAMPLE]) == (1, 0)


def test_cli_exit_codes_and_output(capsys, tmp_path):
    assert cli.main([str(EXAMPLES), "--root", str(EXAMPLES), "--today", "2026-12-09"]) == 0
    assert "1 record(s) scanned, no findings" in capsys.readouterr().out

    broken = BROKEN / "f01-missing-header-field.md"
    assert cli.main([str(broken), "--root", str(EXAMPLES), "--today", "2026-12-09"]) == 1
    out = capsys.readouterr().out
    assert "missing-field" in out and "missing the 'Detected by:' header field" in out

    assert cli.main([str(tmp_path / "nowhere")]) == 2
    assert cli.main([str(tmp_path)]) == 2            # a directory with no record in it
    capsys.readouterr()

    code = cli.main(["--format", "json", str(broken), "--root", str(EXAMPLES), "--today", "2026-12-09"])
    report = json.loads(capsys.readouterr().out)
    assert code == 1 and report["scanned"] == 1 and report["today"] == "2026-12-09"
    assert [f["rule"] for f in report["findings"]] == ["missing-field"]

    with pytest.raises(SystemExit):
        cli.main([str(broken), "--today", "yesterday"])
