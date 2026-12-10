"""The runner unloads the model often enough to keep the server's size bounded."""

from skill_vs_harness import run


def test_the_model_is_unloaded_after_every_few_requests(monkeypatch):
    unloaded, sent = [], []
    monkeypatch.setattr(run, "unload", lambda base_url, model: unloaded.append((base_url, model)))
    complete = run.unloading(lambda body: sent.append(body) or {}, "http://x/v1", "m", every=4)
    for i in range(10):
        complete({"i": i})
    assert [b["i"] for b in sent] == list(range(10))
    assert unloaded == [("http://x/v1", "m")] * 2
