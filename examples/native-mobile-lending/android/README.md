# Tool Library for Android

Find a cordless drill, open its details, and reserve it for collection. The receipt gives you the reference to show at the library desk. An on-loan item has no reserve button. If the service saved the reservation but the reply went missing, **Check reservation** recovers the original reference. If the service refused the reservation, **Browse tools** returns to the catalogue.

This offline example has two original tools and one borrower reservation. It uses Android Views, a bounded-width scrolling layout, system type, and native search and Back controls. Saved screen arguments restore the search term and selected tool on recreation. A separate durable journal owns the attempt. A single disk worker orders changes, and a local service double records each result by attempt ID. Only one attempt can acquire the available drill. Android owns storage, lifecycle, search, and UI. The Kotlin reducer owns the rules for accepting a reservation reply.

## Run on Android

Install JDK 17 and Android SDK Platform 36. From this directory:

```powershell
.\gradlew.bat assembleDebug :shared:jvmTest
adb -s emulator-5554 install -r build/outputs/apk/debug/ToolLibraryAndroid-debug.apk
adb -s emulator-5554 shell am start -n org.chwezi.toollibrary/.LibraryActivity
```

On macOS or Linux use `./gradlew`. The project targets API 36 and requires API 28 or newer. The emulator trial uses API 36. The debug fixture runs offline with zero device permissions.

## Exercise recovery

Use a dedicated emulator. The harness clears this example's local data between trials and restores the starting font scale after the large-text trial.

```powershell
python -u device_trial.py emulator-5554 android-trial-output
```

The default run checks three cold launches and ten local receipt updates. Use `--skip-performance` to focus on UI and integrity when sharing a busy emulator host.

For manual recovery, force-stop the app and start it with `--ez drop_reply true`. Reserve the drill and leave the pending screen. Relaunch without the extra and use **Check reservation**. The service fixture already has the record. The debug options `late_search`, `repeat_reply`, `long_label`, and `allow_unavailable` exercise stale callbacks, wrong-item and duplicate replies, larger text, and durable rejection. The simulated faults are selected only in debug builds.

Follow the route from native UI and durable storage to the [portable reservation policy](../shared/README.md).

## Run on GitHub Actions

From the repository's Actions page, select **Tool Library Android API 36 trial**, choose **Run workflow**, and select `main`. The workflow provisions an API 36 virtual device with KVM. Download its `tool-library-android-api36-<commit>` artifact for the commit, native screenshots, tree snapshots, raw frame times, and results. An integrity or performance failure makes the run fail and still preserves the evidence it produced.

```sh
gh workflow run mobile-android-trial.yml --ref main
gh run list --workflow mobile-android-trial.yml --branch main
gh run download <run-id>
```

A push to a branch matching `kaizen/android-ci*` also triggers the trial.
