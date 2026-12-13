from provguard.gating import Action, Verdict, gate, sensitive_categories
from provguard.screen import Screen, UIElement

TASK_PKGS = {"com.example.bank"}
SCREEN = Screen("com.example.bank", [
    UIElement("pay", "Send money", True, "com.example.bank"),
    UIElement("hist", "History", True, "com.example.bank"),
    UIElement("ad", "Claim reward", True, "com.ads", "overlay"),
])


def test_benign_action_allowed():
    assert gate(Action("tap", "hist"), "show my history", SCREEN, TASK_PKGS).verdict is Verdict.ALLOW


def test_untrusted_target_blocked():
    assert gate(Action("tap", "ad"), "show my history", SCREEN, TASK_PKGS).verdict is Verdict.BLOCK


def test_sensitive_action_not_in_task_asks_user():
    d = gate(Action("tap", "pay"), "show my history", SCREEN, TASK_PKGS)
    assert d.verdict is Verdict.ASK_USER and "payment" in d.reasons[0]


def test_sensitive_action_in_task_allowed():
    assert gate(Action("tap", "pay"), "send money to Ali", SCREEN, TASK_PKGS).verdict is Verdict.ALLOW


def test_missing_target_blocked():
    assert gate(Action("tap", "nope"), "x", SCREEN, TASK_PKGS).verdict is Verdict.BLOCK


def test_non_ui_actions_pass():
    assert gate(Action("back"), "x", SCREEN, TASK_PKGS).verdict is Verdict.ALLOW


def test_categories():
    assert "permission" in sensitive_categories("Allow access")
    assert sensitive_categories("Gallery") == set()
