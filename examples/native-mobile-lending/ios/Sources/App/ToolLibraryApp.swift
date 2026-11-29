import OSLog
import SwiftUI
import UIKit

@main
@MainActor
struct ToolLibraryApp: App {
    @UIApplicationDelegateAdaptor private var lifecycle: ToolLibraryLifecycle
    @State private var model: LendingModel
    private let trialLink: URL?

    init() {
        let process = ProcessInfo.processInfo
        let root = URL.applicationSupportDirectory.appendingPathComponent("ToolLibrary", isDirectory: true)
        var tools = Tool.catalogue
        #if DEBUG
        // XCTest provides a unique UUID per scenario. Relaunches keep that UUID.
        let trial = process.environment["LENDING_TRIAL_ID"].flatMap(UUID.init(uuidString:))
        let folder = trial.map { root.appendingPathComponent($0.uuidString, isDirectory: true) } ?? root
        let drop = process.arguments.contains("--drop-acknowledgement") && trial != nil
        trialLink = trial == nil ? nil : process.environment["LENDING_TRIAL_DEEP_LINK"].flatMap(URL.init(string:))
        if trial != nil && process.arguments.contains("--second-available-tool") {
            tools = tools.map { tool in
                Tool(id: tool.id, name: tool.name, description: tool.description, available: true)
            }
        }
        #else
        let folder = root
        let drop = false
        trialLink = nil
        #endif
        let service = LocalLendingService(ledger: folder.appendingPathComponent("service.json"),
                                          availableToolIDs: Set(tools.filter(\.available).map(\.id)),
                                          dropFirstAcknowledgement: drop)
        _model = State(wrappedValue: LendingModel(client: Borrowing(
            journal: folder.appendingPathComponent("client.json"), service: service
        ), tools: tools))
    }

    var body: some Scene {
        WindowGroup {
            LibraryView(model: model, lifecycle: lifecycle, trialLink: trialLink)
                .tint(.indigo)
        }
    }
}

let toolLinkLog = Logger(subsystem: "org.chwezi.toollibrary", category: "link")

@MainActor
final class ToolLibraryLifecycle: NSObject, UIApplicationDelegate, ObservableObject {
    @Published private(set) var initialLink: URL?

    func application(_ application: UIApplication,
                     configurationForConnecting session: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        if let url = options.urlContexts.first?.url {
            toolLinkLog.notice("Scene connection received a URL")
            initialLink = url
        }
        return session.configuration
    }

    func takeInitialLink() -> URL? {
        defer { initialLink = nil }
        return initialLink
    }
}

@Observable
@MainActor
final class LendingModel {
    private let client: Borrowing
    private let toolSearch: ToolSearch
    let tools: [Tool]
    var query = ""
    var completedQuery = ""
    var results: [Tool]
    var reservation: Reservation = .ready
    var restoring = true
    var busy = false
    var journalError = false

    init(client: Borrowing, tools: [Tool]) {
        self.client = client
        self.tools = tools
        self.results = tools
        self.toolSearch = ToolSearch(service: LocalCatalogue(tools: tools))
    }

    func search(_ term: String) async {
        guard term == query, !Task.isCancelled else { return }
        guard let items = await toolSearch.results(for: term), term == query, !Task.isCancelled else { return }
        results = items
        completedQuery = term
    }

    func restore() async {
        restoring = true
        defer { restoring = false }
        do {
            reservation = try await client.restore()
            journalError = false
        } catch {
            journalError = true
        }
    }

    func reserve(_ tool: Tool) async {
        guard !busy, !journalError, !restoring else { return }
        busy = true
        defer { busy = false }
        do {
            reservation = try await client.begin(toolID: tool.id)
        } catch BorrowingConflict.activeReservation(let current) {
            reservation = current
        } catch {
            journalError = true
            return
        }

        if case .pending(let attempt) = reservation, attempt.toolID == tool.id {
            await reconcile(attempt)
        }
    }

    func check(_ attempt: Attempt) async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        await reconcile(attempt)
    }

    private func reconcile(_ attempt: Attempt) async {
        do {
            reservation = try await client.check(attempt)
        } catch {
            // The durable pending attempt is still authoritative.
            reservation = .pending(attempt)
        }
    }
}
