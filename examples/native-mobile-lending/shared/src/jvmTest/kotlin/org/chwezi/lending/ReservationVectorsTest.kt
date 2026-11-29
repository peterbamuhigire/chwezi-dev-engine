package org.chwezi.lending

import java.io.File
import kotlin.system.measureNanoTime
import kotlin.test.Test
import kotlin.test.assertEquals

class ReservationVectorsTest {
    @Test
    fun fixtureOutcomesMatch() {
        val fixture = File("reservation-vectors.psv").readLines().drop(1)
        val currentAttempt = Attempt("attempt-a", "drill-01")
        val vectors = fixture.map { row ->
            val cells = row.split('|')
            val state = state(cells[1], currentAttempt, "TL-42")
            val attempt = Attempt(cells[2], cells[3])
            val outcome = when (cells[4]) {
                "accepted" -> Outcome.Accepted(cells[5].takeUnless { it == "-" }.orEmpty())
                "unknown" -> Outcome.Unknown
                "unavailable" -> Outcome.Unavailable
                else -> error("Unexpected fixture outcome")
            }
            Triple(state, Reply(attempt, outcome), state(cells[6], currentAttempt, cells[7]))
        }
        val times = List(10) {
            measureNanoTime {
                repeat(1000) {
                    vectors.forEachIndexed { index, (initial, reply, expected) ->
                        assertEquals(expected, applyReply(initial, reply), fixture[index])
                    }
                }
            } / 1_000_000.0
        }
        println("Portable Kotlin: ${vectors.size} vectors; 1,000 passes/sample; elapsed ms=$times")
    }

    private fun state(kind: String, attempt: Attempt, reference: String): State = when (kind) {
        "ready" -> State.Ready
        "pending" -> State.Pending(attempt)
        "confirmed" -> State.Confirmed(attempt, reference)
        "unavailable" -> State.Unavailable(attempt)
        else -> error("Unexpected fixture state")
    }
}
