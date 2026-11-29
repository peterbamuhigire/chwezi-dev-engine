import Foundation

struct Tool: Identifiable, Equatable, Sendable {
    let id: String
    let name: String
    let description: String
    let available: Bool

    static let catalogue = [
        Tool(id: "drill-01", name: "Cordless drill",
             description: "18 V drill with a battery, charger and bit set.", available: true),
        Tool(id: "saw-02", name: "Hand saw",
             description: "Fine-tooth saw for straight cuts in wood.", available: false)
    ]

    static func matching(_ query: String, in tools: [Tool] = catalogue) -> [Self] {
        let term = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !term.isEmpty else { return tools }
        return tools.filter { $0.name.localizedCaseInsensitiveContains(term) }
    }
}

enum ToolLink {
    static func tool(for url: URL, in catalogue: [Tool]) -> Tool? {
        guard let parts = URLComponents(url: url, resolvingAgainstBaseURL: false),
              parts.scheme == "toollibrary", parts.host == "tool",
              parts.user == nil, parts.password == nil, parts.port == nil,
              parts.query == nil, parts.fragment == nil else { return nil }
        return catalogue.first { parts.percentEncodedPath == "/" + $0.id }
    }
}

protocol CatalogueService: Sendable {
    func search(_ query: String) async -> [Tool]
}

struct LocalCatalogue: CatalogueService {
    let tools: [Tool]

    func search(_ query: String) async -> [Tool] {
        Tool.matching(query, in: tools)
    }
}

actor ToolSearch {
    private let service: any CatalogueService
    private var latestRequest: UUID?

    init(service: any CatalogueService) {
        self.service = service
    }

    func results(for query: String) async -> [Tool]? {
        let request = UUID()
        latestRequest = request
        let items = await service.search(query)
        guard latestRequest == request, !Task.isCancelled else { return nil }
        return items
    }
}

struct Attempt: Codable, Equatable, Sendable {
    let id: UUID
    let toolID: String

    init(id: UUID = UUID(), toolID: String) {
        self.id = id
        self.toolID = toolID
    }
}

struct Receipt: Codable, Equatable, Sendable {
    let attempt: Attempt
    let reference: String
}

enum Answer: Codable, Equatable, Sendable {
    case confirmed(Receipt)
    case unavailable(Attempt)
    case unknown(Attempt)

    var attempt: Attempt {
        switch self {
        case .confirmed(let receipt): receipt.attempt
        case .unavailable(let attempt), .unknown(let attempt): attempt
        }
    }
}

enum Reservation: Codable, Equatable, Sendable {
    case ready
    case pending(Attempt)
    case confirmed(Receipt)
    case unavailable(Attempt)

    var activeAttempt: Attempt? {
        switch self {
        case .pending(let attempt): attempt
        case .confirmed(let receipt): receipt.attempt
        case .ready, .unavailable: nil
        }
    }

    mutating func accept(_ answer: Answer) -> Bool {
        guard case .pending(let attempt) = self, answer.attempt == attempt else { return false }
        switch answer {
        case .confirmed(let receipt):
            guard !receipt.reference.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return false }
            self = .confirmed(receipt)
        case .unavailable(let attempt): self = .unavailable(attempt)
        case .unknown: return false
        }
        return true
    }
}

protocol ReservationService: Sendable {
    func submit(_ attempt: Attempt) async throws -> Answer
}

enum ServiceFault: Error, Equatable {
    case lostAcknowledgement
    case attemptConflict
}

enum JSONFile {
    static func load<Value: Decodable>(_ type: Value.Type, from url: URL, or missing: Value) throws -> Value {
        do { return try JSONDecoder().decode(type, from: Data(contentsOf: url)) }
        catch let error as CocoaError where error.code == .fileReadNoSuchFile { return missing }
    }

    static func save(_ value: some Encodable, to url: URL) throws {
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(),
                                                withIntermediateDirectories: true)
        try JSONEncoder().encode(value).write(to: url, options: .atomic)
    }
}

actor LocalLendingService: ReservationService {
    private let ledger: URL
    private let availableToolIDs: Set<String>
    private let dropFirstAcknowledgement: Bool

    init(ledger: URL, availableToolIDs: Set<String> = Set(Tool.catalogue.filter(\.available).map(\.id)),
         dropFirstAcknowledgement: Bool = false) {
        self.ledger = ledger
        self.availableToolIDs = availableToolIDs
        self.dropFirstAcknowledgement = dropFirstAcknowledgement
    }

    func submit(_ attempt: Attempt) throws -> Answer {
        var records = try JSONFile.load([Answer].self, from: ledger, or: [])
        if let existing = records.first(where: { $0.attempt.id == attempt.id }) {
            guard existing.attempt == attempt else { throw ServiceFault.attemptConflict }
            return existing
        }

        let alreadyReserved = records.contains {
            guard case .confirmed(let receipt) = $0 else { return false }
            return receipt.attempt.toolID == attempt.toolID
        }
        guard availableToolIDs.contains(attempt.toolID), !alreadyReserved else { return .unavailable(attempt) }

        let reference = "TL-" + attempt.id.uuidString
        let answer = Answer.confirmed(Receipt(attempt: attempt, reference: reference))
        records.append(answer)
        try JSONFile.save(records, to: ledger)
        if dropFirstAcknowledgement { throw ServiceFault.lostAcknowledgement }
        return answer
    }
}

enum BorrowingConflict: Error, Equatable {
    case activeReservation(Reservation)
}

actor Borrowing {
    private let journal: URL
    private let service: any ReservationService

    init(journal: URL, service: any ReservationService) {
        self.journal = journal
        self.service = service
    }

    func restore() throws -> Reservation {
        try JSONFile.load(Reservation.self, from: journal, or: .ready)
    }

    func begin(toolID: String) throws -> Reservation {
        let current = try restore()
        switch current {
        case .confirmed, .pending:
            guard current.activeAttempt?.toolID == toolID else {
                throw BorrowingConflict.activeReservation(current)
            }
            return current
        case .ready, .unavailable:
            let next = Reservation.pending(Attempt(toolID: toolID))
            try JSONFile.save(next, to: journal)
            return next
        }
    }

    func check(_ attempt: Attempt) async throws -> Reservation {
        var current = try restore()
        guard current == .pending(attempt) else { return current }
        let answer = try await service.submit(attempt)

        // The service call suspends. Re-read so a concurrent or late answer
        // cannot replace a terminal state or an attempt for another item.
        current = try restore()
        if current.accept(answer) {
            try JSONFile.save(current, to: journal)
        }
        return current
    }
}
