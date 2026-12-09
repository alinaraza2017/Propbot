"""ModelDownloader fetches only the PyTorch weights (SI-5, OPS-4)."""

import sys
from pathlib import Path
from types import ModuleType

from app.ai.model_downloader import ModelDownloader


def test_download_skips_tensorflow_flax_and_onnx_weights_si_5(monkeypatch, tmp_path: Path):
    """SI-5: each model is downloaded into the cache with the unused weight formats ignored."""
    calls: list[dict] = []
    fake_hub = ModuleType("huggingface_hub")
    fake_hub.snapshot_download = lambda **arguments: calls.append(arguments)
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake_hub)
    ModelDownloader(["org/model-a", "org/model-b"], tmp_path).download()
    assert [call["repo_id"] for call in calls] == ["org/model-a", "org/model-b"]
    assert all(call["cache_dir"] == tmp_path / "hf" for call in calls)
    assert all({"*.h5", "*.msgpack", "*.onnx"} <= set(call["ignore_patterns"]) for call in calls)
