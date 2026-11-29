# iPhone simulator trial

## Wave one

GitHub Actions tested `7b543d73ae1b9a18361ced7636d5630a4da92b78` on arm64 macOS 15.8.2 (24H232), Xcode 16.4 (16F6), Swift 6.1.2 and iOS 18.5 (22F77). The job took 14m 13s and exported the environment inventory, Swift and Xcode logs, both result bundles, screenshots and timing attachments. [Hosted wave-one run and artifacts](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46225937392).

| Trial | Observation |
| --- | --- |
| Native build and install | ToolLibrary and ToolLibraryUITests built and ran on both simulated targets. The compact run took 316.50 s including build and test. The subsequent larger run reused the build cache and took 234.71 s. |
| Domain | 4/4 tests passed, including corrupt-journal restraint, one service record and original receipt after reconstruction, unavailable tool and wrong-item acknowledgement. |
| UI on iPhone SE (3rd generation) | 3/4 tests passed. Search, empty results, selection, reserve, receipt and back passed. Lost response, app termination, recovery and second app termination passed. The large-text test attempted to read the disappeared reserve button after submitting. |
| UI on iPhone 16 Plus | 3/4 tests passed, with the same failed test assertion and the same three passes. |
| Rendered default size | Both sizes showed the tool result, detail and status hierarchy. The compact keyboard left the result reachable. The pending screen presented Check reservation instead of Reserve. The larger receipt wrapped the reference across two lines without clipping. A missing decorative SF symbol left a blank catalogue gutter and detail badge. |

Manifest IDs `01-search` through `05-recovered` identify explicit image attachments. Other attachments include XCTest failure screenshots and native result metadata. Attachment `timing-milliseconds` stores the exact timings below. The app used two synthetic items and a local service double. The cold observations terminated the process between samples while leaving the simulator running.

| Target | Cold launch to saved reservation, n=3 | Tap saved reservation to visible receipt, n=10 |
| --- | --- | --- |
| Compact | 4,297.56 ms median (4,180.78–5,036.13) | 1,849.59 ms median (1,772.58–2,264.88) |
| Larger | 4,491.23 ms median (4,415.25–4,727.98) | 1,938.87 ms median (1,841.75–2,349.44) |

The XCTest wall-clock observations exceeded the provisional limits of 2,500 ms and 500 ms on both simulator sizes. They include launch and interaction synchronization in XCTest. App-only render latency, physical-device frame pacing and hardware launch are NOT_ASSESSED.

## Wave two before the visual and transfer rerun

Hosted job `46226695003` ran `b3d8b23175b02eeebb917d976d6502b191b0bdbb` in 12m 06s. The SwiftPM step failed during compilation because its implicit macOS target fell below the availability of `Task.isCancelled`. The iOS target already had an explicit deployment floor and the simulator step ran independently. All 5 UI checks passed on each phone, including the corrected maximum Dynamic Type check, reopen with original receipt, and distinct second intent with two available tools. Xcode took 294.64 s on the compact trial and 174.19 s on the larger trial. The host-side target is now explicit in `Package.swift`. [Hosted wave-two run and artifacts](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46226695003).

| Target | Cold launch to saved reservation, n=3 | Tap saved reservation to visible receipt, n=10 |
| --- | --- | --- |
| Compact | 4,539.88 ms median (3,754.81 to 5,183.95) | 1,851.92 ms median (1,794.24 to 2,008.47) |
| Larger | 3,837.50 ms median (3,623.68 to 4,200.74) | 1,788.13 ms median (1,747.32 to 1,837.49) |

On the compact maximum-text screen, a scroll exposed all characters of the long reference. The larger screen showed the expanded title, collection instructions and the beginning of the reference. XCTest found the complete accessibility label and checked action target heights before tapping the controls. Spoken order, announcements and focus handoff with VoiceOver still need an operator.

The visual change removes the empty icon gutter and badge. The wave-one image records the defect. [Before image](ios-screens/wave-one-compact-detail.png). The timing file preserves raw wall samples from both waves. [Timing CSV](ios-timings.csv).

## Post-repair visual and transfer trial

GitHub Actions checked out `8f353034aa1ea2e2250f84394c0e110abc0aa6b8`. The native Swift package built in 20.76 s and passed 9/9 domain tests. The result includes one service record after concurrent acknowledgement replay, stale search suppression, refusing a separate attempt for an already reserved drill, the 11 shared rules and rejecting unknown or write-like tool URLs. [Hosted visual and transfer run with domain artifact](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46228659671).

