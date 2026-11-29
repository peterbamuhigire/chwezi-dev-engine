import XCTest

final class ToolLibraryUITests: XCTestCase {
    override func setUp() {
        continueAfterFailure = false
    }

    func testSearchAndReserve() {
        let app = launch()
        let search = app.searchFields.firstMatch
        XCTAssertTrue(search.waitForExistence(timeout: 5))
        search.tap()
        search.typeText("wrench")
        XCTAssertTrue(app.descendants(matching: .any)["search-empty"].waitForExistence(timeout: 5))
        search.buttons.firstMatch.tap()
        search.typeText("drill")
        XCTAssertTrue(app.buttons["drill-01"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["saw-02"].exists)
        capture("01-search", app)
        app.buttons["drill-01"].tap()
        XCTAssertTrue(app.staticTexts["Cordless drill"].exists)
        capture("02-tool", app)
        tapVisible(app.buttons["reserve"], in: app)
        let receipt = app.staticTexts["receipt-reference"]
        XCTAssertTrue(receipt.waitForExistence(timeout: 5))
        XCTAssertTrue(receipt.label.hasPrefix("Reservation reference, TL-"))
        capture("03-receipt", app)
        app.navigationBars.buttons.firstMatch.tap()
        XCTAssertTrue(app.buttons["saved-reservation"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["drill-01"].label.contains("Reserved for you"))
    }

    func testLostAcknowledgementAndRelaunch() {
        let app = launch(drop: true)
        app.buttons["drill-01"].tap()
        tapVisible(app.buttons["reserve"], in: app)
        XCTAssertTrue(app.buttons["check-reservation"].waitForExistence(timeout: 5))
        XCTAssertEqual(app.staticTexts["reservation-status"].label, "Confirmation pending")
        XCTAssertFalse(app.buttons["reserve"].exists)
        capture("04-pending", app)

        app.terminate()
        app.launch()
        XCTAssertTrue(app.buttons["saved-reservation"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["drill-01"].label.contains("Confirmation pending"))
        app.buttons["saved-reservation"].tap()
        tapVisible(app.buttons["check-reservation"], in: app)
        let receipt = app.staticTexts["receipt-reference"]
        XCTAssertTrue(receipt.waitForExistence(timeout: 5))
        let reference = receipt.label
        XCTAssertTrue(reference.hasPrefix("Reservation reference, TL-"))
        capture("05-recovered", app)

        app.terminate()
        app.launch()
        app.buttons["saved-reservation"].tap()
        XCTAssertTrue(receipt.waitForExistence(timeout: 5))
        XCTAssertEqual(receipt.label, reference)
    }

    func testAccessibilitySizeAndLongReference() {
        let app = launch(largeText: true)
        app.buttons["drill-01"].tap()
        let reserve = app.buttons["reserve"]
        tapVisible(reserve, in: app)
        let receipt = app.staticTexts["receipt-reference"]
        for _ in 0..<5 where !receipt.isHittable { app.swipeUp() }
        XCTAssertTrue(receipt.isHittable)
        XCTAssertTrue(receipt.label.hasPrefix("Reservation reference, TL-"))
        capture("06-accessibility-size", app)
    }

    func testSecondAvailableToolDoesNotShowFirstReceipt() {
        let app = launch(secondAvailable: true)
        app.buttons["drill-01"].tap()
        tapVisible(app.buttons["reserve"], in: app)
        XCTAssertTrue(app.staticTexts["receipt-reference"].waitForExistence(timeout: 5))
        app.navigationBars.buttons.firstMatch.tap()
        app.buttons["saw-02"].tap()
        let status = app.staticTexts["reservation-status"]
        XCTAssertTrue(status.waitForExistence(timeout: 5))
        XCTAssertEqual(status.label, "You already have a reservation")
        XCTAssertTrue(app.staticTexts["Your reservation is for the cordless drill."].exists)
        XCTAssertFalse(app.buttons["reserve"].exists)
        XCTAssertFalse(app.staticTexts["receipt-reference"].exists)
    }

    func testTimingSamples() {
        let app = launch()
        app.buttons["drill-01"].tap()
        tapVisible(app.buttons["reserve"], in: app)
        XCTAssertTrue(app.staticTexts["receipt-reference"].waitForExistence(timeout: 5))
        var launches: [Double] = []
        for _ in 0..<3 {
            app.terminate()
            let start = ProcessInfo.processInfo.systemUptime
            app.launch()
            XCTAssertTrue(app.buttons["saved-reservation"].waitForExistence(timeout: 5))
            launches.append((ProcessInfo.processInfo.systemUptime - start) * 1_000)
        }
        var transitions: [Double] = []
        for _ in 0..<10 {
            let start = ProcessInfo.processInfo.systemUptime
            app.buttons["saved-reservation"].tap()
            XCTAssertTrue(app.staticTexts["receipt-reference"].waitForExistence(timeout: 5))
            transitions.append((ProcessInfo.processInfo.systemUptime - start) * 1_000)
            app.navigationBars.buttons.firstMatch.tap()
        }
        let output = "cold launch milliseconds: \(launches)\nreceipt open milliseconds: \(transitions)"
        print(output)
        let attachment = XCTAttachment(string: output)
        attachment.name = "timing-milliseconds"
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    func testToolLinkAfterTerminationPreservesSavedReservation() throws {
        let app = launch()
        app.buttons["drill-01"].tap()
        tapVisible(app.buttons["reserve"], in: app)
        let receipt = app.staticTexts["receipt-reference"]
        XCTAssertTrue(receipt.waitForExistence(timeout: 5))
        let originalReference = receipt.label
        app.terminate()

        // Use the same synthetic store across the deterministic cold reopen.
        app.launchEnvironment["LENDING_TRIAL_DEEP_LINK"] = "toollibrary://tool/saw-02"
        app.launch()
        assertSawDetail(in: app)
        XCTAssertFalse(receipt.exists)
        app.navigationBars.buttons.firstMatch.tap()
        app.buttons["saved-reservation"].tap()
        XCTAssertTrue(receipt.waitForExistence(timeout: 5))
        XCTAssertEqual(receipt.label, originalReference)
    }

    func testColdSystemLinks() throws {
        try requireExternalDispatcher()
        let app = launch()
        app.terminate()
        try openSystemLink("saw-02")
        let opened = XCUIApplication(bundleIdentifier: "org.chwezi.toollibrary")
        let becameForeground = opened.wait(for: .runningForeground, timeout: 12)
        if !becameForeground { captureSystemScreen("08-cold-open-did-not-foreground") }
        XCTAssertTrue(becameForeground,
                      "iOS did not bring the app to the foreground after accepting the URL.")
        capture("08-system-foreground", opened)
        assertSawDetail(in: opened)
        capture("08-system-opened-detail", opened)
        opened.terminate()
        try openSystemLink("missing")
        let reopened = XCUIApplication(bundleIdentifier: "org.chwezi.toollibrary")
        XCTAssertTrue(reopened.wait(for: .runningForeground, timeout: 8))
        let unavailable = reopened.staticTexts["tool-link-unavailable"]
        XCTAssertTrue(unavailable.waitForExistence(timeout: 5))
        XCTAssertTrue(reopened.searchFields.firstMatch.exists)
        XCTAssertFalse(reopened.navigationBars["Tool details"].exists)
        capture("09-system-unknown-link", reopened)
        reopened.buttons["Dismiss"].tap()
        XCTAssertFalse(unavailable.exists)
    }

    func testUnknownLinkInvokedWhileToolIsForegrounded() throws {
        try requireExternalDispatcher()
        let app = launch()
        app.buttons["saw-02"].tap()
        assertSawDetail(in: app)
        XCTAssertEqual(app.state, .runningForeground)

        try openSystemLink("missing")
        XCTAssertTrue(app.staticTexts["tool-link-unavailable"].waitForExistence(timeout: 5))
        assertSawDetail(in: app)
        capture("10-system-foreground-unknown", app)
    }

    private func requireExternalDispatcher() throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["LENDING_LINK_TOKEN"] != nil,
                         "Run run-simulator-trials.sh to exercise OS URL delivery.")
    }

    private func openSystemLink(_ toolID: String) throws {
        let token = try XCTUnwrap(ProcessInfo.processInfo.environment["LENDING_LINK_TOKEN"])
        let request = FileManager.default.temporaryDirectory
            .appendingPathComponent("tool-library-link-\(token)-\(UUID().uuidString).request")
        let receipt = request.appendingPathExtension("receipt")
        defer {
            try? FileManager.default.removeItem(at: request)
            try? FileManager.default.removeItem(at: receipt)
        }
        try toolID.write(to: request, atomically: true, encoding: .utf8)
        let delivered = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            FileManager.default.fileExists(atPath: receipt.path)
        }, object: nil)
        XCTAssertEqual(XCTWaiter.wait(for: [delivered], timeout: 10), .completed,
                       "The host did not dispatch the fixture URL.")
        XCTAssertEqual(try String(contentsOf: receipt, encoding: .utf8), "sent")
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let confirmation = springboard.alerts.firstMatch
        if confirmation.waitForExistence(timeout: 3) {
            let title = confirmation.staticTexts.firstMatch.label
            XCTAssertTrue(title.hasPrefix("Open in") && title.contains("Tool library"), title)
            capture("07-system-consent-\(toolID)", springboard)
            let open = confirmation.buttons["Open"]
            XCTAssertTrue(open.exists)
            open.tap()
        }
    }

