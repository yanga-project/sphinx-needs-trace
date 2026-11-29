from pathlib import Path

import pytest
from sphinx.cmd.build import build_main

SAMPLE = Path(__file__).parent / "sample"
PACKAGE = Path(__file__).parent.parent / "src/sphinx_needs_trace"


@pytest.fixture(scope="session")
def sample_out(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The built sample project."""
    out = tmp_path_factory.mktemp("sample_out")
    assert build_main(["-q", "-b", "html", "-w", str(out / "warnings.txt"), str(SAMPLE), str(out)]) == 0
    return out
