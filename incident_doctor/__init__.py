"""incident-doctor: an evidence gate for incident records.

An incident record is written once, under pressure, and read for years: by
the auditor who asks whether the control works, and by the engineer having
the same night a year later. Its numbers get typed from memory days later;
its action items carry no owner and no date; it closes because the incident
is over. Nothing checks, because a postmortem is prose. This makes it
checkable: exit 1 when a number has no source, an action item has no owner,
or a record closes over an open item."""

__version__ = "0.1.0"
