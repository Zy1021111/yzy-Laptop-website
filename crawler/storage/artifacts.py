from __future__ import annotations

import gzip
import hashlib
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from crawler.contracts.jobs import ProcessingCheckpoint, ProcessingStage
from crawler.contracts.observations import ArtifactRef, ProductObservation


class ArtifactStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def put_response(
        self,
        source_id: str,
        job_id: str,
        task_id: str,
        content: bytes,
        media_type: str,
    ) -> ArtifactRef:
        del job_id, task_id
        safe_source = self._safe_component(source_id)
        raw_hash = hashlib.sha256(content).hexdigest()
        date_path = datetime.now(UTC).strftime("%Y/%m/%d")
        extension = "json" if "json" in media_type else "html"
        relative = (
            PurePosixPath("artifacts")
            / safe_source
            / date_path
            / f"{raw_hash}.{extension}.gz"
        )
        path = self.root / Path(*relative.parts)
        self._write_gzip(path, content)
        return ArtifactRef(
            artifact_uri=f"artifact://{relative.as_posix()}",
            raw_hash=raw_hash,
            media_type=media_type,
        )

    def read(self, artifact_uri: str) -> bytes:
        return gzip.decompress(self.path_for(artifact_uri).read_bytes())

    def path_for(self, artifact_uri: str) -> Path:
        parsed = urlparse(artifact_uri)
        if parsed.scheme != "artifact" or not parsed.netloc:
            raise ValueError("artifact URI must use artifact:// scheme")
        relative = PurePosixPath(parsed.netloc, parsed.path.lstrip("/"))
        if any(part in {"", ".", ".."} for part in relative.parts):
            raise ValueError("artifact URI contains an unsafe path")
        root = self.root.resolve()
        path = (root / Path(*relative.parts)).resolve()
        try:
            path.relative_to(root)
        except ValueError as exc:
            raise ValueError("artifact URI escapes storage root") from exc
        return path

    def new_checkpoint(
        self,
        job_id: str,
        task_id: str,
        source_id: str,
        canonical_url: str,
    ) -> ProcessingCheckpoint:
        return ProcessingCheckpoint(
            job_id=job_id,
            task_id=task_id,
            source_id=source_id,
            canonical_url=canonical_url,
            stage=ProcessingStage.QUEUED,
            updated_at=datetime.now(UTC),
        )

    def save_checkpoint(self, checkpoint: ProcessingCheckpoint) -> None:
        relative = PurePosixPath("checkpoints", checkpoint.job_id, f"{checkpoint.task_id}.json")
        self._write_text(self.root / Path(*relative.parts), checkpoint.model_dump_json())

    def load_checkpoint(self, job_id: str, task_id: str) -> ProcessingCheckpoint | None:
        path = self.root / "checkpoints" / job_id / f"{task_id}.json"
        if not path.exists():
            return None
        return ProcessingCheckpoint.model_validate_json(path.read_text(encoding="utf-8"))

    def save_pending_observation(
        self,
        job_id: str,
        task_id: str,
        observation: ProductObservation,
    ) -> str:
        relative = PurePosixPath("pending", job_id, f"{task_id}.json.gz")
        path = self.root / Path(*relative.parts)
        self._write_gzip(path, observation.model_dump_json().encode("utf-8"))
        return f"artifact://{relative.as_posix()}"

    def load_pending_observation(self, artifact_uri: str) -> ProductObservation:
        return ProductObservation.model_validate_json(self.read(artifact_uri))

    def clear_pending(self, job_id: str, task_id: str) -> None:
        path = self.root / "pending" / job_id / f"{task_id}.json.gz"
        if path.exists():
            path.unlink()

    def prune_expired(self, now: datetime, retention_days: int, max_bytes: int) -> int:
        cutoff = now - timedelta(days=retention_days)
        candidates = [
            path for path in (self.root / "artifacts").rglob("*")
            if path.is_file() and path.stat().st_mtime < cutoff.timestamp()
        ]
        total = sum(path.stat().st_size for path in candidates)
        removed = 0
        for path in sorted(candidates, key=lambda item: item.stat().st_mtime):
            if path.stat().st_mtime < cutoff.timestamp() or total > max_bytes:
                total -= path.stat().st_size
                path.unlink()
                removed += 1
        return removed

    @staticmethod
    def _safe_component(value: str) -> str:
        safe = re.sub(r"[^a-zA-Z0-9._-]", "_", value)
        if not safe or safe in {".", ".."}:
            raise ValueError("invalid storage path component")
        return safe

    @staticmethod
    def _write_text(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.tmp")
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(path)

    @staticmethod
    def _write_gzip(path: Path, content: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.tmp")
        temporary.write_bytes(gzip.compress(content, mtime=0))
        temporary.replace(path)
