# incident-doctor

[![selftest](https://github.com/waleakomolafe/incident-doctor/actions/workflows/selftest.yml/badge.svg)](https://github.com/waleakomolafe/incident-doctor/actions/workflows/selftest.yml)

An evidence gate for incident records. It reads a postmortem and fails the
build when a number in it has no source, an action item has no owner, or the
record closes over an open item.

| rule | what it flags |
|---|---|
| `missing-field` | one of the eight header fields or the four sections is absent, or the sections are out of order |
| `bad-value` | Status is not open or closed, or Detected by is not alert, engineer, customer or audit |
| `severity-label` | the Severity by consequence is too short to be a consequence: "SEV-2" says who was paged, not who was hurt |
| `clock` | a time does not parse, or Started, Detected and Restored are out of order |
| `number-without-source` | a line in Impact has a number and no source line under it |
| `dangling-source` | a source or a verifier is shaped like a path and is not a file under the root |
| `timeline` | a row has no source or its time does not parse; the timeline runs backwards, starts after detection, or ends before the restore |
| `human-error` | the record says "human error": a person is named where a condition belongs |
| `single-factor` | fewer than two contributing factors: one is the trigger, the second is why it mattered |
| `action` | an action item has no owner, no date, no status or no verifier |
| `overdue` | an open action item is past its due date |
| `closed-open` | the record is closed and an action item is still open |
| `emergency-pr` | Emergency PRs names a change that is not a pull request, so its late review cannot be found |
| `no-detection-action` | a customer or an audit found the incident, and no action item changes detection |

An incident record is written once, under pressure, and read for years: by
the auditor who asks whether the control works, and by the engineer having
the same night a year later. Its numbers get typed from memory days later.
Its action items carry no owner and no date. It closes because the incident
is over, not because the actions are done. Controls belong in the pipeline,
the same premise as
[drift-sentinel](https://github.com/waleakomolafe/drift-sentinel),
[pipeline-sentinel](https://github.com/waleakomolafe/pipeline-sentinel),
[slo-sentinel](https://github.com/waleakomolafe/slo-sentinel) and
[runbook-doctor](https://github.com/waleakomolafe/runbook-doctor), applied to
the postmortem.

## Install

    pip install .

## Use

    incident-doctor examples/ --root examples      # the records under a directory
    incident-doctor records/2026-11-18-outage.md   # one record, whatever its name
    incident-doctor --today 2026-12-26 records/    # judge overdue items as of a date
    incident-doctor --format json records/

A record is named `YYYY-MM-DD-<slug>.md`; `examples/TEMPLATE.md` in this
repository is the format to copy. Exit codes: 0 clean, 1 findings, 2 nothing
to read. Each finding names its rule, the file and the line.

The overdue rule is the only one that changes with the calendar: an open
action item turns the build red on its due date and keeps it red until it is
done, re-dated with a reason, or the record is reopened. `--today` fixes the
date, for a check that has to give the same answer tomorrow.

Put it in CI next to the lint job and an incident record stops rotting.

## Selftest

CI runs the test suite, then the doctor against this repository's own
example, then feeds it eighteen broken copies of that example and requires
each to fail for exactly one reason, because a copy with two defects proves
nothing about either. Then it audits this repo's workflows with
pipeline-sentinel. A gate that cannot fail protects nothing.

It is in use: [regulated-platform-samples](https://github.com/waleakomolafe/regulated-platform-samples)
checks its incident records with this doctor in CI, installed at a tag.

## Scope and limits

Markdown records only. Sources are matched by shape (`directory/file.ext`)
and must exist under `--root`, with forward slashes. A source that is prose
("the partner's email of 09:31") is accepted as written, because the tool
cannot know whether a sentence is truthful. That is the reviewer's job; the
gate exists to make that review possible instead of necessary twice. `self`
as a verifier is taken on trust: it says the change is the repository's own
content or history.

## License

MIT
