# Evaluate a Swift consumer of the shared policy

On macOS with Xcode 16.4 and JDK 17, run `bash run.sh` here. The Gradle wrapper builds Kotlin frameworks for the current Mac and arm64 iOS Simulator. The Swift executable calls the exported Kotlin types with every shared fixture. It runs on macOS; the same Swift source is also compiled and linked for iOS Simulator. The script prints separate first build, incremental build, Swift compile and fixture execution times. Its temporary binaries live outside the checkout.

Compare this with the native Swift package?s fixture tests. A failed import or mismatching vector makes this experiment fail. The app itself keeps its native Swift policy so you can run the two approaches independently. An iPhone launch or touch, focus and lifecycle observation must come from the native app?s simulator trial.

## Observed comparison on 29 November 2026

The arm64 macOS run used Xcode 16.4 and Temurin 17.0.21.1 at `deccbf1a8e10395a471d123213049c36b5326af6`. Building the Mac and simulator frameworks took 104.56 s on the first Gradle invocation and 3.36 s on the unchanged repeat. Swift compilation/linkage took 6.09 s for the Mac executable and 2.70 s for arm64 iOS Simulator. The Mac executable passed 11/11 fixture calls without an interop error. The execution timer rounded to 0.00 s at its displayed precision. The iOS Simulator binary linked; the separately tested SwiftUI app uses its own native reducer. These are single build observations, not timing distributions. [Hosted compile and fixture log](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46227356312).

For these two tools and one rule, retain the native Swift implementation and Android’s small Kotlin rule. The checked consumer and shared vectors make discrepancies reproducible without adding a framework build to every iPhone change. Reconsider a shared binary if more rules diverge or change together. Compare fresh and incremental builds on the project’s actual CI runners then. Debugging and maintenance time on a larger app remain unmeasured.
