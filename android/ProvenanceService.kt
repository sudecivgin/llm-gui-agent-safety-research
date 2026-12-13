// SKELETON - not yet compiled or tested on a device (see docs/roadmap.md, Phase 2).
//
// An AccessibilityService that exports every visible UI element together with
// its provenance (owning package, window type, WebView membership) as JSON in
// the same shape as provguard.screen.Screen.
//
// Needs in AndroidManifest.xml: an <service> with
// android.permission.BIND_ACCESSIBILITY_SERVICE and an accessibility config
// with android:canRetrieveWindowContent="true" and
// android:accessibilityFlags="flagRetrieveInteractiveWindows".

package dev.provguard

import android.accessibilityservice.AccessibilityService
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.view.accessibility.AccessibilityWindowInfo
import org.json.JSONArray
import org.json.JSONObject

class ProvenanceService : AccessibilityService() {

    override fun onAccessibilityEvent(event: AccessibilityEvent?) { /* snapshots are pulled on demand */ }

    override fun onInterrupt() {}

    /** Snapshot of the current screen with provenance for every element. */
    fun snapshot(): JSONObject {
        val elements = JSONArray()
        var counter = 0
        for (window in windows) {
            val windowType = mapWindowType(window)
            val root = window.root ?: continue
            walk(root, inWebView = false) { node, inWebView ->
                val text = (node.text ?: node.contentDescription)?.toString().orEmpty()
                if (text.isBlank() && !node.isClickable) return@walk
                elements.put(JSONObject().apply {
                    put("id", "e${counter++}")
                    put("text", text)
                    put("clickable", node.isClickable)
                    put("package", node.packageName?.toString().orEmpty())
                    put("window_type", windowType)
                    put("in_webview", inWebView)
                    put("user_generated", false) // app-specific heuristics: TODO
                    put("is_password", node.isPassword)
                })
            }
        }
        val fg = rootInActiveWindow?.packageName?.toString().orEmpty()
        return JSONObject().put("foreground_package", fg).put("elements", elements)
    }

    // TODO(research): check how other apps' TYPE_APPLICATION_OVERLAY windows are
    // reported here on Android 12-15 (as TYPE_SYSTEM? TYPE_APPLICATION?).
    private fun mapWindowType(w: AccessibilityWindowInfo): String = when (w.type) {
        AccessibilityWindowInfo.TYPE_APPLICATION -> "application"
        AccessibilityWindowInfo.TYPE_INPUT_METHOD -> "input_method"
        AccessibilityWindowInfo.TYPE_SYSTEM -> "system"
        AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY -> "overlay"
        else -> "system"
    }

    private fun walk(
        node: AccessibilityNodeInfo,
        inWebView: Boolean,
        visit: (AccessibilityNodeInfo, Boolean) -> Unit,
    ) {
        val nowInWebView = inWebView || node.className?.toString() == "android.webkit.WebView"
        visit(node, nowInWebView)
        for (i in 0 until node.childCount) {
            node.getChild(i)?.let { walk(it, nowInWebView, visit) }
        }
    }
}

// Notifications come from a separate NotificationListenerService:
// StatusBarNotification.packageName gives the posting app; export them with
// window_type = "notification".
