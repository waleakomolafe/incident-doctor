# Incident record template

An incident record is read by two people: the auditor who asks whether the
control actually works, and the engineer who is having the same night a year
from now. Both are served by the same thing — every number carries the source
it was read from, and every action carries an owner, a date and the way it
will be checked.

This skeleton assumes those readers. Fill every bracket; delete nothing. A
line that cannot be filled honestly is a finding about the estate: write what
is true, and let the gate fail until it is fixed.

Structure rules (the gate in CI enforces what it can):

1. Times are UTC, and they are in order: Started, Detected, Restored. Local
   time in an incident record is how two timelines of one night disagree.
2. Severity is a consequence, not a label. Say who could not do what, for
   how long. "SEV-2" says who was paged.
3. "Detected by" is honest: alert, engineer, customer or audit. If the answer
   is customer or audit, at least one action item must change detection.
4. Every number in Impact sits under an `- Evidence:` line naming where it
   was read — a file in this repository (it must exist), or the record it was
   read from.
5. The timeline starts no later than detection and ends no earlier than the
   restore, and every row names its source. A timeline that starts at
   detection describes the response, not the incident.
6. Contributing factors are conditions, at least two of them. "Human error"
   is refused: name the condition that made the action reasonable.
7. Every action item has an owner, a due date, a status and a verifier. The
   verifier is `self` when the change is this repository's own content or
   history, otherwise a file in the evidence pack. An open item past its due
   date fails the gate. So does a closed record with an open item.
8. Emergency PRs names every pull request that was merged before it was
   reviewed — the escape hatch DR-0005 allows — so the late review can be
   found from the record.

Name the file `YYYY-MM-DD-<what-the-customer-experienced>.md`.

---

    ## INC-NNNN-NNN — <what the customer experienced, in one line>

    - Status: open | closed
    - Severity by consequence: <who could not do what, for how long>
    - Started (UTC): YYYY-MM-DD HH:MM
    - Detected (UTC): YYYY-MM-DD HH:MM
    - Restored (UTC): YYYY-MM-DD HH:MM
    - Detected by: alert | engineer | customer | audit
    - Emergency PRs: none | #NNN, #NNN
    - Evidence: <path in the evidence pack> — <what it shows>

    ## Impact

    - <what was affected, with the measured number>
      - Evidence: <where the number was read>

    ## Timeline (UTC)

    | time | event | source |
    |---|---|---|
    | HH:MM | <the event> | <log, query, ticket — or "this row is the finding"> |

    ## Contributing factors

    - <a condition, not a person>
    - <the condition that let it matter>

    ## Action items

    | action | owner | due | status | verified by |
    |---|---|---|---|---|
    | <the change> | <a role> | YYYY-MM-DD | open | <path in the evidence pack, or self> |
