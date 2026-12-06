from datetime import timedelta
from pathlib import Path

from tests.fakes import FakeClock
from tidalidarr.grabs import GrabJob, GrabStatus, GrabStore


def _job(clock: FakeClock, job_id: str = "1", **fields: object) -> GrabJob:
    stamps = {"created_at": clock.now(), "updated_at": clock.now()}
    return GrabJob(id=job_id, album_id=int(job_id), title="Album", artist="Artist", **(stamps | fields))  # type: ignore[arg-type]


def test_jobs_survive_a_reload(tmp_path: Path) -> None:
    path = tmp_path / "grabs.json"
    clock = FakeClock()
    store = GrabStore(path, clock)
    store.put(_job(clock, "1", tracks_total=10))
    clock.advance(5)
    store.update("1", status=GrabStatus.DOWNLOADING, tracks_done=4)

    reloaded = GrabStore(path, clock).get("1")

    assert reloaded is not None
    assert reloaded.status is GrabStatus.DOWNLOADING
    assert reloaded.tracks_done == 4
    assert reloaded.progress == 0.4
    assert reloaded.updated_at - reloaded.created_at == timedelta(seconds=5)
    assert [job.id for job in GrabStore(path, clock).pending()] == ["1"]


def test_finished_jobs_are_pruned_after_the_retention_but_active_ones_kept(tmp_path: Path) -> None:
    path = tmp_path / "grabs.json"
    clock = FakeClock()
    store = GrabStore(path, clock)
    store.put(_job(clock, "1", status=GrabStatus.COMPLETED))
    store.put(_job(clock, "2", status=GrabStatus.QUEUED))
    clock.advance(timedelta(days=29).total_seconds())
    store.put(_job(clock, "3", status=GrabStatus.FAILED))
    assert GrabStore(path, clock).get("1") is not None

    clock.advance(timedelta(days=2).total_seconds())
    reloaded = GrabStore(path, clock)

    assert reloaded.get("1") is None
    assert reloaded.get("2") is not None
    assert reloaded.get("3") is not None


def test_an_unreadable_store_starts_empty(tmp_path: Path) -> None:
    path = tmp_path / "grabs.json"
    path.write_text("{not json", encoding="utf-8")

    assert GrabStore(path, FakeClock()).pending() == []


def test_completed_progress_is_full_and_remove_forgets() -> None:
    clock = FakeClock()
    store = GrabStore(clock=clock)
    store.put(_job(clock, "1", status=GrabStatus.COMPLETED))

    job = store.get("1")
    assert job is not None
    assert job.progress == 1.0
    store.remove("1")
    assert store.get("1") is None
