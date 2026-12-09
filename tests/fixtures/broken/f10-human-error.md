## INC-2026-047 — The nightly settlement extract reached its clearing partner 47 minutes late

Worked example. It shows the format filled in. The incident, the times, the
counts and the pull request below are illustrative; only the format and the
rules it is held to are real.

- Status: closed
- Severity by consequence: one clearing partner received its settlement
  extract 47 minutes past the contractual deadline. No payment was lost; the
  partner's own end-of-day run was delayed by the same 47 minutes.
- Started (UTC): 2026-11-18 09:14
- Detected (UTC): 2026-11-18 09:31
- Restored (UTC): 2026-11-18 10:02
- Detected by: customer
- Emergency PRs: #214
- Evidence: queries/promql/volume-saturation-ratio.promql — read after the
  fact, it shows the batch node's volume crossing 0.90 used at 09:14 and
  staying there until the logs were cleared at 09:40. The expression was in
  the evidence pack as a weekly query. No alert ran it.

## Impact

- The extract was due at 09:15 and arrived at 10:02, which is 47 minutes late.
  - Evidence: the clearing partner's receipt log, line "file received 10:02:11"; the 09:15 deadline is clause 4 of the partner schedule.
- Detection took 17 minutes, and it came from the partner, not from the platform.
  - Evidence: this record's header, Started (UTC) against Detected (UTC), and the partner's email of 09:31.
- The batch node's volume sat at 0.90 used or above for 26 minutes.
  - Evidence: queries/promql/volume-saturation-ratio.promql
- One payment file was affected, holding 4,812 transactions. None was lost and none was sent twice.
  - Evidence: the extract tool's own reconciliation report, run at 10:03, counts in equal to counts out.

## Timeline (UTC)

| time | event | source |
|---|---|---|
| 08:30 | The nightly extract starts on the settlement batch node. | scheduler log |
| 09:14 | The node's volume reaches 0.90 used. The extract's temporary writes begin to stall. | queries/promql/volume-saturation-ratio.promql |
| 09:15 | The contractual deadline passes. Nothing alerts: no rule watches the deadline and no rule watches the volume. | this row is the finding |
| 09:31 | The clearing partner reports that the file has not arrived. | partner email |
| 09:40 | An engineer clears 41 GiB of unrotated logs on the node through an administrative session, outside the pipeline. PR #214, carrying the cleanup as a pipeline step, is opened and merged first. | PR #214; queries/kql/prod-change-outside-pipeline.kql |
| 10:02 | The extract is re-run and received by the partner. | partner receipt log |

## Contributing factors

- Human error: the engineer let the disk fill.
- The saturation expression was written, reviewed and filed in the evidence
  pack as a query to run weekly. It was never wired to an alert, so the one
  measurement that could have caught this ran only when somebody remembered.
- The 09:15 deadline lived in the partner's contract and in nobody's
  telemetry. The job had a start time and no finish-by time, so a stalled job
  looked the same as a slow one.
- The batch image wrote verbose logs with no rotation and no cap, and nothing
  measured the volume's growth. The disk had been filling for nineteen days.

## Action items

| action | owner | due | status | verified by |
|---|---|---|---|---|
| Alert when volume-saturation-ratio is above 0.85 for 10 minutes, on every batch node. | platform on-call lead | 2026-11-25 | closed | queries/promql/volume-saturation-ratio.promql |
| Fail the extract loudly if it has not finished by 09:00, fifteen minutes before the deadline. | settlement batch owner | 2026-11-25 | closed | self |
| Rotate the batch container's logs and cap them at 10 GiB. | platform on-call lead | 2026-12-02 | closed | queries/promql/volume-saturation-ratio.promql |
| Review PR #214 and link the review from this record, as DR-0005 requires of a change merged first. | platform on-call lead | 2026-11-19 | closed | self |
