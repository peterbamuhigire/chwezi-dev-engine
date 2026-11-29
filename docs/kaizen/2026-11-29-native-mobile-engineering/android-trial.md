# Android and portable Kotlin execution

## Scope

One borrower and one saved reservation. The catalogue contains `drill-01` (available) and `saw-02` (on loan). The local service double can save a reservation and drop its acknowledgement. The flow works offline with zero device permissions.

Android Views own navigation, buttons, text input, scrolling and restored screen arguments. A serial disk worker orders the borrower journal and service record. The journal saves attempt ID and tool ID before submission. Kotlin common code accepts only a matching attempt and tool while pending. Confirmed and unavailable are terminal states. Android uses the system typeface.

Use the normal [Android build and emulator trial](../../../examples/native-mobile-lending/android/README.md) and [portable fixture](../../../examples/native-mobile-lending/shared/README.md).

## Build and initial fault

Windows 11, Temurin JDK 17.0.18, Gradle 8.13, Android Gradle Plugin 8.13.2, Kotlin 2.2.10, SDK 36 and ADB 37.0.1. The APK targets API 36 and supports API 28 or later. Initial offline resolution lacked artifact metadata and the Kotlin test dependency. Resolving from official repositories produced a working build. A warm `assembleDebug` took 1m35s. The first successful `:shared:jvmTest` took 1m06s including resolution. AGP emitted SDK XML-version and Gradle deprecation notices.

The first packaged APK crashed on API 36. `am start -W` omitted `TotalTime`; AndroidRuntime reported `PhoneWindow.getInsetsController` dereferencing a null decor view in `LibraryActivity.onCreate`. The fix defers status and navigation bar appearance until after the content attaches. Receipt frame instrumentation is API-gated.

ADB disconnected during the first rerun, and the original emulator exited. The matching API 36 AVD was identified by its profile and backing-file write times. It was restarted headless and read-only with snapshot load and save disabled.

The first post-boot wave-one sample returned `am start -W TotalTime` values 13,984, 16,993 and 17,186 ms, median 16,993 ms. All missed the 2,500 ms budget. The foreground accessibility tree was a Pixel Launcher ANR dialog. No borrower action or frame measurement from this run counts as a pass.

Wave two assembled and installed successfully on Windows. The [original-size render](android-windows-launcher-anr.png) shows the app catalogue beneath a launcher ANR. A system UI ANR later appeared over the resumed app. The guest eventually exposed the catalogue, which allowed a separate warmed interaction run.

The first [hosted API 36 attempt](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46228079437) created its fresh image and AVD, then the emulator failed to load `libpulse.so.0` with exit 127. The next revision installs the small OS library explicitly. [Ubuntu libpulse0](https://packages.ubuntu.com/noble/libpulse0)

The [second hosted attempt](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46228342790) prepared the API 36 image, cleared the emulator dependency check, and clean-built the APK and Kotlin policy in 1m13s. It failed to find installed `adb` on the shell PATH before the native UI trial. The workflow now exports the SDK platform-tools directory explicitly.

On the warmed Windows guest, the native [catalogue](android-windows-catalog.png) search and detail navigation worked. Leaving the app with Home and resuming kept the pending screen. The initial harness checked the PID too early after `am kill`. A later probe saw the Launcher resumed, then removed PID 7208 with `am kill`. The resumed process read the pending drill attempt without replaying it automatically. **Check reservation** recovered `TL-EA02757A` and kept one service record. [Pending](android-windows-pending.png) and [receipt after process replacement](android-windows-receipt.png).

The local continuation exposed a harness edge case. Android reused the original activity intent stored in the task, so adding the reply-injection option only at relaunch did not exercise it. The harness now sets all fault options when first creating the task and polls for the actual background transition and process exit.

## Portable policy trial

`./gradlew :shared:jvmTest` passed 11 golden cases. Each of ten samples ran 1,000 repetitions of the table with assertions. Windows elapsed milliseconds were `[266.6606, 56.8707, 37.5435, 36.9977, 27.9572, 26.6955, 1.4754, 13.697, 24.5104, 31.1446]` (median 29.55, range 1.48–266.66). JIT warmup, assertions and host load affect these times. Keep the golden vectors across the native UIs. Kotlin/Native framework packaging, Swift bridge integration and bridge diagnosis time remain `NOT_ASSESSED` on the Windows host.

## Primary references checked 29 November 2026

- Use saved UI arguments for search and selection and durable storage for the attempt. Recheck on a platform API or process restoration change. [Save UI states](https://developer.android.com/topic/libraries/architecture/saving-states)
- Order writes under a single owner and read back each record. Recheck if the client or double becomes multi-process. [AtomicFile](https://developer.android.com/reference/android/util/AtomicFile)
- AGP version-specific compatibility notes, updated 5 November 2026, list Gradle 8.13 and JDK 17 for release 8.13.x. Recheck at the next toolchain pin change. [AGP 8.13 release notes](https://developer.android.com/build/releases/agp-8-13-0-release-notes)
- Kotlin's source-set guide distinguishes common code and target compilation. Recheck before adding a native binary or platform dependency. [Kotlin Multiplatform structure](https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html)
- Android's accessibility principles cover native control labels and accessible interaction. Recheck when search or recovery actions change. [Android accessibility principles](https://developer.android.com/guide/topics/ui/accessibility/principles)
- Android 16 enables predictive Back for target 36 and bypasses the legacy callback. The detail screen registers a platform Back callback on supported Android versions. Recheck when changing Android API targets. [Android 16 behavior changes](https://developer.android.com/about/versions/16/behavior-changes-16#predictive-back)
