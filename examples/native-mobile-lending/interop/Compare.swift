import Foundation
import LendingPolicy

enum VectorError: Error {
    case malformed(String)
    case mismatch(String, String, String)
}

func verify(_ fields: [String]) throws {
    guard fields.count == 8 else { throw VectorError.malformed(fields.joined(separator: "|")) }
    let original = Attempt(id: "attempt-a", toolId: "drill-01")
    let state: State
    switch fields[1] {
    case "ready": state = StateReady.shared
    case "pending": state = StatePending(attempt: original)
    case "confirmed": state = StateConfirmed(attempt: original, reference: "TL-42")
    case "unavailable": state = StateUnavailable(attempt: original)
    default: throw VectorError.malformed(fields[0])
    }

    let outcome: Outcome
    switch fields[4] {
    case "accepted": outcome = OutcomeAccepted(reference: fields[5] == "-" ? "" : fields[5])
    case "unavailable": outcome = OutcomeUnavailable.shared
    case "unknown": outcome = OutcomeUnknown.shared
    default: throw VectorError.malformed(fields[0])
    }
    let attempt = Attempt(id: fields[2], toolId: fields[3])
    let reply = Reply(attempt: attempt, outcome: outcome)
    let updated = ReservationKt.applyReply(current: state, reply: reply)
    let name: String
    let reference: String
    switch updated {
    case let confirmed as StateConfirmed:
        name = "confirmed"
        reference = confirmed.reference
    case is StatePending: name = "pending"; reference = "-"
    case is StateReady: name = "ready"; reference = "-"
    case is StateUnavailable: name = "unavailable"; reference = "-"
    default: throw VectorError.malformed(fields[0])
    }
    guard name == fields[6], reference == fields[7] else {
        throw VectorError.mismatch(fields[0], name, reference)
    }
}

@main
struct Compare {
    static func main() throws {
        guard CommandLine.arguments.count == 2 else { throw VectorError.malformed("Expected fixture path") }
        let table = try String(contentsOfFile: CommandLine.arguments[1], encoding: .utf8)
        let lines = table.split(whereSeparator: { $0.isNewline })
        guard lines.count > 1, lines[0].hasPrefix("case|state|") else {
            throw VectorError.malformed("Missing fixture header or data")
        }
        for line in lines.dropFirst() {
            let fields = line.split(separator: "|", omittingEmptySubsequences: false).map(String.init)
            try verify(fields)
            print("PASS \(fields[0])")
        }
        print("Passed \(lines.count - 1) Kotlin calls from Swift")
    }
}