The 11 shared Swift assertions took 17.948 ms median across 10 samples of 1,000 fixture passes, including assertion overhead. The full range was 17.248 to 29.928 ms. The raw elapsed milliseconds were 17.247708, 17.490750, 19.607292, 29.927708, 19.320750, 21.140875, 17.753292, 18.142417, 17.339333 and 17.747625. These measurements describe the Mac runner, Swift fixture and assertion loop only.

The job took 16m 27s. Xcode took 371.49 s on compact and 352.22 s on larger. Both simulators passed 6/7 UI tests. The transfer test proved a cold reopen and stable receipt through the deterministic debug entry. The separate OS-dispatch assertion for the known link looked only for Hand saw, which remained visible in the catalogue with the detail screen unopened. The unknown-link alert also failed to appear. The compact log showed a second automation launch when XCTest was asked to open the invalid URL while the previous process was foregrounded. The failure was retained. The next trial checks detail-only information after a valid OS link, rejects unknown IDs in separate cold and foreground-invocation checks, and records direct simulator delivery with before and after process IDs.

The screenshots show the cleaned-up title and stronger description text, an available action without the empty symbol, and the long reference after scrolling at the largest text size. [Compact detail before](ios-screens/wave-one-compact-detail.png) and [compact detail after](ios-screens/compact-detail.png).

- Compact journey. [Search](ios-screens/compact-search.png), [reserve](ios-screens/compact-detail.png), [receipt](ios-screens/compact-receipt.png).
- Larger journey. [Search](ios-screens/large-search.png), [reserve](ios-screens/large-detail.png), [receipt](ios-screens/large-receipt.png).
- Recovery. [Pending](ios-screens/compact-pending.png), [recovered](ios-screens/compact-recovered.png).
- Largest text size. [Compact](ios-screens/compact-maximum-text.png), [larger](ios-screens/large-maximum-text.png).

| Target | XCTest launch to saved reservation, n=3 | XCTest tap to receipt, n=10 | Apple responsive first frame, n=3 |
| --- | --- | --- | --- |
| Compact | 4,315.90 ms median (4,266.69 to 4,351.86) | 1,856.86 ms median (1,804.15 to 2,351.50) | 2,668.64 ms median (1,968.37 to 2,930.82) |
| Larger | 4,424.58 ms median (4,173.45 to 4,698.58) | 1,833.89 ms median (1,759.69 to 1,946.83) | 1,825.74 ms median (1,572.99 to 2,733.10) |

XCTest wall times include UI synchronization. Apple's first-frame responsive metric isolates platform launch timing and still found two compact samples and one larger sample above the cold-launch budget. App-only receipt render and physical-device interactions remain unmeasured. [Raw timing CSV](ios-timings.csv).

## Native system confirmation countercase

Hosted run `46230240339` tested product revision `d37fc0e183457046ef71461d1f507860181e7714`. The domain suite passed 9/9, then both phone sizes passed 6/8 UI tests. The lifecycle test verified the pending catalogue row, and the reservation test verified the confirmed row. The two remaining tests failed when checking the expected SwiftUI state through unconfirmed OS links. [Hosted countercase](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46230240339).

Direct `simctl openurl` captures showed the OS's "Open in Tool library?" confirmation over SpringBoard for the cold link and over the app for the foreground link. The OS prompt awaited a tap on Open. The return status and the same process IDs recorded before and after the foreground request did not establish URL delivery. [Cold prompt](ios-screens/pre-consent-compact-link-detail.png) and [foreground prompt](ios-screens/pre-consent-compact-link-unavailable.png).

The next XCTest attempted to handle the normal iOS confirmation. It identifies this app's alert in SpringBoard, records the prompt, taps Open, and only then inspects the app's unique saw-detail text or unknown-link message. The deterministic cold launch still checks preservation of the existing synthetic receipt. This separates app route parsing and journal integrity from the visible OS consent step.

Hosted run `46232229017` at `c3f1eeda775f4673d927fd315d9b524dd2997ca5` passed 9/9 domain tests and 6/8 UI tests on each phone. Neither failing test found the system confirmation through `XCUIApplication.open`, and neither reached the required app state. The failed attempt remains part of the record. [XCTest launcher trial](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46232229017).

