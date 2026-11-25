import os, time
from pathlib import Path
from backend.app import config, housekeeping as hk


def _old(p: Path, days=100):
    t = time.time() - days * 86400
    os.utime(p, (t, t))


def test_clean_deletes_only_old_own_files_and_never_protected():
    old = config.RECORDINGS_DIR / "x_old.wav"; old.write_bytes(b"0" * 1000); _old(old)
    new = config.RECORDINGS_DIR / "x_new.wav"; new.write_bytes(b"1")
    snap = config.DATA_DIR / "office.db.antes_prueba"; snap.write_bytes(b"s")
    r = hk.clean(["recordings", "snapshots"], 30)
    assert not old.exists() and new.exists() and not snap.exists() and r["removed"] >= 2
    assert config.DB_PATH.exists()


def test_protected_and_outside_paths_not_safe():
    assert not hk._safe(config.DB_PATH) and not hk._safe(config.DATA_DIR / "owner.token")
    assert not hk._safe(Path("/etc/hosts")) and not hk._safe(Path.home() / "Documents" / "a.wav")


def test_unknown_category_rejected():
    import pytest
    with pytest.raises(ValueError):
        hk.clean(["../../etc"], 30)


def test_scan_shape_and_events_clean():
    s = hk.scan(30)
    assert {c["id"] for c in s["categories"]} == set(hk.CATS) and "volumes" in s and s["location"]["data_dir"]
    hk.clean(["events"], 30)


def test_migrate_rejects_unknown_volume():
    import pytest
    with pytest.raises(ValueError):
        hk.migrate("/Volumes/NoExiste")
