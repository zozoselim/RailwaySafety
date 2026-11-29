"""Regression: NovaVision copies src rather than the entire repository."""
import hashlib
import importlib.util
from pathlib import Path
import shutil


def test_src_only_deployment_contains_model(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    deployed = tmp_path / "components/RailwaySafety/src"
    shutil.copytree(root / "src", deployed, ignore=shutil.ignore_patterns("__pycache__"))
    spec = importlib.util.spec_from_file_location("deployed_inference", deployed / "utils/inference.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.delenv("RAILWAY_SAFETY_MODEL_PATH", raising=False)
    assert module.MODEL_PATH == deployed / "assets/best.pt"
    assert module.MODEL_PATH.is_file()
    expected = hashlib.sha256((root / "src/assets/best.pt").read_bytes()).digest()
    assert hashlib.sha256(module.MODEL_PATH.read_bytes()).digest() == expected
    assert not (deployed / "executors/__init__.py").exists()
