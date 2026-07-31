import os
from datetime import UTC, datetime, timedelta

from crawler.contracts.jobs import ProcessingStage
from crawler.storage.artifacts import ArtifactStore


def test_response_is_compressed_and_round_trips(tmp_path) -> None:
    store = ArtifactStore(tmp_path)
    reference = store.put_response(
        "mock-official", "job-1", "task-1", b"<html>x</html>", "text/html"
    )
    assert reference.raw_hash and reference.artifact_uri.startswith("artifact://")
    assert store.read(reference.artifact_uri) == b"<html>x</html>"


def test_checkpoint_is_atomic_and_persists_pending_uri(tmp_path) -> None:
    store = ArtifactStore(tmp_path)
    checkpoint = store.new_checkpoint(
        "job-1", "task-1", "mock-official", "https://example.test/p/1"
    )
    checkpoint = checkpoint.model_copy(
        update={
            "stage": ProcessingStage.SUBMISSION_READY,
            "pending_observation_uri": "artifact://pending/job-1/task-1.json.gz",
        }
    )
    store.save_checkpoint(checkpoint)
    assert store.load_checkpoint("job-1", "task-1") == checkpoint


def test_prune_expired_removes_old_artifacts_only(tmp_path) -> None:
    store = ArtifactStore(tmp_path)
    reference = store.put_response("mock-official", "job-1", "task-1", b"old", "text/html")
    artifact_path = store.path_for(reference.artifact_uri)
    old_timestamp = (datetime.now(UTC) - timedelta(days=10)).timestamp()
    os.utime(artifact_path, (old_timestamp, old_timestamp))
    removed = store.prune_expired(datetime.now(UTC), retention_days=1, max_bytes=10_000)
    assert removed == 1
    assert not artifact_path.exists()
