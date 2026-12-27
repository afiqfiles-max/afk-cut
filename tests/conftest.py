import json

import pytest


@pytest.fixture(autouse=True)
def afk_home(tmp_path_factory, monkeypatch):
    """Tests never touch the real ~/.afk-editor."""
    folder = tmp_path_factory.mktemp("rumah")
    monkeypatch.setenv("AFK_HOME", str(folder))
    (folder / "laptop.json").write_text(
        json.dumps({"model": "large-v3-turbo", "perangkat": "cpu", "presisi": "int8"}),
        encoding="utf-8",
    )
    return folder
