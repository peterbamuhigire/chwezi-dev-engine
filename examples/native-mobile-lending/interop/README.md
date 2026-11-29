# Evaluate a Swift consumer of the shared policy

On macOS with Xcode 16.4 and JDK 17, run `bash run.sh` here. The Gradle wrapper builds Kotlin frameworks for the current Mac and arm64 iOS Simulator. The Swift executable calls the exported Kotlin types with every shared fixture. It runs on macOS; the same Swift source is also compiled and linked for iOS Simulator. The script prints separate first build, incremental build, Swift compile and fixture execution times. Its temporary binaries live outside the checkout.

Compare this with the native Swift package?s fixture tests. A failed import or mismatching vector makes this experiment fail. The app itself keeps its native Swift policy so you can run the two approaches independently. An iPhone launch or touch, focus and lifecycle observation must come from the native app?s simulator trial.
