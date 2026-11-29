# iPhone second trial

Wave one froze at `7b543d73ae1b9a18361ced7636d5630a4da92b78`. The recovered-reservation path uses an atomic app journal and an independent service ledger. The OS test terminates and relaunches the app while the Swift domain test compares the committed service receipt with the restored receipt and checks the count.

A reread of the first implementation found that catalogue filtering is synchronous, so there was no boundary where a delayed provider response could be exercised. Simply moving that filter behind an async provider would allow an older response to overwrite a newer one. The second implementation scopes search to one view task per query and verifies the request identity after the provider returns. A continuation-based trial releases the older drill result after the saw result with no timing sleeps. The duplicate-acknowledgement trial holds the first service call until the second arrives, returns the same persisted receipt twice, and asserts that exactly one record and one unchanged receipt remain.

The same 11-row shared fixture exercises the native Swift reducer and Kotlin rules. The Swift test repeats the 11 assertions 1,000 times in each of ten timing samples with fixtures parsed before timing. The malformed blank receipt vector exposed a missing validation in the first reducer. Wave two keeps the pending attempt on that reply. No Kotlin runtime is included in the SwiftUI app.

The iOS skill names VoiceOver focus and Dynamic Type as native iPhone responsibilities more clearly. On a reopened detail or after an uncertain check, the detail requests accessibility focus on its state heading. XCTest examines the semantic labels, while actual spoken order and focus remain a separate operator trial.

Primary sources checked 29 November 2026. Recheck on a change to the runner inventory, accessibility behaviour or selected SDK. Published runner inventory describes the expected environment. The hosted run records the actual environment.

- Scalable labels and reachable controls. [Apple accessibility HIG](https://developer.apple.com/design/human-interface-guidelines/accessibility).
- Simulator launch, termination and URL dispatch. [XCUIApplication](https://developer.apple.com/documentation/xcuiautomation/xcuiapplication).
- Custom scheme role and SwiftUI URL delivery. [Apple custom URL scheme guidance](https://developer.apple.com/documentation/xcode/defining-a-custom-url-scheme-for-your-app).
- Responsive cold-launch measurements. [XCTApplicationLaunchMetric](https://developer.apple.com/documentation/xctest/xctapplicationlaunchmetric).
- Runner Xcode and iOS runtime versions. [GitHub runner inventory](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-arm64-Readme.md).


## Published main outcome

At `93697982645c67b33bc44ca20155684370b0ef39`, the host-driven external checks passed on both iPhone simulator sizes. The valid link opened Hand saw from a cold launch after consent. A cold unknown link showed the catalogue and its error, while an unknown link delivered with Hand saw already open preserved the detail and showed the error. The separate fixture check preserved the existing reservation. The earlier failures and the rollback remain in the historical record. [Simulator evidence and timing limits](ios-simulator.md).

This run also repeated the 11 shared native Swift rules 1,000 times in each of ten timing samples. The median was 17.502 ms and the range was 16.770 to 20.304 ms, including the assertions. [Published main run and domain artifact](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46236351673).