    private func assertSawDetail(in app: XCUIApplication) {
        XCTAssertTrue(app.navigationBars["Tool details"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["Hand saw"].exists)
        XCTAssertTrue(app.staticTexts["Fine-tooth saw for straight cuts in wood."].exists)
    }

    func testResponsiveLaunchMetric() {
        let app = launch()
        app.buttons["drill-01"].tap()
        tapVisible(app.buttons["reserve"], in: app)
        XCTAssertTrue(app.staticTexts["receipt-reference"].waitForExistence(timeout: 5))
        app.terminate()

        let options = XCTMeasureOptions()
        options.iterationCount = 3
        measure(metrics: [XCTApplicationLaunchMetric(waitUntilResponsive: true)], options: options) {
            app.launch()
            XCTAssertTrue(app.buttons["saved-reservation"].waitForExistence(timeout: 5))
            app.terminate()
        }
    }

    private func launch(drop: Bool = false, largeText: Bool = false, secondAvailable: Bool = false) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchEnvironment["LENDING_TRIAL_ID"] = UUID().uuidString
        if drop { app.launchArguments.append("--drop-acknowledgement") }
        if secondAvailable { app.launchArguments.append("--second-available-tool") }
        if largeText {
            app.launchArguments += ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"]
        }
        app.launch()
        return app
    }

    private func tapVisible(_ button: XCUIElement, in app: XCUIApplication) {
        for _ in 0..<5 where !button.isHittable { app.swipeUp() }
        XCTAssertTrue(button.isHittable)
        XCTAssertGreaterThanOrEqual(button.frame.height, 44)
        button.tap()
    }

    private func captureSystemScreen(_ name: String) {
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    private func capture(_ name: String, _ app: XCUIApplication) {
        let attachment = XCTAttachment(screenshot: app.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
