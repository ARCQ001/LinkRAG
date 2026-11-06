"""Frozen code, labels and raw first-run outputs must never change (eval/real/PRESERVED.sha256)."""
import hashlib

from tests.helpers import ROOT


def test_preserved_artifacts_are_unchanged():
    manifest = ROOT / "eval" / "real" / "PRESERVED.sha256"
    entries = [line.split("  ", 1) for line in manifest.read_text(encoding="utf-8").splitlines()
               if line.strip() and not line.startswith("#")]
    assert len(entries) >= 100
    changed = [path for digest, path in entries
               if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest]
    assert changed == []
