# Tool library for iPhone

Open `ToolLibrary.xcodeproj`, choose the ToolLibrary scheme and run on an iPhone simulator with iOS 18.5. The app needs no account, server, signing key or package download. The tool catalogue contains an available drill and an unavailable saw. Search for the drill, open it and tap **Reserve for collection**. The completed reservation stays on the library screen after relaunch.

Run `swift test` on macOS with Swift 5.9 or later. The Swift package declares macOS 13 as its deployment floor for the host-side checks. Boot an iPhone SE (3rd generation) or iPhone 16 Plus with iOS 18.5, then run the app's UI trials with:

```sh
xcodebuild -project ToolLibrary.xcodeproj -scheme ToolLibrary \
  -destination 'platform=iOS Simulator,name=iPhone SE (3rd generation),OS=18.5' \
  -parallel-testing-enabled NO -resultBundlePath compact.xcresult \
  CODE_SIGNING_ALLOWED=NO test
xcrun xcresulttool export attachments --path compact.xcresult --output-path compact-attachments
```

A test launch can supply a unique UUID in `LENDING_TRIAL_ID` and pass `--drop-acknowledgement` in its arguments to lose the first reply after the service has committed. Relaunch with the same UUID, open **Your reservation** and tap **Check reservation**. The UUID scopes only synthetic trial storage. Normal launches use a separate app-local folder. Simulator uninstall clears that installation's records.

`Sources/Domain` owns the attempt, state transitions, idempotent service contract and independently persisted client and service files. `Sources/App` owns SwiftUI navigation, recovery actions and accessibility semantics. Extend the service protocol or add a domain operation for another borrowing workflow. Test the state transitions before wiring its screens. The app permits one active reservation for the borrower. With that reservation in progress or confirmed, opening a different tool directs the borrower back to the existing reservation. A debug-only second-available-tool fixture tests the distinction between a different intent and a retry. The service permits one stock unit per tool and rejects a new attempt for a reserved tool. The service double is scoped to one application process at a time.

To open an item from outside the app, use `toollibrary://tool/drill-01` or `toollibrary://tool/saw-02`. The link only navigates to a tool in the fixture catalogue. Unknown IDs show a dismissible message alongside the catalogue. The transfer test exercises a cold reopen with an existing receipt and compares its reference. Run `bash run-simulator-trials.sh links` on macOS for the OS delivery checks on the compact simulator, or run the script without arguments for both complete simulator trials. The script uses `simctl openurl` outside the app, then XCTest accepts the normal iOS confirmation when it appears. Direct `xcodebuild test` runs the in-app and cold fixture checks and skips the two checks that require the external dispatcher.

The simulator run saves build logs, screen captures and timing observations as action artifacts. Timing includes XCTest synchronization. Evaluate physical-device VoiceOver, focus, frame pacing and other hardware-dependent behaviours with a device operator before a release decision.
