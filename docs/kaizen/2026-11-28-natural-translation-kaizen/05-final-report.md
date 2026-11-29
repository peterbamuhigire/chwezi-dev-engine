# Final report

The existing UX writing entry keeps the independently tested placeholder,
plural, pseudo-localisation and exact-version review checks. The broad
drafting reference and frontend-architecture hook were rolled back in
`937ff80` because model grades declined on both splits. The remaining
feedback instructions serve engineering release acceptance.

Frozen tuning baseline was 96.96/100 raw and 65.00/100 published. The tested,
rejected prose moved the pooled blind tuning score from 96.83 to 96.03 and
held-out from 97.62 to 92.06. For Luganda, it moved tuning from 94.64 to 93.45
and held-out from 97.62 to 88.10. Protected placeholders stayed at zero
missing rows in both splits. The meaning dimension increased from 90.28
to 95.83 on tuning but fell from 100.00 to 88.89 on held-out. Independent
back-translation flagged one held-out candidate, up from zero. The
retained mechanical workflow was retested on the final route. Its pooled
tuning score moved from 96.00 to 95.80 and held-out from 97.62 to 95.24.
Luganda moved 91.57 to 92.76 on tuning and 97.62 to 92.86 on held-out.
The reviewer left four baseline and three candidate Luganda tuning
judgements unassessed. Held-out meaning fell from 100.00 to 88.89,
and back-translation flagged two held-out candidates, up from zero.
Protected placeholders had zero missing rows throughout. The workflow
stays for its tested release controls. This trial shows no draft-quality
uplift for the retained route. [Blinded comparison](blind-comparison.md).

Native review is `NOT ASSESSED: native review` for all three markets. The
[frozen trial](01-baseline-scorecard.md) records the source cases and baseline.
[Rejected comparison](blind-comparison-rejected.md) contains the discarded candidate scores. No external
reviewer was contacted. Production message-parser integration, supported
device rendering and hosted package installation remain unassessed.
The community inspector and private app check implement similar safeguards
with independently written code and fixtures. The owner decides whether
to maintain both as their interfaces evolve.
