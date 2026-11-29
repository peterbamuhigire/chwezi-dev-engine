# Portable reservation policy

One Kotlin state transition turns a pending attempt and matching service reply into a durable result. A stale attempt, wrong tool, missing reference, or repeat reply leaves the original state unchanged. The policy has no Android, Swift, networking, or persistence calls. Android consumes its JVM artifact. The Android and iPhone implementations can agree on behavior through the [golden vectors](reservation-vectors.psv).

From the neighboring [Android build](../android/README.md), run `./gradlew :shared:jvmTest` (`.\gradlew.bat` on Windows). To run the JVM test without an Android SDK, invoke the same wrapper from this directory with `../android/gradlew -p . jvmTest` (`..\android\gradlew.bat -p . jvmTest` on Windows). Each vector starts in the named state, uses attempt `attempt-a` and tool `drill-01` for non-ready state, and uses `TL-42` for an initially confirmed reference. `-` denotes an absent reference. Each reply supplies its own attempt, tool, outcome and optional reference. The last two columns define the expected result. An independent native reducer can use the same table.

The KMP module declares JVM and Apple targets on macOS. The [Swift consumer comparison](../interop/README.md) covers framework builds, simulator linkage and an executable Mac comparison on all the shared vectors. Each app retains its native interaction and persistence.
