import json

import pytest

from stash import store
from stash.config import Settings, StashError


class FakeClient:
    """Answers the two calls restore makes, from a dict of file name to content."""

    def __init__(self, files):
        self.files = files

    def get_object(self, Bucket, Key):
        return {"Body": type("Body", (), {"read": lambda _: json.dumps({"files": list(self.files)})})()}

    def download_file(self, bucket, key, target):
        with open(target, "w") as f:
            f.write(self.files[key.split("/files/")[1]])


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setattr(store, "_client", lambda _: FakeClient({"a.txt": "new", "sub/b.txt": "new"}))
    return Settings(bucket="test")


def test_restore_refuses_to_overwrite(settings, tmp_path):
    (tmp_path / "a.txt").write_text("old")
    with pytest.raises(StashError, match="already exist"):
        store.restore(settings, "20261105T020000Z", tmp_path, force=False, verbose=False)
    assert (tmp_path / "a.txt").read_text() == "old"
    assert not (tmp_path / "sub").exists()


def test_restore_overwrites_with_force(settings, tmp_path):
    (tmp_path / "a.txt").write_text("old")
    store.restore(settings, "20261105T020000Z", tmp_path, force=True, verbose=False)
    assert (tmp_path / "a.txt").read_text() == "new"
    assert (tmp_path / "sub" / "b.txt").read_text() == "new"