The host-driven test uses a unique test-runner token and a request file in one simulator's private test container. A Mac-side process accepts only the saw and missing-item fixture IDs. It calls `simctl openurl` and returns an acknowledgement to XCTest. XCTest looks for this app's consent dialog and observes the app state after accepting the request. The workflow runs the two external cases on the compact phone before using the same build to run both full suites. The host counts one successful valid request and two successful unknown requests to detect silently skipped tests. [Apple test-runner environment variables](https://developer.apple.com/documentation/xcode/environment-variable-reference).

## Direct external delivery on compact iPhone

Run `46233927409` at `4bd9ce686722f8c3ea9ee480d485331399e556bf` passed all 9 domain checks. The focused simulator suite passed 1 of 2 tests. The host delivered an unknown ID while Hand saw was displayed. The app rendered the dismissible rejection and retained the saw title and detail-only description. The valid cold request reached SpringBoard, showed the Open confirmation, and XCTest tapped Open. The test timed out looking for the detail title. The recording remained on SpringBoard in its last available frames, so that attempt never established that the app had foregrounded. The compact preflight stopped the full matrix and retained the logs and screenshots. [Hosted external delivery trial](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46233927409).

The next build records whether iOS made the target foreground, whether the scene connection received a URL, and whether the app selected or rejected a route after the journal restoration. [Verified foreground rejection](ios-screens/compact-foreground-unknown-link.png).

## Cold-launch disposition

The bounded lifecycle experiment at `a29bf01f2f4a541a00330b7fbbaa5c9aa9ba840a` passed the host domain step. Its compact external preflight ran two tests and passed neither. The cold attempt stalled in an application snapshot for 286 seconds. The foreground attempt also timed out finding the saw detail, and the dispatcher recorded one known and zero unknown requests. This experiment did not establish cold launch or URL routing and disrupted the foreground check that had previously passed. [Lifecycle experiment and retained logs](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46234863312).

The SwiftUI product files return to their observed foreground behaviour at `d37fc0e`. The host diagnostic is retained. CI fails if the expected external requests are absent and still runs both complete UI suites after a failed compact probe. The earlier compact foreground rejection remains verified. Cold OS reopening after user confirmation remained a release hold at this stage. The deterministic cold fixture validates the same route parser and unchanged local receipt independently. Physical-device performance, VoiceOver reading order and focus, and representative user operation remain NOT_ASSESSED.

## Published main verification

Hosted run `46236351673` passed on `93697982645c67b33bc44ca20155684370b0ef39`. Its macOS arm64 runner used Xcode 16.4 (16F6), Swift 6.1.2 and iOS 18.5 (22F77). All 9 Swift domain tests passed. The compact transfer preflight passed 2/2 UI tests, followed by 9/9 UI tests on iPhone SE (3rd generation) and 9/9 on iPhone 16 Plus. Each of these three executions logged one successful `saw-02` request and two successful `missing` requests through `simctl openurl`. Total hosted job time was 14m 01s. [Published main run and artifacts](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46236351673).

After actual iOS confirmation in the compact preflight and the larger full suite, the valid cold link opened **Tool details** for Hand saw, with the detail-only description visible. The cold unknown link opened the catalogue and showed **Tool link unavailable**. A second unknown link delivered with Hand saw already open showed the same error and preserved the detail. The separate cold fixture test also verified the existing receipt after relaunch.

| Simulator | Cold valid link | Cold unknown link | Foreground unknown link |
| --- | --- | --- | --- |
| iPhone SE (3rd generation) | [Hand saw detail](ios-screens/main-compact-cold-link-detail.png) | [Catalogue and rejection](ios-screens/main-compact-cold-link-unavailable.png) | [Detail and rejection](ios-screens/main-compact-foreground-link-unavailable.png) |
| iPhone 16 Plus | [Hand saw detail](ios-screens/main-large-cold-link-detail.png) | [Catalogue and rejection](ios-screens/main-large-cold-link-unavailable.png) | [Detail and rejection](ios-screens/main-large-foreground-link-unavailable.png) |

The compact preflight also captured the native consent prompt before the tap on Open. [iOS confirmation](ios-screens/main-compact-cold-link-consent.png).

| Simulator | XCTest launch to saved reservation, n=3 | XCTest tap to receipt, n=10 | Apple responsive first frame, n=3 |
| --- | --- | --- | --- |
| iPhone SE (3rd generation) | 3,445.56 ms (3,386.33 to 3,570.15) | 1,790.83 ms (1,743.52 to 1,921.42) | 1,449.03 ms (1,307.42 to 1,577.56) |
| iPhone 16 Plus | 3,654.95 ms (3,581.99 to 3,764.95) | 1,759.86 ms (1,716.24 to 1,957.59) | 2,768.84 ms (1,946.12 to 2,941.83) |

Every XCTest wall-time sample exceeded its provisional budget of 2,500 ms for cold launch or 500 ms for opening the receipt. All three compact responsive-first-frame samples met 2,500 ms. Two of three larger samples exceeded it. XCTest wall times include synchronisation. App-only receipt rendering, signed physical-device performance, and manual VoiceOver reading order and focus remain NOT_ASSESSED. This run clears the earlier cold-link hold for the tested simulator configuration. [Raw timing CSV](ios-timings.csv).
