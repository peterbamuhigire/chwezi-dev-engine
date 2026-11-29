import Foundation
import XCTest
@testable import LendingCore

final class LendingTests: XCTestCase {
    func testLostAcknowledgementSurvivesNewClientAndServiceInstances() async throws {
        let folder = temporaryDirectory()
        let journal = folder.appendingPathComponent("client.json")
        let ledger = folder.appendingPathComponent("service.json")
        let first = Borrowing(journal: journal,
                              service: LocalLendingService(ledger: ledger, dropFirstAcknowledgement: true))
        let pending = try await first.begin(toolID: "drill-01")
        guard case .pending(let attempt) = pending else { return XCTFail("Expected a durable attempt") }

        do {
            _ = try await first.check(attempt)
            XCTFail("Expected the committed response to be dropped")
        } catch ServiceFault.lostAcknowledgement {
            let records = try JSONFile.load([Answer].self, from: ledger, or: [])
            XCTAssertEqual(records.count, 1)
            let second = Borrowing(journal: journal, service: LocalLendingService(ledger: ledger))
            let restored = try await second.restore()
            XCTAssertEqual(restored, .pending(attempt))
            let recovered = try await second.check(attempt)
            guard case .confirmed(let receipt) = recovered else { return XCTFail("Expected receipt") }
            XCTAssertEqual(records, [.confirmed(receipt)])
            let relaunched = Borrowing(journal: journal, service: LocalLendingService(ledger: ledger))
            let final = try await relaunched.restore()
            XCTAssertEqual(final, .confirmed(receipt))
            XCTAssertEqual(try JSONFile.load([Answer].self, from: ledger, or: []), records)
        }
    }

    func testUnavailableTerminatesWithoutCreatingServiceRecord() async throws {
        let folder = temporaryDirectory()
        let ledger = folder.appendingPathComponent("service.json")
        let client = Borrowing(journal: folder.appendingPathComponent("client.json"),
                               service: LocalLendingService(ledger: ledger))
        let state = try await client.begin(toolID: "saw-02")
        guard case .pending(let attempt) = state else { return XCTFail("Expected an attempt") }
        let result = try await client.check(attempt)
        XCTAssertEqual(result, .unavailable(attempt))
        XCTAssertTrue(try JSONFile.load([Answer].self, from: ledger, or: []).isEmpty)
    }

    func testSecondAvailableToolIsADistinctIntent() async throws {
        let folder = temporaryDirectory()
        let ledger = folder.appendingPathComponent("service.json")
        let service = LocalLendingService(ledger: ledger, availableToolIDs: ["drill-01", "saw-02"])
        let client = Borrowing(journal: folder.appendingPathComponent("client.json"), service: service)
        guard case .pending(let attempt) = try await client.begin(toolID: "drill-01") else {
            return XCTFail("Expected first attempt")
        }
        let confirmed = try await client.check(attempt)
        do {
            _ = try await client.begin(toolID: "saw-02")
            XCTFail("Expected the single active reservation limit")
        } catch BorrowingConflict.activeReservation(let existing) {
            XCTAssertEqual(existing, confirmed)
        }
        XCTAssertEqual(try JSONFile.load([Answer].self, from: ledger, or: []).map(\.attempt), [attempt])

        // An independent borrower with a different attempt cannot reserve the drill again.
        let otherAttempt = Attempt(toolID: "drill-01")
        let soldOut = try await service.submit(otherAttempt)
        XCTAssertEqual(soldOut, .unavailable(otherAttempt))
        // Verify the negative control really was available to the service.
        guard case .confirmed = try await service.submit(Attempt(toolID: "saw-02")) else {
            return XCTFail("Expected the alternate tool to be available")
        }
    }

    func testWrongItemCannotConfirmCurrentAttempt() async throws {
        let folder = temporaryDirectory()
        let client = Borrowing(journal: folder.appendingPathComponent("client.json"),
                               service: MismatchedReceipt())
        let state = try await client.begin(toolID: "drill-01")
        guard case .pending(let attempt) = state else { return XCTFail("Expected an attempt") }
        let result = try await client.check(attempt)
        XCTAssertEqual(result, .pending(attempt))
    }

    func testCorruptJournalCannotStartAnotherAttempt() async throws {
        let folder = temporaryDirectory()
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let journal = folder.appendingPathComponent("client.json")
        let ledger = folder.appendingPathComponent("service.json")
        let corrupt = Data("invalid data".utf8)
        try corrupt.write(to: journal)
        let client = Borrowing(journal: journal, service: LocalLendingService(ledger: ledger))
        do {
            _ = try await client.begin(toolID: "drill-01")
            XCTFail("Expected unreadable history to block submission")
        } catch is DecodingError {
            XCTAssertEqual(try Data(contentsOf: journal), corrupt)
            XCTAssertTrue(try JSONFile.load([Answer].self, from: ledger, or: []).isEmpty)
        }
    }

    private func temporaryDirectory() -> URL {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        addTeardownBlock {
            if FileManager.default.fileExists(atPath: directory.path) {
                try FileManager.default.removeItem(at: directory)
            }
        }
        return directory
    }
}

private struct MismatchedReceipt: ReservationService {
    func submit(_ attempt: Attempt) async throws -> Answer {
        .confirmed(Receipt(attempt: Attempt(id: attempt.id, toolID: "saw-02"), reference: "invalid"))
    }
}
