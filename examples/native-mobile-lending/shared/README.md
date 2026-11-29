# Portable reservation policy

One Kotlin state transition turns a pending attempt and matching service reply into a durable result. A stale attempt, wrong tool, missing reference, or repeat reply leaves the original state unchanged. The policy has no Android, Swift, networking, or persistence calls. Android consumes its JVM artifact. The Android and iPhone implementations can agree on behavior through the [golden vectors](reservation-vectors.psv).

From the neighboring [Android build](../android/README.md), run `./gradlew :shared:jvmTest` (`.\gradlew.bat` on Windows). Each vector starts in the named state, uses attempt `attempt-a` and tool `drill-01` for non-ready state, and uses `TL-42` for an initially confirmed reference. `-` denotes an absent reference. Each reply supplies its own attempt, tool, outcome and optional reference. The last two columns define the expected result. An independent native reducer can use the same table.

The KMP module declares JVM and, on macOS, device and simulator iOS targets. Try `./gradlew :shared:compileKotlinIosSimulatorArm64` from Android on an authorized macOS host with Xcode. Compiling that target does not measure Swift bridge or framework integration. Compare native and Kotlin outcomes first, then measure integration and diagnosis time before choosing to ship a Kotlin binary.
