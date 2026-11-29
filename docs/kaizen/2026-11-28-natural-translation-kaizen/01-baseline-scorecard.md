# Frozen translation baseline

Model-assessed, not native review. Raw tuning mean **96.96/100**. Published capped baseline **65.00/100**. Each item averages its assessed dimensions. Nulls are unassessed. This sample contains 36 tuning drafts. Three further source items per surface and locale were sealed for held-out comparison.

Each locale row in the fixture includes the English source, visible draft, seven scores, and the reviewer’s located issue or uncertainty. The second model received the source and target text without the generating workflow. Grading is a triage instrument for this sample.

- [catalogue-app tuning observations](../../../tests/fixtures/translation-trials/2026-11-28-natural-translation-kaizen/app/baseline.json). Frozen route input SHA-256 `45dde693dc798179817a1348acff2a622e4430fc373e703db1b7efbf845e4e5f`.

| Case | Market | Initial triage |
|---|---|---|
| app-menu | lg-UG | Meaning and market terminology. “Emirimu gyange” means “my jobs” and leaves open whether these are repairs the customer requested or jobs assigned to the viewer. |
| app-empty | lg-UG | Meaning and market terminology. “Tonnasaba kuddaabirizibwa” says the customer has yet to request a repair. It can be inaccurate when the customer has made a request and currently has no booking. |
| app-delete | lg-UG | Meaning and market terminology. The title and both actions use “okusaba” (request), which can identify a different record if repair requests and bookings are separate in the app. |
| app-onboard | lg-UG | Meaning and market terminology. “Saba okuddaabirizibwa” asks the customer to request a repair and leaves the booking action implicit. “Olabe wano omulimu we gutuuse” conveys checking progress here. |
| app-plural-noun | sw-TZ | Meaning and idiom. With 1 substituted, “Risiti 1 haipo” can read as “receipt number 1 is missing.” The source reports a quantity of missing receipts and supplies no receipt identifier. |
