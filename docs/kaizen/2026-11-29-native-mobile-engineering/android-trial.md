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

On the warmed Windows guest, the native [catalogue](android-windows-catalog.png) search and detail navigation worked. Leaving the app with Home and resuming kept the pending screen. The initial harness checked the PID too early after `am kill`. A later probe saw the Launcher resumed, then removed PID 7208 with `am kill`. PID 7606 read the pending drill attempt without replaying it automatically. **Check reservation** recovered `TL-EA02757A` and kept one service record. [Pending](android-windows-pending.png) and [receipt after process replacement](android-windows-receipt.png).

The local continuation exposed a harness edge case. Android reused the original activity intent stored in the task, so adding the reply-injection option only at relaunch did not exercise it. The harness now sets all fault options when first creating the task and polls for the actual background transition and process exit.

## Warm Windows interaction and rendering

The full interaction command `python -X utf8 -u device_trial.py emulator-5554 <output> --skip-performance` exited 0 on the source candidate `8f35303`. The second process replacement trial recovered `TL-89FE5C90` for the original drill after killing PID 8287 in the background. The journal and service retained one record and the app made one replay after the borrower's explicit recovery action. The injected wrong-item and duplicate replies left the receipt unchanged. A different attempt for the held drill received a durable refusal and the first attempt still recovered its original reference.

The scripted keyboard entered `drill` and then `saw`. The trace recorded cancellation and arrival of the older drill callback after the saw result. The accessibility tree contained only the saw result. A separate on-loan rejection survived restart. **Browse tools** returned to the catalogue, and a normal drill reservation succeeded. [Raw interaction record](android-windows-functional.json)

The large-label trial changed font scale from 1.0 to 2.0 with the drill detail open. Activity recreation kept the same process and restored the detail. The long title wrapped, the availability remained textual, and the borrower could scroll to the native reserve button. The harness checked at least 48 dp in both dimensions for tapped controls. The 60 Hz guest recorded 11 eligible `gfxinfo framestats` frames during the swipe, median 381.04 ms and range 90.43–836.67 ms. All 11 exceeded 16.67 ms. The Windows screenshot and timings establish the rendered layout and a performance miss on this guest. [Large-text detail](android-windows-large-text.png)

Human TalkBack navigation, spoken labels and focus, real devices, and user task times remain `NOT_ASSESSED`. UIAutomator exposes native labels, controls and bounds for the scripted checks. The experiment uses two local fixture items and requires no Android permissions.

## Warm Windows performance

After the interaction trial, font scale had returned to 1.0. The app was force-stopped before every launch. The three `am start -W` first-draw samples were 3,252, 3,319 and 3,177 ms, median 3,252 ms. All missed the 2,500 ms budget. First draw may show the opening state while the catalogue loads.

A normal reservation produced a confirmed receipt before the ten read samples. The debug frame callback measured elapsed time from scheduling the local read to submission of the receipt frame. The median was 2,118.17 ms, with range 1,763.16–2,523.54 ms. All ten missed the 500 ms budget. No injected delay was active. Hardware rendering and representative-user performance remain `NOT_ASSESSED`. [Raw warm Windows samples](android-windows-performance.json)

## Clean hosted Linux trial

The [third hosted run](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46228659679) built `8f353034aa1ea2e2250f84394c0e110abc0aa6b8` in 1m02s and ran all 41 Gradle tasks. It used KVM, Emulator 37.3.10.0, Android API 36, and a fresh 1080×2340 / 440 dpi device. Kotlin passed the same 11 vectors. The Android runner completed all seven interaction and integrity observations, yielding `TL-F8BE13FF` after replacing PID 2714 and preserving one reservation record. The [large-text render](android-linux-large-text.png) shows the reserve action after scrolling on the narrower emulator.

The job exited 1 at the performance gate. The three cold app first draws were 1,814, 4,049 and 2,138 ms, median 2,138 ms, with one over 2,500 ms. The ten receipt reads had a 541.97 ms median and a 446.57–1,380.48 ms range, with seven over 500 ms. The 15 large-text scroll frames ranged from 16.83 to 316.79 ms with a 150.91 ms median. [Raw hosted report](android-linux-kvm-report.json), [full run artifact](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46228659679/artifacts/15297620863).

