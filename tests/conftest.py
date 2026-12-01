import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_html():
    def read(name):
        return (FIXTURES / name).read_text(encoding="utf-8")
    return read


@pytest.fixture
def demo_archive():
    """The invented demo archive, as {facility_id: facility dict}."""
    files = sorted((FIXTURES / "demo_archive").glob("*.json"))
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in files}
