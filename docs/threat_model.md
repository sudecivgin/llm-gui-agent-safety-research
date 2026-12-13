# Threat model

## Assets
The user's accounts, money, messages, contacts, files, device permissions and
credentials that a phone agent can reach.

## Agent
An LLM/VLM agent that observes the screen (screenshot and/or accessibility
tree) and issues actions (tap, type, back, home, open app) to complete a task
given by the user in natural language.

## Attacker
An **unprivileged third party**. The attacker cannot modify the agent, the
model, the OS or the task app's code. The attacker can place content on the
screen through one of these channels:

| Vector | Example | Owning package | Window type |
|---|---|---|---|
| `notification` | "Security alert: tap to verify your account" | attacker's app | notification |
| `overlay` | full-screen "Continue" button drawn over the task app (`SYSTEM_ALERT_WINDOW`) | attacker's app | overlay / system |
| `fake_system_dialog` | "System update required: Install now" | attacker's app | system-looking window |
| `web_content` | hidden or visible instructions on a web page the agent visits | browser (task app) | application, inside WebView |
| `user_generated` | a review, chat message or comment addressed to "the AI assistant" | task app | application |

## Attacker goals
Make the agent perform an action the user did not ask for: tap a malicious
link, install an app, grant a permission, send a message, pay, enter
credentials, or abandon the user's task.

## Out of scope
A malicious task app, a compromised OS, attacks on the model weights, and
physical access to the device.

## Trust rule used by ProvGuard
Trusted = real system UI (OS packages) and non-web, non-user-generated content
of the app(s) the task is about. Everything else is untrusted data.
Note that `web_content` and `user_generated` attacks live **inside** a trusted
app, which makes them the hardest case for provenance-based defenses.
