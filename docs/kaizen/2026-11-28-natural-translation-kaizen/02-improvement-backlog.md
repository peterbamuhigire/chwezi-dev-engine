# Improvement backlog

| Priority and observed item | Cause | Smallest reversible change and check |
|---|---|---|
| P0 `app-count`, `app-plural-noun` | The translated count can refer to equipment or receipt No. 1 instead of a quantity of repairs or receipts. | Make the noun and count domain part of the UX writing brief. Validate source arguments and exact forms with runtime locale data. Preserve the English fixture and an explicit French zero path. |
| P0 `app-empty`, `app-delete`, `app-onboard` | Booking language assumes a request is the same object as a reservation. | Add a meaning check at the existing copy entry and frontend handoff. Compare the same state actions and destructive consequences. |
| P1 `app-menu`, `app-name`, `app-push` | Literal phrasing can hide the customer context or collection status. Save and receipt terminology need the intended market. | Write with screen context and run the standalone reading pass. Keep each disputed key unsigned. Remove the new reference route if the held-out test shows meaning loss. |
| P2 `app-display` | Locale support varies by platform and by service. | Probe each deployment runtime. Check date, currency, collation and rendering with real text before release. |

The candidate language guidance for P0 and P1 did not meet the held-out
counter-metric and was rolled back. Mechanical checks passed independently.
Revisit the wording with fresh material and a qualified market reviewer.
