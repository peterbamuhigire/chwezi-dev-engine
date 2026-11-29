# Open findings

| Owner | Remaining question | Decision trigger |
|---|---|---|
| Mobile performance owners | Which part of launch, scheduling, storage or rendering dominates under representative hardware and background load? | Before release, repeat the same three cold starts and ten reads on supported physical phones, add native profiling and assess the original agreed budgets. |
| Accessibility and product owners | Can a person using VoiceOver or TalkBack independently find a tool, recover the reservation and read the receipt? | Observe first-time and returning participants with large text, spoken output and system motion preferences. Record errors, assistance and time. |
| Backend and native owners | Can authenticated accounts edit a pickup window against current service revisions without overwriting changes? | Supply an explicit revision/merge contract, a real service test environment and native UI evidence before claiming transfer or production readiness. |
| Release owner | Are rollback compatibility, signing, privacy, store and production telemetry gates closed? | Hold release until the accountable owners supply these observations. |
| iPhone maintainer | Can a valid external link open the right tool after termination, and can the newly launched app reject an unknown ID? | On the supported iOS runtime, use an external caller, observe actual foreground entry and the resolved detail or rejection after consent, and preserve foreground recovery as a countercheck. |

Review by 13 December 2026, or earlier on a platform, build-tool, catalogue or service-contract change. The performance threshold and original failed results remain available for comparison.
