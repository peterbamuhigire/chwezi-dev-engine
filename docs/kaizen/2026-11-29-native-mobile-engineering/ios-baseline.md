# iPhone baseline

Original community tree `694ef01`. Before editing, route “Build a native SwiftUI iPhone app to borrow a tool, recover after a lost confirmation, and prove it in Xcode” via AGENTS.md, the iOS core row in docs/skill-routing-index.md and ios-development. Follow its project setup, SwiftUI navigation and concurrency guidance. The existing SwiftUI route was appropriate.

First artefact, a project and responsibility sketch produced through the route: App / Features / Core, SwiftUI navigation, synthetic availability, async reserve, show the receipt or show Retry on a transport error. Exercise the sketch with service commits R1, response disappears, app terminates, retry after launch. The sketch has no persisted attempt before submission, no stable retry contract and no recovery state. The first incorrect decision is treating transport failure as an ordinary retry. R1 cannot be recovered by the new session from this artefact and a second submission would have a fresh identity. This is a desk trace of the design, with actual Apple behaviour NOT_ASSESSED for the baseline. The route did cover simulator/device distinctions and useful fallback.

Observed from PowerShell: routing smoke returned 233/253 rank one, 253/253 rank three, no routing failures. Git tree has no lending example or Xcode project. No local xcodebuild, swift or swiftc command. Codex model policy check passed.

### Frozen oracle before implementation

Fixture drill-01 is available and saw-02 unavailable. Finish search, tool details, reserve and receipt. Preserve the original reservation reference after a dropped acknowledgement and relaunch. Verify one persisted service record, no wrong-item acknowledgement and a terminal unavailable response without a new record. Explicit recovery reuses the durable immutable attempt. Wave two delivers an older search completion after a newer one and duplicates an acknowledgement. The newest search alone may change results, the original receipt must remain and the service still has one record.

Three process-cold launches and ten transition measurements per tested phone where runnable. Provisional simulator goals are <=2.5 s cold launch and <=500 ms confirmed local check. Report medians and full ranges, including UI harness overhead where present. Capture default-size and accessibility-size journey states on iPhone SE (3rd generation) and iPhone 16 Plus with iOS 18.5, subject to runner inventory. Two tools, all local, controlled delays only. Manual VoiceOver/physical-device findings require an authorised operator.
