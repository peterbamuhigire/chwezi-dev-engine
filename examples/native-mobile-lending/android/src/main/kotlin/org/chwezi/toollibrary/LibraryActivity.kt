package org.chwezi.toollibrary

import android.app.Activity
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.text.InputType
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.inputmethod.InputMethodManager
import android.window.OnBackInvokedCallback
import android.window.OnBackInvokedDispatcher
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.chwezi.lending.State
import java.io.IOException

class LibraryActivity : Activity() {
    private val main = Handler(Looper.getMainLooper())
    private val ink = Color.rgb(28, 43, 36)
    private val accent = Color.rgb(23, 84, 62)
    private val muted = Color.rgb(63, 86, 74)
    private val paper = Color.rgb(248, 247, 241)
    private lateinit var store: LendingStore
    private lateinit var page: LinearLayout
    private lateinit var scroll: ScrollView
    private lateinit var results: LinearLayout
    private var generation = 0L
    private var searchTask: Runnable? = null
    private var heldDrillReply: Runnable? = null
    private var unregisterBack: (() -> Unit)? = null
    private var query = ""
    private var selected: Tool? = null
    private var state: State = State.Ready

    private val dropReply get() = BuildConfig.DEBUG && intent.getBooleanExtra("drop_reply", false)
    private val race get() = BuildConfig.DEBUG && intent.getBooleanExtra("late_search", false)
    private val challenge get() = BuildConfig.DEBUG && intent.getBooleanExtra("repeat_reply", false)
    private val longLabel get() = BuildConfig.DEBUG && intent.getBooleanExtra("long_label", false)
    private val unavailable get() = BuildConfig.DEBUG && intent.getBooleanExtra("allow_unavailable", false)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (BuildConfig.DEBUG && savedInstanceState != null) {
            Log.i("ToolLibraryTrial", "activity_recreated instance=${System.identityHashCode(this)}" +
                " font_scale=${resources.configuration.fontScale}")
        }
        query = savedInstanceState?.getString("query").orEmpty()
        selected = tools.find { it.id == savedInstanceState?.getString("selected") }
        store = LendingStore(applicationContext)
        busy("Opening Tool Library")
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            val appearance = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS or
                WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS
            window.decorView.post {
                window.insetsController?.setSystemBarsAppearance(appearance, appearance)
            }
        } else {
            @Suppress("DEPRECATION")
            window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or
                View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        }
        work { store.read() }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        outState.putString("query", query)
        outState.putString("selected", selected?.id)
        super.onSaveInstanceState(outState)
    }

    override fun onDestroy() {
        unregisterBack?.invoke()
        heldDrillReply = null
        main.removeCallbacksAndMessages(null)
        super.onDestroy()
    }

    @Suppress("DEPRECATION")
    @Deprecated("Platform fallback for legacy Back dispatch")
    override fun onBackPressed() {
        if (state == State.Ready && selected != null) {
            selected = null
            catalog()
        } else {
            super.onBackPressed()
        }
    }

    private fun work(operation: () -> State) {
        val started = SystemClock.elapsedRealtimeNanos()
        reservationWorker.execute {
            val result = try {
                Result.success(operation())
            } catch (exception: IOException) {
                Result.failure(exception)
            }
            main.post {
                if (isDestroyed) return@post
                result.onSuccess {
                    render(it)
                    if (it is State.Confirmed && BuildConfig.DEBUG && android.os.Build.VERSION.SDK_INT >= 29) {
                        val committed = SystemClock.elapsedRealtimeNanos()
                        page.viewTreeObserver.registerFrameCommitCallback {
                            val elapsed = (SystemClock.elapsedRealtimeNanos() - started) / 1_000_000.0
                            val frame = (SystemClock.elapsedRealtimeNanos() - committed) / 1_000_000.0
                            Log.i("ToolLibraryTrial", "receipt_frame_ms=${"%.2f".format(java.util.Locale.ROOT, elapsed)} render_ms=${"%.2f".format(java.util.Locale.ROOT, frame)}")
                        }
                    }
                }.onFailure { storageError() }
            }
        }
    }

    private fun render(value: State) {
        state = value
        when (value) {
            State.Ready -> selected?.let(::detail) ?: catalog()
            is State.Pending -> {
                startScreen("Reservation pending")
                panel().apply {
                    addView(body(name(value.attempt.toolId), 24, bold = true))
                    addView(body("The library may already have saved your reservation. Check to recover the same reference."))
                }
                action("Check reservation") {
                    busy("Checking reservation")
                    work { store.submit(value, dropReply = false, challenge = challenge) }
                }
            }
            is State.Confirmed -> {
                startScreen("Ready for collection")
                panel().apply {
                    addView(body("Reservation reference", 15, color = muted))
                    addView(body(value.reference, 30, bold = true, color = accent))
                    addView(body(name(value.attempt.toolId), 22, bold = true), margin(top = 16))
                    addView(body("Show this reference when collecting your tool."), margin(top = 8))
                }
                page.addView(body("Collect at the library desk", 20, bold = true), margin(top = 20))
                page.addView(body("Tuesday–Saturday, 9 am–5 pm"), margin(top = 4))
            }
            is State.Unavailable -> {
                startScreen("Tool unavailable")
                page.addView(body("${name(value.attempt.toolId)} cannot be reserved. The library did not create a reservation."))
                action("Browse tools") {
                    selected = null
                    query = ""
                    busy("Opening tool catalogue")
                    work { store.dismissUnavailable(value) }
                }
            }
        }
    }

    private fun catalog() {
        startScreen("Borrow a tool")
        page.addView(body("Find a tool and reserve it for collection.", color = muted), margin(top = 0, bottom = 20))
        val search = EditText(this).apply {
            hint = "Search tools"
            setText(query)
            inputType = InputType.TYPE_CLASS_TEXT
            isSingleLine = true
            textSize = 17f
            setTextColor(ink)
            setHintTextColor(muted)
            minimumHeight = dp(56)
            setPadding(dp(16), dp(8), dp(16), dp(8))
            background = surface(Color.WHITE, 14, Color.rgb(146, 169, 155))
        }
        page.addView(search, margin(bottom = 18))
        results = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
        }
        page.addView(results, margin())
        showResults(findTools(query))
        search.addTextChangedListener(object : android.text.TextWatcher {
            override fun beforeTextChanged(text: CharSequence?, start: Int, count: Int, after: Int) = Unit
            override fun onTextChanged(text: CharSequence?, start: Int, before: Int, count: Int) {
                requestSearch(text.toString())
            }
            override fun afterTextChanged(text: android.text.Editable?) = Unit
        })
    }

    private fun requestSearch(next: String) {
        query = next
        val request = ++generation
        searchTask?.let {
            main.removeCallbacks(it)
            if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "search_cancelled")
        }
        results.removeAllViews()
        results.addView(body("Searching tools…"))
        searchTask = Runnable {
            searchTask = null
            val matches = findTools(next)
            val deliver = Runnable {
                if (request == generation && selected == null) {
                    showResults(matches)
                    if (BuildConfig.DEBUG) Log.i("ToolLibraryTrial", "search_applied query=$next")
                    if (race && next == "saw") {
                        heldDrillReply?.let { reply ->
                            heldDrillReply = null
                            main.post(reply)
                        }
                    }
                } else if (BuildConfig.DEBUG) {
                    Log.i("ToolLibraryTrial", "search_stale_ignored query=$next")
                }
            }
            if (race && next == "drill") {
                // The fixture models a response that survives cancellation of older work.
                heldDrillReply = deliver
                Log.i("ToolLibraryTrial", "search_held query=drill")
            } else {
                deliver.run()
            }
        }.also { main.postDelayed(it, if (race) 300L else 120L) }
    }

    private fun showResults(matching: List<Tool>) {
        results.removeAllViews()
        results.addView(body(if (matching.size == 1) "1 tool" else "${matching.size} tools", 15, color = muted),
            margin(bottom = 9))
        if (matching.isEmpty()) {
            results.addView(body("No matching tools. Try a tool name like drill or saw."))
        }
        matching.forEach { tool ->
            val label = "${name(tool.id)}\n${tool.category} · ${availability(tool)}"
            results.addView(button(label, primary = false).apply {
                setOnClickListener {
                    ++generation
                    getSystemService(InputMethodManager::class.java).hideSoftInputFromWindow(windowToken, 0)
                    selected = tool
                    detail(tool)
                }
            }, margin(bottom = 10))
        }
    }

    private fun detail(tool: Tool) {
        startScreen(name(tool.id), back = { selected = null; catalog() })
        panel().apply {
            addView(body(availability(tool), 16, bold = true, color = if (tool.available) accent else muted))
            addView(body(tool.description), margin(top = 10))
        }
        if (tool.available || unavailable) {
            page.addView(body("Collect at the library desk", 20, bold = true), margin(top = 20))
            page.addView(body("Tuesday–Saturday, 9 am–5 pm"), margin(top = 4, bottom = 20))
            action("Reserve for collection") {
                busy("Saving reservation")
                work {
                    val saved = store.begin(tool.id)
                    if (saved is State.Pending) store.submit(saved, dropReply, challenge) else saved
                }
            }
        }
    }

    private fun busy(message: String) {
        startScreen(message)
        page.accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
    }

    private fun storageError() {
        startScreen("Couldn’t read the reservation")
        page.addView(body("Check the saved status before making a new request."))
        action("Reload status") { busy("Checking stored status"); work { store.read() } }
    }

    private fun startScreen(title: String, back: (() -> Unit)? = null) {
        unregisterBack?.invoke()
        unregisterBack = null
        if (android.os.Build.VERSION.SDK_INT >= 33 && back != null) {
            val callback = OnBackInvokedCallback { back() }
            val dispatcher = onBackInvokedDispatcher
            dispatcher.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, callback)
            unregisterBack = { dispatcher.unregisterOnBackInvokedCallback(callback) }
        }
        scroll = ScrollView(this).apply {
            isFillViewport = true
            setBackgroundColor(paper)
            setOnApplyWindowInsetsListener { view, insets ->
                if (android.os.Build.VERSION.SDK_INT >= 30) {
                    val bars = insets.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout())
                    val ime = insets.getInsets(WindowInsets.Type.ime())
                    view.setPadding(bars.left, bars.top, bars.right, maxOf(bars.bottom, ime.bottom))
                } else {
                    @Suppress("DEPRECATION")
                    view.setPadding(insets.systemWindowInsetLeft, insets.systemWindowInsetTop,
                        insets.systemWindowInsetRight, insets.systemWindowInsetBottom)
                }
                insets
            }
        }
        val outer = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            isFocusableInTouchMode = true
        }
        page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            val horizontal = dp(24)
            setPadding(horizontal, dp(26), horizontal, dp(28))
        }
        val width = minOf(resources.displayMetrics.widthPixels, dp(620))
        outer.addView(page, LinearLayout.LayoutParams(width, LinearLayout.LayoutParams.WRAP_CONTENT))
        scroll.addView(outer)
        setContentView(scroll)
        outer.requestFocus()
        page.addView(body("Tool Library", 17, bold = true, color = accent), margin(bottom = 18))
        if (back != null) {
            page.addView(button("Back to tools", primary = false).apply {
                setOnClickListener { back() }
            }, margin(bottom = 12))
        }
        page.addView(body(title, 35, bold = true).apply {
            isAccessibilityHeading = true
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
            accessibilityPaneTitle = title
        }, margin(bottom = 14))
        scroll.requestApplyInsets()
    }

    private fun panel(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(dp(20), dp(20), dp(20), dp(20))
        background = surface(Color.rgb(232, 240, 229), 18)
        page.addView(this, margin())
    }

    private fun action(text: String, handle: () -> Unit) {
        page.addView(button(text, primary = true).apply {
            setOnClickListener { handle() }
        }, margin(top = 12))
    }

    private fun button(label: String, primary: Boolean): Button = Button(this).apply {
        text = label
        isAllCaps = false
        gravity = Gravity.START or Gravity.CENTER_VERTICAL
        textSize = 17f
        minimumHeight = dp(56)
        minHeight = dp(56)
        setPadding(dp(16), dp(12), dp(16), dp(12))
        setTextColor(if (primary) Color.WHITE else ink)
        background = android.graphics.drawable.RippleDrawable(
            ColorStateList.valueOf(if (primary) 0x33FFFFFF else 0x220F4F39),
            if (primary) surface(accent, 14) else surface(Color.WHITE, 14, Color.rgb(190, 204, 194)),
            null
        )
    }

    private fun body(value: String, size: Int = 17, bold: Boolean = false, color: Int = ink) =
        TextView(this).apply {
            text = value
            textSize = size.toFloat()
            setTextColor(color)
            if (bold) typeface = Typeface.DEFAULT_BOLD
            setLineSpacing(dp(3).toFloat(), 1f)
        }

    private fun surface(fill: Int, radius: Int, stroke: Int? = null) = GradientDrawable().apply {
        setColor(fill)
        cornerRadius = dp(radius).toFloat()
        if (stroke != null) setStroke(dp(1), stroke)
    }

    private fun margin(top: Int = 0, bottom: Int = 0) = LinearLayout.LayoutParams(
        MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT
    ).apply { setMargins(0, dp(top), 0, dp(bottom)) }

    private fun dp(value: Int) = (value * resources.displayMetrics.density + 0.5f).toInt()

    private fun name(toolId: String): String = tools.single { it.id == toolId }.name.let {
        if (longLabel && toolId == "drill-01") "Cordless drill with rechargeable battery, carry case and masonry bit collection"
        else it
    }

    private fun availability(tool: Tool) = if (tool.available) "Available" else "On loan"
}
