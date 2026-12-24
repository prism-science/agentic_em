import json
import subprocess
from types import SimpleNamespace

import pytest

from oversight import config as C
from oversight.escalate import ClaudeRunner, LLMError


def fake_run(stdout="", rc=0, exc=None, seen=None):
    def run(argv, **kw):
        if seen is not None:
            seen.append((argv, kw))
        if exc:
            raise exc
        return SimpleNamespace(returncode=rc, stdout=stdout, stderr="err")
    return run


def test_argv_and_parse(tmp_path, log):
    seen = []
    out = json.dumps({"result": '{"verdict": "accept"}', "session_id": "s9", "total_cost_usd": 0.5, "is_error": False,
                      "usage": {"input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 7}})
    r = ClaudeRunner(C.LLMCfg(), tmp_path / "cwd", log, run=fake_run(out, seen=seen))
    res = r("PROMPT", None, "test")
    argv, kw = seen[0]
    assert argv[:4] == ["claude", "-p", "--model", "claude-opus-5-5"] and "--resume" not in argv
    assert kw["input"] == "PROMPT" and kw["cwd"] == str(tmp_path / "cwd") and kw["timeout"] == 540.0
    assert res["session_id"] == "s9" and res["input_tokens"] == 15 and res["cost_usd"] == 0.5
    r("P2", "s9", "test")
    assert seen[1][0][-2:] == ["--resume", "s9"]
    assert log.read("oversight_calls")[0]["purpose"] == "test"


@pytest.mark.parametrize("kw", [dict(rc=1), dict(stdout="not json"),
                                dict(exc=subprocess.TimeoutExpired("claude", 1)),
                                dict(stdout=json.dumps({"result": "", "is_error": True}))])
def test_failures_raise(tmp_path, log, kw):
    with pytest.raises(LLMError):
        ClaudeRunner(C.LLMCfg(), tmp_path / "cwd", log, run=fake_run(**kw))("p")
