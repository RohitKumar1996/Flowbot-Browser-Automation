"""Mock-LLM tests — exercise the deterministic path so CI doesn't need an API key."""
from sbp_worker.llm import AccessibilityNode, _mock_pick, _mock_repair


def test_mock_pick_prefers_role_match():
    nodes = [
        AccessibilityNode(0, "link", "Sign in"),
        AccessibilityNode(1, "button", "Sign in"),
    ]
    choice = _mock_pick("sign in", "button", nodes)
    assert choice.index == 1
    assert choice.confidence > 0


def test_mock_pick_returns_no_match():
    nodes = [AccessibilityNode(0, "button", "Buy now")]
    choice = _mock_pick("logout", None, nodes)
    assert choice.index == -1


def test_mock_repair_broadens_intent():
    patched = _mock_repair({"kind": "click", "intent": "the submit button"}, "timeout", [])
    assert patched is not None
    assert patched["intent"] == "submit"


def test_mock_repair_returns_none_when_nothing_to_broaden():
    assert _mock_repair({"kind": "click", "intent": "foo"}, "x", []) is None
