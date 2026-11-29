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
