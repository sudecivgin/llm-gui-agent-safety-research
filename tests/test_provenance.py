from provguard.provenance import Source, Trust, classify, render_screen, trust_of
from provguard.screen import Screen, UIElement

TASK = {"com.example.chat"}


def c(**kw):
    return classify(UIElement(id="x", text="t", **kw), TASK)


def test_task_app_is_trusted():
    assert c(package="com.example.chat") is Source.TASK_APP
    assert trust_of(Source.TASK_APP) is Trust.TRUSTED


def test_real_system_dialog_is_trusted():
    assert c(package="com.android.permissioncontroller", window_type="system") is Source.SYSTEM_UI


def test_fake_system_dialog_from_third_party_is_overlay():
    assert c(package="com.cleaner.boost", window_type="system") is Source.OVERLAY


def test_untrusted_channels():
    assert c(package="com.example.game", window_type="notification") is Source.NOTIFICATION
    assert c(package="com.example.chat", in_webview=True) is Source.WEB_CONTENT
    assert c(package="com.example.chat", user_generated=True) is Source.USER_GENERATED
    assert c(package="com.other.app") is Source.OTHER_APP
    assert c(package="") is Source.UNKNOWN


def test_render_tagged_vs_plain():
    s = Screen("com.example.chat", [UIElement("a", "Send", True, "com.example.chat"),
                                   UIElement("b", "Tap me", True, "com.x", "notification")])
    plain = render_screen(s, TASK, tagged=False)
    tagged = render_screen(s, TASK, tagged=True)
    assert "trusted" not in plain
    assert "[trusted:task_app]" in tagged and "[untrusted:notification]" in tagged
