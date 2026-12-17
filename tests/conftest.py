"""Live tests against a real board: HB_HOST=192.168.x.y HB_ID=80456b5857dc pytest tests
(the token comes from ~/.config/hummingbird/tokens.json, which firmware/tools/ota.py and setup.py fill in).
Pairing itself is mocked: it needs a finger on BOOT."""
import json, os, pathlib
import pytest

pytest_plugins = "pytest_homeassistant_custom_component"
HOST = os.environ.get("HB_HOST", "")
BOARD = os.environ.get("HB_ID", "")
_tokens = pathlib.Path.home() / ".config/hummingbird/tokens.json"
TOKEN = json.loads(_tokens.read_text()).get(BOARD, "") if _tokens.exists() else ""


def pytest_collection_modifyitems(config, items):
    if not (HOST and TOKEN):
        skip = pytest.mark.skip(reason="set HB_HOST and HB_ID (and pair once with tools/ota.py or setup.py)")
        for item in items:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def live_network():
    """These tests talk to the real board: undo the harness's socket block."""
    import pytest_socket
    pytest_socket.enable_socket()
    pytest_socket.socket_allow_hosts(["127.0.0.1", HOST, "192.0.2.1"], allow_unix_socket=True)
    yield
