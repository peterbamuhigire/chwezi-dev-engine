package org.chwezi.toollibrary

import android.content.Context
import android.util.AtomicFile
import android.util.Log
import java.io.File
import java.io.FileNotFoundException
import java.io.IOException
import java.util.UUID
import java.util.concurrent.Executors
import org.chwezi.lending.Attempt
import org.chwezi.lending.Outcome
import org.chwezi.lending.Reply
import org.chwezi.lending.State
import org.chwezi.lending.applyReply

internal data class Tool(
    val id: String, val name: String, val category: String, val description: String, val available: Boolean
)

internal val tools = listOf(
    Tool("drill-01", "Cordless drill", "Drilling & fixing",
        "An 18-volt drill for pilot holes and everyday repairs. Includes a charged battery and a bit set.", true),
    Tool("saw-02", "Hand saw", "Cutting",
        "A fine-tooth hand saw for straight cuts in softwood and plywood.", false)
)

internal fun findTools(query: String): List<Tool> = tools.filter {
    it.name.contains(query.trim(), ignoreCase = true) ||
        it.category.contains(query.trim(), ignoreCase = true)
}

internal val reservationWorker = Executors.newSingleThreadExecutor()

internal class LendingStore(context: Context) {
    private val journal = AtomicFile(File(context.filesDir, "attempt.txt"))
    private val serviceDirectory = File(context.filesDir, "fixture-service")

    fun read(): State {
        val fields = readRecord(journal) ?: return State.Ready
        if (fields.size != 4) throw IOException("Invalid journal")
        val (phase, id, toolId, reference) = fields
        val attempt = Attempt(id, toolId)
        val canonicalId = try {
            UUID.fromString(id).toString()
        } catch (exception: IllegalArgumentException) {
            throw IOException("Invalid attempt ID", exception)
        }
        if (canonicalId != id || tools.none { it.id == toolId }) {
            throw IOException("Invalid attempt identity")
        }
        return when (phase) {
            "pending" -> State.Pending(attempt)
            "confirmed" -> {
                if (reference.isBlank()) throw IOException("Missing reference")
                State.Confirmed(attempt, reference)
            }
            "unavailable" -> State.Unavailable(attempt)
            else -> throw IOException("Unrecognized phase")
        }
    }

    private fun save(state: State) {
        val fields = when (state) {
            State.Ready -> error("A reservation attempt cannot be erased")
            is State.Pending -> listOf("pending", state.attempt.id, state.attempt.toolId, "")
            is State.Confirmed -> listOf("confirmed", state.attempt.id, state.attempt.toolId, state.reference)
            is State.Unavailable -> listOf("unavailable", state.attempt.id, state.attempt.toolId, "")
        }
        writeRecord(journal, fields)
    }

    fun begin(toolId: String): State {
        val current = read()
        if (current != State.Ready) return current
        val pending = State.Pending(Attempt(UUID.randomUUID().toString(), toolId))
        save(pending)
        if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "journal_pending ${pending.attempt.id} $toolId")
        return pending
    }

    fun dismissUnavailable(rejected: State.Unavailable): State {
        val current = read()
        if (current != rejected) return current
        journal.delete()
        return read().also {
            if (it != State.Ready) throw IOException("Could not dismiss rejected attempt")
        }
    }

    fun submit(pending: State.Pending, dropReply: Boolean, challenge: Boolean): State {
        val current = read()
        if (current != pending) return current
        val reply = serviceReply(pending.attempt)
        if (dropReply) return current
        if (challenge) {
            val wrongTool = tools.first { it.id != pending.attempt.toolId }.id
            val stray = reply.copy(attempt = pending.attempt.copy(toolId = wrongTool))
            check(consume(stray) == pending)
            if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "wrong_tool_ignored")
        }
        val result = consume(reply)
        if (challenge) {
            check(consume(reply) == result)
            if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "duplicate_reply_ignored")
        }
        return result
    }

    private fun consume(reply: Reply): State {
        val current = read()
        val next = applyReply(current, reply)
        if (next != current) save(next)
        return next
    }

    private fun serviceReply(attempt: Attempt): Reply {
        val record = AtomicFile(File(serviceDirectory, attempt.id))
        val existing = readRecord(record)
        if (existing != null) {
            if (existing.size != 2 || existing[0] != attempt.toolId) {
                throw IOException("Attempt already bound to another tool")
            }
            if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "service_replayed ${attempt.id}")
            return Reply(attempt, if (existing[1].isEmpty()) Outcome.Unavailable else Outcome.Accepted(existing[1]))
        }
        val tool = tools.single { it.id == attempt.toolId }
        val reference = if (tool.available && !isReserved(tool.id)) {
            "TL-${attempt.id.take(8).uppercase()}"
        } else {
            ""
        }
        writeRecord(record, listOf(tool.id, reference))
        if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "service_committed ${attempt.id} ${tool.id} $reference")
        return Reply(attempt, if (reference.isEmpty()) Outcome.Unavailable else Outcome.Accepted(reference))
    }

    private fun isReserved(toolId: String): Boolean {
        if (!serviceDirectory.exists()) return false
        val files = serviceDirectory.listFiles() ?: throw IOException("Service records unavailable")
        return files.filterNot { it.name.endsWith(".new") }
            .map { it.name.removeSuffix(".bak") }
            .distinct()
            .any { id ->
                val fields = readRecord(AtomicFile(File(serviceDirectory, id))) ?: return@any false
                if (fields.size != 2) throw IOException("Invalid service record")
                fields[0] == toolId && fields[1].isNotBlank()
            }
    }

    private fun readRecord(file: AtomicFile): List<String>? = try {
        file.readFully().decodeToString().split('|')
    } catch (exception: FileNotFoundException) {
        if (file.baseFile.exists()) throw exception
        null
    }

    private fun writeRecord(file: AtomicFile, fields: List<String>) {
        val stream = file.startWrite()
        try {
            stream.write(fields.joinToString("|").encodeToByteArray())
            stream.fd.sync()
            file.finishWrite(stream)
        } catch (exception: IOException) {
            file.failWrite(stream)
            throw exception
        }
        if (readRecord(file) != fields) throw IOException("Saved record could not be read back")
    }
}
