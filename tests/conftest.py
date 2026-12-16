from pathlib import Path

import pytest

from cloud_inventory.loader import load_servers_from_json

EXAMPLE = Path(__file__).parent.parent / "examples" / "servers.json"


@pytest.fixture
def example_path():
    return str(EXAMPLE)


@pytest.fixture
def servers(example_path):
    return load_servers_from_json(example_path)
