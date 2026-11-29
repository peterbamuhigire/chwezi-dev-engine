# Findings and source ownership

| Priority | Located gap and affected entrypoint | Evidence and decision |
|---|---|---|
| P1 | The Frontend Architecture opening asks for states and regression checks. Its handoff can end before the volunteer’s decision after a lost confirmation has actually been exercised. | U4 includes state copy and a working demo. Its observer could count reservations but could not tell whether an unprompted volunteer found the original receipt. Test a short recovery handoff. |
| P2 | A single complaint could trigger an expensive redesign. The existing Product Discovery route already asks for a decision and evidence. | U6 correctly defers broader changes. Leave Product Discovery unchanged and use the case as a counter-metric. |
| Open | Keyboard and assistive-technology behaviour throughout a live transaction, representative user performance and the actual reservation service. | Ask a named UX reviewer and the engineering system owner. Record the measured behaviour before production approval. |

The remaining service questions are whether another volunteer can retrieve the receipt and whether recovery returns the original reference across tabs. U6 still needs an ineligible service-desk case with a verified rule. The 13 December recheck belongs to the UX reviewer and service owner.
