"""Copies the benchmark RFPs into the development and test folders under their RFP ids."""

import shutil
from pathlib import Path


class SplitFolderWriter:
    """Copies each RFP to `<target>/<set>/<rfp_id><extension>`; the original files are never changed."""

    def __init__(self, target_dir: Path) -> None:
        """Keep the folder that holds the `dev` and `test` sub-folders."""
        self._target_dir = target_dir

    def copy(self, source: Path, rfp_id: str, set_name: str) -> Path:
        """Copy `source` and return the path of the copy, with its original modification time."""
        folder = self._target_dir / set_name
        folder.mkdir(parents=True, exist_ok=True)
        copy = folder / f"{rfp_id}{source.suffix.lower()}"
        shutil.copy2(source, copy)
        return copy
