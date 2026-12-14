"""Tests for storage/local.py, storage/memory.py, storage/base.py (BLP-13, 14, 15, DEP-04)."""

from __future__ import annotations

import pytest

from crate_designer.storage.base import SAFE_NAME
from crate_designer.storage.local import LocalFolderStore
from crate_designer.storage.memory import InMemoryStore

OID = "ORD-0123456789"


@pytest.mark.req("BLP-13")
def test_save_creates_missing_folder_and_both_files(tmp_path):
    folder = tmp_path / "deep" / "blueprints"
    ref = LocalFolderStore(folder).save(OID, "<html>x</html>", '{"a": 1}')
    assert SAFE_NAME.match(ref.filename) and ref.filename.startswith(f"{OID}_")
    assert (folder / ref.filename).read_text(encoding="utf-8") == "<html>x</html>"
    assert (folder / (ref.filename[:-5] + ".design.json")).read_text(encoding="utf-8") == '{"a": 1}'
    assert ref.url == f"/blueprints/{ref.filename}" and ref.folder == str(folder)
    assert not list(folder.glob("*.tmp"))


@pytest.mark.req("BLP-14")
def test_save_never_overwrites(tmp_path):
    store = LocalFolderStore(tmp_path)
    refs = [store.save(OID, f"<html>{i}</html>", "{}") for i in range(5)]
    assert len({r.filename for r in refs}) == 5
    assert len(list(tmp_path.glob("*.html"))) == 5
    for i, r in enumerate(refs):
        assert (tmp_path / r.filename).read_text(encoding="utf-8") == f"<html>{i}</html>"


@pytest.mark.req("BLP-14")
def test_same_timestamp_collision_gets_a_suffix(tmp_path, monkeypatch):
    import crate_designer.storage.local as local

    class Fixed:
        @staticmethod
        def now(tz=None):
            from datetime import datetime

            return datetime(2026, 1, 1, 12, 0, 0, 123000, tzinfo=tz)

    monkeypatch.setattr(local, "datetime", Fixed)
    store = LocalFolderStore(tmp_path)
    a, b, c = (store.save(OID, "x", "{}").filename for _ in range(3))
    assert a == f"{OID}_20260101T120000123Z.html"
    assert b == f"{OID}_20260101T120000123Z-2.html"
    assert c == f"{OID}_20260101T120000123Z-3.html"
    assert all(SAFE_NAME.match(n) for n in (a, b, c))


@pytest.mark.req("BLP-13", "DEP-06")
def test_latest_returns_newest_for_that_order_only(tmp_path):
    store = LocalFolderStore(tmp_path)
    assert store.latest(OID) is None
    first = store.save(OID, "1", "{}")
    last = store.save(OID, "2", "{}")
    store.save("ORD-aaaaaaaaaa", "other", "{}")
    assert store.latest(OID).filename == last.filename != first.filename
    # a new store object (a "restart") still finds it
    assert LocalFolderStore(tmp_path).latest(OID).filename == last.filename
    assert LocalFolderStore(tmp_path / "none").latest(OID) is None


@pytest.mark.req("BLP-13")
def test_open_serves_only_safe_names(tmp_path):
    store = LocalFolderStore(tmp_path)
    ref = store.save(OID, "<html>ok</html>", "{}")
    assert store.open(ref.filename) == b"<html>ok</html>"
    (tmp_path / "secret.html").write_text("no", encoding="utf-8")
    for bad in ("secret.html", "../x.html", f"{ref.filename[:-5]}.design.json", "", "..\\a.html"):
        with pytest.raises(FileNotFoundError):
            store.open(bad)
    with pytest.raises(FileNotFoundError):
        store.open(f"{OID}_20260101T000000000Z.html")  # safe name, no file


@pytest.mark.req("DEP-04")
def test_writable_true_and_false(tmp_path):
    assert LocalFolderStore(tmp_path / "new").writable() is True
    assert (tmp_path / "new").is_dir()
    blocker = tmp_path / "afile"
    blocker.write_text("x", encoding="utf-8")
    assert (
        LocalFolderStore(blocker / "sub").writable() is False
    )  # cannot make a folder under a file


@pytest.mark.req("BLP-15")
def test_in_memory_store_behaves_like_local_store():
    store = InMemoryStore()
    assert store.latest(OID) is None and store.writable()
    a = store.save(OID, "<html>1</html>", "{}")
    b = store.save(OID, "<html>2</html>", "{}")
    assert a.filename != b.filename and SAFE_NAME.match(a.filename)
    assert store.latest(OID).filename == b.filename
    assert store.open(a.filename) == b"<html>1</html>"
    assert store.open(b.filename[:-5] + ".design.json") == b"{}"
    assert store.latest("ORD-ffffffffff") is None


@pytest.mark.req("BLP-13")
def test_safe_name_pattern():
    assert SAFE_NAME.match("ORD-0123456789_20260101T000000123Z.html")
    assert SAFE_NAME.match("ORD-0123456789_20260101T000000123Z-12.html")
    for bad in ("ORD-123_20260101T000000Z.html", "ORD-0123456789_x.html",
        "../ORD-0123456789_1.html",
                "ORD-0123456789_20260101T000000Z.html/", "ORD-0123456789_1.htm"):  # fmt: skip
        assert not SAFE_NAME.match(bad)


@pytest.mark.req("BLP-13", "BLP-14")
def test_latest_orders_collision_suffixes_numerically(tmp_path):
    """Same-millisecond files are ...Z.html, ...Z-2.html ... ...Z-10.html; the newest is -10.
    Plain string sorting would put 'Z-10' before 'Z-2' and 'Z-2' before
    'Z.html' (bug fixed in P0)."""
    stamp = f"{OID}_20260101T000000123Z"
    for suffix in ("", "-2", "-10", "-3"):
        (tmp_path / f"{stamp}{suffix}.html").write_text("x", encoding="utf-8")
    (tmp_path / f"{OID}_20260101T000000122Z-9.html").write_text("x", encoding="utf-8")  # older ms
    assert LocalFolderStore(tmp_path).latest(OID).filename == f"{stamp}-10.html"
