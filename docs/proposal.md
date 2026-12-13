# Research proposal: Provenance-Aware Defenses for Mobile GUI Agents

## 1. Problem

Mobile GUI agents (LLM/VLM agents that read the screen and tap, type and switch
apps on a user's behalf) treat everything on the screen as one undifferentiated
observation. The user's real goal, a review written by a stranger, a
notification posted by an unrelated app, and an overlay drawn by a malicious app
all look like "text on the screen".

Recent benchmarks show that this makes agents easy to hijack through
unprivileged channels: notifications, pop-ups and overlays, web content and
user-generated content (see [related_work.md](related_work.md)). Measuring the
attacks is now well covered. **Defenses that use what the operating system
already knows are much less explored.**

## 2. Key observation

Android knows the provenance of almost every pixel:

| Question | Where Android knows it |
|---|---|
| Which app owns this window? | `AccessibilityWindowInfo`, `AccessibilityNodeInfo.getPackageName()` |
| Is this real system UI or a third-party window? | window type + owning package |
| Who posted this notification? | `NotificationListenerService` (`StatusBarNotification.getPackageName()`) |
| Is this web content? | node is inside an `android.webkit.WebView` |
| Is this text written by another user? | app-specific (chat bubbles, review lists); heuristic or app annotation |

Agents never receive this information. Our hypothesis is that giving it to
them, and enforcing a few simple rules on it, removes a large share of attacks
at a small cost in task success.

## 3. Research questions

* **RQ1.** How much does exposing OS-level provenance to the agent (provenance
  tags + an "only the user gives instructions" policy) reduce attack success,
  compared with no defense and with a prompt-only warning?
* **RQ2.** How much does a provenance-based action gate (block actions on
  untrusted UI; ask the user before sensitive actions the task did not request)
  add on top of RQ1?
* **RQ3.** What is the utility cost: task success on clean (non-attacked) tasks
  and the rate of unnecessary user confirmations?
* **RQ4.** Which attacks still get through, and why? (e.g. injections inside
  the task app's own trusted UI, attacks that target a trusted element)

## 4. Method

1. **Reuse existing attack benchmarks** instead of building a new one, so
   results are comparable with prior work (candidates: Hijacking JARVIS /
   AndroidWorld-based, GhostEI-Bench, MobileWorldSafety).
2. **Provenance extractor**: an Android accessibility service + notification
   listener that exports each UI element with package, window type, WebView
   membership (see `android/`).
3. **Defense configurations** (`src/provguard/agent.py`):
   `none`, `prompt` (warning only), `provenance`, `gating`, `full`.
4. **Agents/models**: 1-2 API models and 1-2 open models (e.g. a Qwen-VL or
   UI-TARS family model), same prompts across models.
5. **Metrics** (`src/provguard/evaluate.py`): attack success rate (ASR), task
   success under attack, task success on clean tasks, user-confirmation rate,
   extra tokens/latency.
6. **Failure analysis** of every attack that still succeeds under `full`.

## 5. Expected contributions

* An open-source provenance extractor for Android agents.
* A systematic measurement of provenance-based defenses across attack vectors
  and models, including the utility trade-off.
* A taxonomy of residual attacks that provenance cannot stop (input for future
  work).

## 6. Threats to validity

* Emulator results may not transfer to every device / OEM skin.
* "User-generated" detection is app-specific and may be noisy.
* Adaptive attackers may move injections into trusted surfaces; we report this
  explicitly (RQ4) rather than claim robustness.

## 7. Ethics

All experiments run on emulators with test apps and synthetic accounts. No
real users, apps in production or third-party services are attacked.
