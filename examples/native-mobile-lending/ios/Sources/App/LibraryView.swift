import SwiftUI

@MainActor
struct LibraryView: View {
    @Bindable var model: LendingModel

    var body: some View {
        NavigationStack {
            List {
                reservationStatus
                Section("Tools") {
                    if model.completedQuery != model.query {
                        ProgressView("Searching")
                    } else if model.results.isEmpty {
                        ContentUnavailableView.search(text: model.query)
                            .accessibilityIdentifier("search-empty")
                    } else {
                        toolResults
                    }
                }
            }
            .navigationTitle("Tool library")
            .searchable(text: $model.query, placement: .navigationBarDrawer(displayMode: .always),
                        prompt: "Find a tool")
            .task(id: model.query) { [query = model.query] in await model.search(query) }
        }
        .task { await model.restore() }
    }

    private var toolResults: some View {
        ForEach(model.results) { tool in
            NavigationLink {
                detail(tool)
            } label: {
                Label {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(tool.name).font(.headline)
                        Text(tool.available ? "Available to collect" : "On loan")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                    }
                } icon: {
                    Image(systemName: tool.symbol)
                        .foregroundStyle(.indigo)
                        .accessibilityHidden(true)
                }
                .frame(minHeight: 52, alignment: .leading)
            }
            .accessibilityIdentifier(tool.id)
        }
    }

    @ViewBuilder
    private var reservationStatus: some View {
        if model.restoring {
            ProgressView("Loading reservations")
        } else if model.journalError {
            Section("Reservations") {
                Text("Your saved reservation could not be opened.")
                Button("Try again") { Task { await model.restore() } }
                    .frame(minHeight: 44)
            }
        } else if let tool = reservedTool {
            Section("Your reservation") {
                NavigationLink {
                    detail(tool)
                } label: {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(tool.name).font(.headline)
                        Text(reservationSubtitle).font(.subheadline).foregroundStyle(.secondary)
                    }
                    .frame(minHeight: 52, alignment: .leading)
                }
                .accessibilityIdentifier("saved-reservation")
            }
        }
    }

    private var reservedTool: Tool? {
        guard let toolID = model.reservation.activeAttempt?.toolID else { return nil }
        return model.tools.first { $0.id == toolID }
    }

    private var reservationSubtitle: String {
        if case .confirmed = model.reservation { return "Ready for collection" }
        return "Confirmation pending"
    }

    private func detail(_ tool: Tool) -> some View {
        ToolDetail(tool: tool, model: model)
    }
}

@MainActor
private struct ToolDetail: View {
    let tool: Tool
    let model: LendingModel
    @AccessibilityFocusState private var statusFocused: Bool

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 24) {
                Image(systemName: tool.symbol)
                    .font(.largeTitle)
                    .foregroundStyle(.indigo)
                    .padding(16)
                    .background(.indigo.opacity(0.12), in: RoundedRectangle(cornerRadius: 16))
                    .accessibilityHidden(true)

                VStack(alignment: .leading, spacing: 8) {
                    Text(tool.name).font(.largeTitle.bold())
                        .accessibilityAddTraits(.isHeader)
                    Text(tool.description).foregroundStyle(.secondary)
                }
                Divider()
                reservationContent
            }
            .frame(maxWidth: 540, alignment: .leading)
            .padding(24)
        }
        .navigationTitle("Tool details")
        .navigationBarTitleDisplayMode(.inline)
        .task {
            switch model.reservation {
            case .confirmed(let receipt) where receipt.attempt.toolID == tool.id:
                statusFocused = true
            case .pending(let attempt) where attempt.toolID == tool.id:
                statusFocused = true
            default: break
            }
        }
        .onChange(of: model.busy) { _, busy in
            if !busy { statusFocused = true }
        }
    }

    @ViewBuilder
    private var reservationContent: some View {
        if model.busy {
            ProgressView("Checking reservation")
                .accessibilityIdentifier("checking")
        } else if model.journalError {
            status("Saved reservation unavailable")
            Text("Go back and try opening your saved reservation again.")
        } else if model.restoring {
            ProgressView("Loading reservations")
        } else {
            switch model.reservation {
            case .confirmed(let receipt) where receipt.attempt.toolID == tool.id:
                status("Reserved for collection")
                Text("Show this reference at the library desk.")
                Text(receipt.reference)
                    .font(.body.monospaced())
                    .textSelection(.enabled)
                    .accessibilityLabel("Reservation reference, " + receipt.reference)
                    .accessibilityIdentifier("receipt-reference")
            case .pending(let attempt) where attempt.toolID == tool.id:
                status("Confirmation pending")
                Text("The library may already have your reservation. Check its status before trying again.")
                action("Check reservation", id: "check-reservation") {
                    await model.check(attempt)
                }
            case .unavailable(let attempt) where attempt.toolID == tool.id:
                status("No longer available")
                Text("This tool is on loan. Go back to browse other tools.")
            case .confirmed, .pending:
                status("You already have a reservation")
                if let activeID = model.reservation.activeAttempt?.toolID,
                   let activeTool = model.tools.first(where: { $0.id == activeID }) {
                    Text("Your reservation is for the \(activeTool.name.lowercased()).")
                }
                Text("Go back to the tool library and open Your reservation to see its status.")
            default:
                if tool.available {
                    status("Available to collect")
                    Text("Collect at the library desk during opening hours.")
                    action("Reserve for collection", id: "reserve") {
                        await model.reserve(tool)
                    }
                } else {
                    status("On loan")
                }
            }
        }
    }

    private func status(_ title: String) -> some View {
        Text(title)
            .font(.title2.bold())
            .accessibilityAddTraits(.isHeader)
            .accessibilityFocused($statusFocused)
            .accessibilityIdentifier("reservation-status")
    }

    private func action(_ title: String, id: String, perform: @escaping @MainActor () async -> Void) -> some View {
        Button {
            Task { await perform() }
        } label: {
            Text(title)
                .frame(maxWidth: .infinity, minHeight: 44)
        }
        .buttonStyle(.borderedProminent)
        .accessibilityIdentifier(id)
    }
}
