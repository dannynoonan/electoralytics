"""Check that the file-builder reproduces the generated CSVs committed in data/gen."""
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
SMALL_DIRS = {"0": "noSmall", "3": "small3", "4": "small4", "5": "small5"}
FILES = ["stateVoteWeightsPivot.csv", "groupAggWeightsPivot.csv"]


@pytest.mark.parametrize("small", list(SMALL_DIRS))
@pytest.mark.parametrize("groups", ["acw", "census"])
def test_rebuild_matches_committed_files(tmp_path, groups, small):
    # run on a copy, so a failing build can't overwrite the real data
    for name in ["multi_ring_filebuilder.py", "metadata.py"]:
        shutil.copy(str(ROOT / name), str(tmp_path / name))
    (tmp_path / "data").mkdir()
    for name in ["theOneRing.csv", "totalsByYear.csv"]:
        shutil.copy(str(ROOT / "data" / name), str(tmp_path / "data" / name))

    result = subprocess.run(
        [sys.executable, "multi_ring_filebuilder.py", "-g", groups, "-s", small, "-w", "True"],
        cwd=str(tmp_path), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    assert result.returncode == 0, result.stdout[-2000:]

    for name in FILES:
        relative = Path("data") / "gen" / groups / SMALL_DIRS[small] / name
        # compare values, not bytes: pandas versions may format numbers differently
        pd.testing.assert_frame_equal(
            pd.read_csv(str(tmp_path / relative)), pd.read_csv(str(ROOT / relative)), check_dtype=False)
