"""Model names, versions and rule-file fingerprints recorded with every benchmark run."""

import hashlib
import platform
from importlib import metadata
from pathlib import Path
from typing import Any, Final

from app.core.settings import Settings

_PACKAGES: Final = (
    "transformers",
    "torch",
    "sentence-transformers",
    "spacy",
    "openai",
    "langchain-text-splitters",
    "PyMuPDF",
    "python-docx",
)


class RunMetadata:
    """Describes exactly what a benchmark run measured, so a result can be traced and repeated.

    Records the configured model names, the downloaded revision of each
    Hugging Face model in the model cache, the installed spaCy pipeline version,
    package versions and a SHA-256 of every rule file in backend/config.
    Supports QUA-1-QUA-3 reporting.
    """

    def __init__(self, settings: Settings) -> None:
        """Keep the settings that name the models and the model cache."""
        self._settings = settings

    def describe(self) -> dict[str, Any]:
        """A JSON-ready description of models, packages and rule files."""
        settings = self._settings
        return {
            "models": {
                "section_classifier": self._hugging_face(settings.classifier_model),
                "reranker": self._hugging_face(settings.reranker_model),
                "spacy_pipeline": {"name": settings.spacy_model, "version": self._version(settings.spacy_model)},
                "llm": {"name": settings.llm_model, "provider": settings.llm_base_url},
                "embedding": {
                    "name": settings.local_embedding_model
                    if settings.embedding_provider == "local"
                    else settings.embedding_model,
                    "provider": settings.embedding_provider,
                },
            },
            "packages": {name: self._version(name) for name in _PACKAGES},
            "python": platform.python_version(),
            "rule_files": self._rule_files(),
            "settings": {
                "classifier_input_chars": settings.classifier_input_chars,
                "classifier_max_tokens": settings.classifier_max_tokens,
                "pc_tolerance": settings.pc_tolerance,
                "checklist_chunk_chars": settings.checklist_chunk_chars,
            },
        }

    def _hugging_face(self, name: str) -> dict[str, str | None]:
        # The cache stores the downloaded commit hash in refs/main (huggingface_hub layout).
        reference = self._settings.model_cache_dir / f"models--{name.replace('/', '--')}" / "refs" / "main"
        revision = reference.read_text(encoding="utf-8").strip() if reference.is_file() else None
        return {"name": name, "revision": revision}

    def _rule_files(self) -> dict[str, str]:
        files = sorted(Path(self._settings.config_dir).glob("*.json"))
        return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files}

    @staticmethod
    def _version(distribution: str) -> str | None:
        try:
            return metadata.version(distribution)
        except metadata.PackageNotFoundError:
            return None
