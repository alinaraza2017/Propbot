"""Downloads the local Hugging Face models into the cached volume (SI-5)."""

import logging
from pathlib import Path
from typing import Final

_LOGGER = logging.getLogger(__name__)

# The models are loaded with PyTorch; the TensorFlow, Flax, Rust and ONNX copies of the same weights
# would add several GB to the first start (decision I75).
_UNUSED_WEIGHT_PATTERNS: Final = ["*.h5", "*.msgpack", "*.ot", "*.onnx", "*.tflite", "openvino/*"]


class ModelDownloader:
    """Fetches the zero-shot classifier and the cross-encoder once; later starts reuse the volume.

    The spaCy model is installed into the image at build time. Implements SI-5.
    """

    def __init__(self, model_names: list[str], cache_dir: Path) -> None:
        """Keep the Hugging Face model names and the cache directory."""
        self._model_names = model_names
        self._cache_dir = cache_dir

    def download(self) -> None:
        """Download every model that is not in the cache yet."""
        # Imported here because huggingface_hub is only installed in the container (requirements-ml.txt).
        from huggingface_hub import snapshot_download

        for name in self._model_names:
            _LOGGER.info("ensuring local model", extra={"event": name})
            snapshot_download(repo_id=name, cache_dir=self._cache_dir, ignore_patterns=_UNUSED_WEIGHT_PATTERNS)
