import json
import socket

import pytest
from conftest import FAKE_KEY, FakeJEV, make_jev

from oversight import config as C
from oversight.jev import JEVClient, JEVError, load_key


# ── config ──
def test_defaults_are_preregistered():
    c = C.default("arm2v")
    assert (c.validator.accept_p, c.validator.fail_p, c.validator.max_revisions) == (0.7, 0.3, 2)
    assert c.monitor.interval_min == 30 and not c.monitor.enabled
    assert C.default("arm2vm").monitor.enabled
    assert c.jev.model == "jev-1.14.0"


@pytest.mark.parametrize("mut,msg", [
    (lambda c: setattr(c.validator, "accept_p", 0.3), "fail_p < accept_p"),
    (lambda c: setattr(c.monitor, "interval_min", 29), "30-60"),
    (lambda c: setattr(c.monitor, "interval_min", 61), "30-60"),
    (lambda c: setattr(c.validator, "max_revisions", 9), "max_revisions"),
    (lambda c: setattr(c.validator, "escalate_to", "nobody"), "escalate_to"),
    (lambda c: setattr(c.monitor, "enabled", True), "arm2v has no monitor"),
    (lambda c: setattr(c, "arm", "arm2"), "arm must be"),
])
def test_validation_rejects(mut, msg):
    c = C.default("arm2v")
    mut(c)
    with pytest.raises(C.ConfigError, match=msg):
        c.validate()


def test_arm2vm_requires_monitor():
    c = C.Config(arm="arm2vm")
    with pytest.raises(C.ConfigError):
        c.validate()


def test_hash_ignores_run_identity_but_not_treatment():
    a, b = C.default("arm2v", run="a"), C.default("arm2v", run="b", log_dir="/elsewhere")
    assert a.hash() == b.hash()
    b.validator.accept_p = 0.75
    assert a.hash() != b.hash()


def test_validator_identical_across_arms():
    assert C.default("arm2v").validator_hash() == C.default("arm2vm").validator_hash()
    assert C.default("arm2v").hash() != C.default("arm2vm").hash()


def test_load_yaml_and_json(tmp_path):
    y = tmp_path / "c.yaml"
    y.write_text("arm: arm2vm\nmonitor:\n  enabled: true\n  interval_min: 45\nvalidator:\n  max_revisions: 1\n")
    c = C.load(y, run="r1")
    assert c.monitor.interval_min == 45 and c.validator.max_revisions == 1 and c.run == "r1"
    j = tmp_path / "c.json"
    j.write_text(json.dumps({"arm": "arm2v", "validator": {"criteria": [{"key": "x", "instructions": "X."}]}}))
    assert [k.key for k in C.load(j).validator.criteria] == ["x"]
    j.write_text(json.dumps({"arm": "arm2v", "nonsense": 1}))
    with pytest.raises(C.ConfigError, match="unknown keys"):
        C.load(j)


# ── JEV client ──
QS = {"a": {"type": "noul", "instructions": "A?"}}


def test_request_shape_and_cost(log):
    f = FakeJEV({"a": 0.8})
    c = make_jev(f, log)
    r = c.ask({"x": 1}, QS, "test")
    req = f.requests[0]
    assert req["url"] == "https://api.typesafe.ai/v1/systemone"
    assert req["headers"]["Authorization"] == "Bearer " + FAKE_KEY
    assert req["body"]["model"] == "jev-1.14.0" and req["body"]["state"] == {"x": 1}
    assert r.noul("a") == 0.8 and r.attempts == 1
    assert r.cost_usd == pytest.approx(r.input_tokens / 1e6 * 0.042)
    assert "TypeSafe-Danger-Zone-Long-Context" not in req["headers"]


def test_retry_then_success(log):
    f = FakeJEV({"a": 0.8}, fail=[429, socket.timeout("t"), 503])
    c = make_jev(f, log, max_retries=3, backoff_s=1)
    r = c.ask("s", QS, "test")
    assert r.attempts == 4 and c.sleeps == [1, 2, 4]
    assert [x["ok"] for x in log.read("oversight_calls")] == [False, False, False, True]


def test_retries_exhausted(log):
    c = make_jev(FakeJEV(fail=[500] * 5), log, max_retries=2)
    with pytest.raises(JEVError) as e:
        c.ask("s", QS, "test")
    assert e.value.status == 500 and len(c.sleeps) == 2


@pytest.mark.parametrize("status", [400, 401, 422])
def test_no_retry_on_client_errors(status, log):
    c = make_jev(FakeJEV(fail=[status]), log)
    with pytest.raises(JEVError) as e:
        c.ask("s", QS, "test")
    assert e.value.status == status and not e.value.retryable and c.sleeps == []


def test_malformed_and_missing_answers(log):
    c = make_jev(lambda *a: (200, b"not json"), log)
    with pytest.raises(JEVError, match="malformed"):
        c.ask("s", QS, "t")
    c = make_jev(lambda *a: (200, json.dumps({"model": "m", "answers": {}, "usage": {}}).encode()), log)
    with pytest.raises(JEVError, match="missing"):
        c.ask("s", QS, "t")
    r = make_jev(lambda *a: (200, json.dumps({"model": "m", "answers": {"a": {"type": "noul", "noul": 1.7}},
                                              "usage": {}}).encode())).ask("s", QS, "t")
    with pytest.raises(JEVError, match="range"):
        r.noul("a")


def test_key_never_leaks(tmp_path, log):
    c = make_jev(FakeJEV(fail=[401]), log)
    assert FAKE_KEY not in repr(c)
    with pytest.raises(JEVError) as e:
        c.ask("s", QS, "t")
    assert FAKE_KEY not in str(e.value)
    assert FAKE_KEY not in (tmp_path / "logs" / "oversight_calls.jsonl").read_text()


def test_key_sources(tmp_path, monkeypatch):
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    with pytest.raises(JEVError, match="no TypeSafe API key"):
        load_key(C.JEVCfg(key_file=str(tmp_path / "missing")))
    kf = tmp_path / "k"
    kf.write_text(FAKE_KEY + "\n")
    assert load_key(C.JEVCfg(key_file=str(kf))) == FAKE_KEY
    monkeypatch.setenv("TYPESAFE_API_KEY", "envkey")
    assert load_key(C.JEVCfg()) == "envkey"


def test_long_context_header_only_when_enabled_and_needed():
    f = FakeJEV({"a": 0.5})
    big = "x" * 300000
    make_jev(f, long_context=True).ask(big, QS, "t")
    make_jev(f, long_context=True).ask("small", QS, "t")
    make_jev(f, long_context=False).ask(big, QS, "t")
    hs = [r["headers"].get("TypeSafe-Danger-Zone-Long-Context") for r in f.requests]
    assert hs == ["true", None, None]


def test_budget_chars():
    assert make_jev(FakeJEV()).budget_chars() < 64000 * 3.5
    assert make_jev(FakeJEV(), long_context=True).budget_chars() > 64000 * 3.5
