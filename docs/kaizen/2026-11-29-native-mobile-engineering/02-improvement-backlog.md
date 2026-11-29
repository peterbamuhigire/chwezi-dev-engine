# Improvement decisions

| Priority | Observed risk | Owner | Smallest change and countercheck | Stop or rollback |
|---|---|---|---|---|
| P0 | A naïve transport retry after a service commit could issue a second reservation. | Android and iOS maintainers | Persist the intent first, replay it after process loss and check the service identity. Challenge wrong-tool and duplicate replies. | Hold the candidate on conflicting receipts or duplicate reservations. Preserve the durable intent for the previous client. |
| P1 | Discovery and binary integration lacked comparative evidence. | Mobile skill maintainers | Run the two native experiences and the same rule fixtures, measure framework compilation and check the entire discovery catalogue. | Keep separate native hosts while bridge benefits are uncertain; retain fixtures when revisiting implementation. |
| P1 | Visual and timing defects surfaced only on native runs. | Native app owners | Inspect compact and larger screens, long text, accessible controls, process recovery and timings against fixed budgets. | Keep missed budgets and participant/device gaps open; roll back a proposed optimization if the task or evidence regresses. |

The owner rechecks on 13 December 2026 or earlier if the service, mobile SDK or catalogue changes. The judged result is in the [experiment record](03-experiment-log.md).
