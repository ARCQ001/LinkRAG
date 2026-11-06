"""Optional model assistance: explicit per-pack opt-in, never upgrades a decision, fails honestly."""
from fastapi.testclient import TestClient

from backend.api import create_app
from tests.helpers import DEMO_Q, ask, demo_paths, load_pack


class FakeProvider:
    def __init__(self, fail=False):
        self.calls = 0
        self.fail = fail

    def available(self):
        return True

    def propose_links(self, pack_id, question, passages):
        self.calls += 1
        if self.fail:
            raise TimeoutError("provider timeout")
        return [{"source_chunk_id": passages[0]["id"], "target_chunk_id": passages[-1]["id"], "relation": "amends",
                 "source_quote": "x", "target_quote": "y", "quotes_found": False,
                 "validation_state": "model_proposed"}]


def test_model_assist_requires_opt_in_and_never_upgrades_status(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fake = FakeProvider()
    with TestClient(create_app(tmp_path / "t.sqlite3", provider=fake)) as client:
        pack = load_pack(client, demo_paths())
        question = DEMO_Q.replace("Our registered micro-enterprise", "Our firm")
        off = ask(client, pack, question)
        assert off["status"] == "needs_input" and off["mode"] == "deterministic" and fake.calls == 0
        client.patch(f"/v1/packs/{pack}", json={"model_assist": True})
        on = ask(client, pack, question)
        assert fake.calls == 1 and on["mode"] == "model_assisted"
        assert on["status"] == "needs_input"  # decision status unchanged
        assert all(c["validation_state"] == "model_proposed" for c in on["model_candidates"])
        supported = ask(client, pack, DEMO_Q)
        assert supported["status"] == "supported" and fake.calls == 1  # not called when already supported


def test_model_assist_failure_returns_deterministic_result(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with TestClient(create_app(tmp_path / "t.sqlite3", provider=FakeProvider(fail=True))) as client:
        pack = load_pack(client, demo_paths())
        client.patch(f"/v1/packs/{pack}", json={"model_assist": True})
        answer = ask(client, pack, DEMO_Q.replace("Our registered micro-enterprise", "Our firm"))
        assert answer["status"] == "needs_input" and answer["mode"] == "deterministic"
        assert any("Model assistance failed" in w for w in answer["warnings"])
