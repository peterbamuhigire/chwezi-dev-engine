import Foundation
import XCTest
@testable import LendingCore

final class ChallengeTests: XCTestCase {
    func testDeepLinkOnlyResolvesKnownReadOnlyToolRoutes() throws {
        let valid = try XCTUnwrap(URL(string: "toollibrary://tool/drill-01"))
        XCTAssertEqual(ToolLink.tool(for: valid, in: Tool.catalogue)?.id, "drill-01")
        for value in ["toollibrary://tool/missing", "toollibrary://tool/drill-01?reserve=true",
                      "toollibrary://reserve/drill-01", "toollibrary://tool/drill-01%2Freserve",
                      "https://tool/drill-01", "toollibrary://user@tool/drill-01"] {
            let url = try XCTUnwrap(URL(string: value))
            XCTAssertNil(ToolLink.tool(for: url, in: Tool.catalogue), value)
        }
    }

    func testOldSearchReturnsAfterNewestAndCannotReplaceIt() async {
        let service = DelayedCatalogue()
        let search = ToolSearch(service: service)
        let old = Task { await search.results(for: "drill") }
        await service.waitForOldQuery()
        let newest = await search.results(for: "saw")
        await service.releaseOldQuery()
        let stale = await old.value
        XCTAssertEqual(newest?.map(\.id), ["saw-02"])
        XCTAssertNil(stale)
    }

    func testDuplicateResponsesLeaveOneRecordAndOneReceipt() async throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: folder) }
        let ledger = folder.appendingPathComponent("service.json")
        let service = DuplicateService(store: LocalLendingService(ledger: ledger))
        let client = Borrowing(journal: folder.appendingPathComponent("client.json"), service: service)
        guard case .pending(let attempt) = try await client.begin(toolID: "drill-01") else {
            return XCTFail("Expected durable attempt")
        }
        async let first = client.check(attempt)
        async let second = client.check(attempt)
        let (original, replay) = try await (first, second)
        guard case .confirmed(let receipt) = original else { return XCTFail("Expected a receipt") }
        XCTAssertEqual(replay, original)
        XCTAssertEqual(try JSONFile.load([Answer].self, from: ledger, or: []), [.confirmed(receipt)])
        let stored = try await client.restore()
        XCTAssertEqual(stored, original)
    }

    func testSharedReservationVectors() throws {
        let fixture = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent()
            .appendingPathComponent("shared/reservation-vectors.psv")
        let text = try String(contentsOf: fixture, encoding: .utf8)
        let rows = try text.split(whereSeparator: \.isNewline).dropFirst().map(parse)
        XCTAssertEqual(rows.count, 11)
        var samples: [Double] = []
        for _ in 0..<10 {
            let start = ProcessInfo.processInfo.systemUptime
            for _ in 0..<1_000 {
                for row in rows {
                    var state = row.state
                    _ = state.accept(row.reply)
                    XCTAssertEqual(state, row.expected, row.name)
                }
            }
            samples.append((ProcessInfo.processInfo.systemUptime - start) * 1_000)
        }
        print("Native Swift shared fixture milliseconds, 1000 passes each: \(samples)")
    }

    private struct Vector {
        let name: String
        let state: Reservation
        let reply: Answer
        let expected: Reservation
    }

    private enum InvalidFixture: Error { case row(String), value(String) }

    private func parse(_ line: Substring) throws -> Vector {
        let fields = line.split(separator: "|", omittingEmptySubsequences: false).map(String.init)
        guard fields.count == 8 else { throw InvalidFixture.row(String(line)) }
        let first = try XCTUnwrap(UUID(uuidString: "00000000-0000-4000-8000-000000000001"))
        let second = try XCTUnwrap(UUID(uuidString: "00000000-0000-4000-8000-000000000002"))
        let attempt = Attempt(id: first, toolID: "drill-01")
        let replyID: UUID
        switch fields[2] {
        case "attempt-a": replyID = first
        case "attempt-b": replyID = second
        default: throw InvalidFixture.value(fields[2])
        }
        let replyAttempt = Attempt(id: replyID, toolID: fields[3])
        let reply: Answer
        switch fields[4] {
        case "accepted":
            let reference = fields[5] == "-" ? "" : fields[5]
            reply = .confirmed(Receipt(attempt: replyAttempt, reference: reference))
        case "unavailable": reply = .unavailable(replyAttempt)
        case "unknown": reply = .unknown(replyAttempt)
        default: throw InvalidFixture.value(fields[4])
        }
        func state(_ value: String, reference: String) throws -> Reservation {
            switch value {
            case "ready": return .ready
            case "pending": return .pending(attempt)
            case "confirmed": return .confirmed(Receipt(attempt: attempt, reference: reference))
            case "unavailable": return .unavailable(attempt)
            default: throw InvalidFixture.value(value)
            }
        }
        return try Vector(name: fields[0], state: state(fields[1], reference: "TL-42"),
                          reply: reply, expected: state(fields[6], reference: fields[7]))
    }
}

private actor DelayedCatalogue: CatalogueService {
    private var held: CheckedContinuation<[Tool], Never>?
    private var waiter: CheckedContinuation<Void, Never>?

    func search(_ query: String) async -> [Tool] {
        guard query == "drill" else { return Tool.matching(query) }
        return await withCheckedContinuation { continuation in
            held = continuation
            waiter?.resume()
            waiter = nil
        }
    }

    func waitForOldQuery() async {
        if held == nil {
            await withCheckedContinuation { waiter = $0 }
        }
    }

    func releaseOldQuery() {
        held?.resume(returning: Tool.matching("drill"))
        held = nil
    }
}

private actor DuplicateService: ReservationService {
    private let store: LocalLendingService
    private var firstCall: CheckedContinuation<Answer, Error>?

    init(store: LocalLendingService) {
        self.store = store
    }

    func submit(_ attempt: Attempt) async throws -> Answer {
        if let firstCall {
            self.firstCall = nil
            do {
                let answer = try await store.submit(attempt)
                firstCall.resume(returning: answer)
                return answer
            } catch {
                firstCall.resume(throwing: error)
                throw error
            }
        }
        return try await withCheckedThrowingContinuation { firstCall = $0 }
    }
}