For the ten receipt reopenings the callback occurred `[531.78, 370.87, 422.26, 281.32, 404.79, 297.20, 346.05, 325.07, 435.17, 387.35]` ms after the receipt view was constructed. Median elapsed time in that interval was 379.11 ms. The interval includes layout, rendering and scheduling. Each sample used a fresh process, so it had to construct its receipt view. The duplicate reply test resolved inside a single operation before the UI rendered. These measurements did not isolate a redundant layout rebuild. The app and gate were retained. Three in-process confirmation observations were 253.24, 278.70 and 84.78 ms and are separate from the reopen budget. The callback measures submission to the swap chain. [Android frame-commit API](https://developer.android.com/reference/android/view/ViewTreeObserver#registerFrameCommitCallback(java.lang.Runnable))

## Exact-main input replay

Both attempts of the [published-main run](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46236413137) entered `drrill` while the harness was sending `drill` with Android's text-input command. The failing tree showed the actual field and zero results. App logs showed the successive queries `d`, `dr` and `drrill`. The earlier successful journey and the exact-main failures remain part of the evidence.

The harness waits for focus on the native editable field, sends paired hardware key events, and reads the exact field value from the accessibility tree. It records the initial value and permits one reported replacement if needed. A second mismatch fails the run. [Android 16 shell input implementation](https://raw.githubusercontent.com/aosp-mirror/platform_frameworks_base/android16-release/services/core/java/com/android/server/input/InputShellCommand.java)

Local harness controls exercised delayed focus, exact input, one successful correction, a second mismatch that failed, and the ordered shell arguments for the race. These controls used a simulated ADB transport and UI tree. The changed input path requires a fresh emulator run.

The [first hosted input-control run](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46237499488) entered exact `drill` on first use and passed the first four interaction checks. The later race reached exact `saw` and applied its result. Its trace lacked a stale drill delivery, so the race failed. [Raw failed report](android-hosted-input-race-failed.json)

The debug search fixture captures the completed drill result and holds the actual delivery callback. The harness checks that the real field says `drill` and that the result still shows its loading state. It waits for the hold marker before replacing the field with `saw`. Once the saw result applies, the fixture releases the older callback through the same search-generation guard. The trial requires the hold, saw application and old-reply rejection in that order, one old-reply rejection, observed cancellation, and only the saw result on screen. It uses condition-based waits with a timeout and keeps all performance budgets.

## Portable policy trial

`./gradlew :shared:jvmTest` passed 11 golden cases. Each of ten samples ran 1,000 repetitions of the table with assertions. Windows elapsed milliseconds were `[266.6606, 56.8707, 37.5435, 36.9977, 27.9572, 26.6955, 1.4754, 13.697, 24.5104, 31.1446]` (median 29.55, range 1.48–266.66). JIT warmup, assertions and host load affect these times. Keep the golden vectors across the native UIs. Kotlin/Native framework packaging, Swift bridge integration and bridge diagnosis time remain `NOT_ASSESSED` on the Windows host.

The successful clean hosted Android build observed Kotlin sample times `[26.601654, 7.859637, 5.053155, 2.765761, 3.421195, 6.594649, 3.741737, 0.635644, 0.658558, 3.3512]` ms. JVM assertion-loop timing does not measure Swift interoperability or app launch.

## Recovery with Android system animations disabled

On a fresh read-only Pixel 9 Pro API 36 emulator, the window, transition and animator duration scales each read zero before, during and after the trial. With the debug APK installed, open the drill, reserve it with the dropped-reply fixture enabled, then choose **Check reservation**. The visible reference matched the service record and the service held exactly one entry. The first attempt was interrupted by Android's System UI timeout dialog. A second boot and a harness that waited for the application controls completed the task. This observation covers this screen flow with animations disabled. Vestibular comfort and participant task completion require a person. [Settings and result](android-motion-off.json) · [Rendered receipt](android-motion-off.png).

## Primary references checked 29 November 2026

- Use saved UI arguments for search and selection and durable storage for the attempt. Recheck on a platform API or process restoration change. [Save UI states](https://developer.android.com/topic/libraries/architecture/saving-states)
- Order writes under a single owner and read back each record. Recheck if the client or double becomes multi-process. [AtomicFile](https://developer.android.com/reference/android/util/AtomicFile)
- AGP version-specific compatibility notes, updated 5 November 2026, list Gradle 8.13 and JDK 17 for release 8.13.x. Recheck at the next toolchain pin change. [AGP 8.13 release notes](https://developer.android.com/build/releases/agp-8-13-0-release-notes)
- Kotlin's source-set guide distinguishes common code and target compilation. Recheck before adding a native binary or platform dependency. [Kotlin Multiplatform structure](https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html)
- Android's accessibility principles cover native control labels and accessible interaction. Recheck when search or recovery actions change. [Android accessibility principles](https://developer.android.com/guide/topics/ui/accessibility/principles)
- Android 16 enables predictive Back for target 36 and bypasses the legacy callback. The detail screen registers a platform Back callback on supported Android versions. Recheck when changing Android API targets. [Android 16 behavior changes](https://developer.android.com/about/versions/16/behavior-changes-16#predictive-back)

## Retained Android trial

The API 36 Linux emulator completed all seven functional checks on `b676548d`, including process replacement and delivery of the older drill result after the saw result. The field contained drill on the first attempt. Cold launch was 4,067.00 ms median (3,411.00–4,737.00, 3/3 over 2,500 ms). Saved-receipt rendering was 953.82 ms median (541.54–1,443.35, 10/10 over 500 ms). The harness recorded `failed`. [Raw observations and timings](android-retained-results.json) · [Hosted run](https://github.com/peterbamuhigire/chwezi-dev-engine/actions/runs/46238235405).
