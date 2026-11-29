package org.chwezi.lending

data class Attempt(val id: String, val toolId: String)

sealed interface State {
    data object Ready : State
    data class Pending(val attempt: Attempt) : State
    data class Confirmed(val attempt: Attempt, val reference: String) : State
    data class Unavailable(val attempt: Attempt) : State
}

sealed interface Outcome {
    data class Accepted(val reference: String) : Outcome
    data object Unavailable : Outcome
    data object Unknown : Outcome
}

data class Reply(val attempt: Attempt, val outcome: Outcome)

fun applyReply(current: State, reply: Reply): State {
    if (current !is State.Pending || current.attempt != reply.attempt) return current
    return when (val outcome = reply.outcome) {
        is Outcome.Accepted -> if (outcome.reference.isBlank()) current
            else State.Confirmed(current.attempt, outcome.reference)
        Outcome.Unavailable -> State.Unavailable(current.attempt)
        Outcome.Unknown -> current
    }
}
