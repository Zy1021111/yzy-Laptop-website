# Crawler Platform Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在不接入真实品牌网站、不实现 Playwright 的前提下，交付可测试、可恢复、可通过 API 幂等提交的 Crawler 平台基础。

**Architecture:** 使用 Celery + Redis 传递轻量任务消息；每个产品任务通过 HTTP Fetcher、ArtifactStore、Parser/Normalizer、QualityEvaluator 和 ApiClient 完成处理。原始页面和任务检查点落在 Docker 共享卷，业务状态只通过 FastAPI 契约读写。

**Tech Stack:** Python 3.14, Pydantic v2, pydantic-settings, httpx, selectolax, Celery/Redis, structlog, prometheus-client, pytest, pytest-asyncio, respx, Ruff, mypy, Docker Compose。

## Global Constraints

- 运行时要求 `Python >=3.14,<3.15`；实现前必须验证依赖支持 Python 3.14。
- Redis 只作为 Broker 和分布式限速状态，不保存 HTML、Observation 或永久死信。
- Crawler 不直接连接 PostgreSQL；业务数据只能通过 FastAPI 客户端提交。
- 第一阶段不实现真实品牌 Adapter、不访问真实品牌网站、不实现 Playwright。
- 消息只传 `job_id`、`source_id`、URL/来源产品 ID、模式、尝试次数和版本，不传 HTML 或完整 Observation。
- 所有外部写入必须幂等；日志不得输出 Cookie、Token、Authorization 或完整响应正文。
- 所有测试默认离线；真实来源烟雾测试必须显式启用。
- 每个任务都遵循 TDD：先写失败测试，再实现最小代码，再运行针对性测试，最后提交独立 commit。

## File Map

| 文件 | 职责 |
| --- | --- |
| `pyproject.toml`, `uv.lock`, `.env.example` | 依赖、锁定和环境变量契约 |
| `crawler/settings.py` | 启动配置与安全校验 |
| `crawler/contracts/` | Jobs、Observation、Report 和公共枚举 |
| `crawler/adapters/` | Adapter Protocol、Registry、Manifest 和模拟来源 |
| `crawler/fetching/` | HTTP 抓取、robots、错误分类和域名限速 |
| `crawler/storage/artifacts.py` | 压缩原始响应、检查点和待提交载荷 |
| `crawler/processing/` | 标准化、语义哈希、质量判定和 Observation 构造 |
| `crawler/clients/api.py` | FastAPI 内部契约客户端 |
| `crawler/workers/` | Celery 配置、任务和每日错峰调度 |
| `crawler/observability/` | 结构化日志和指标 |
| `tests/` | 单元、Adapter 契约和集成测试 |
| `docker-compose.yml`, `Dockerfile` | 本地 Docker 运行基础 |
| `scripts/replay_artifact.py` | 离线 Artifact 重放入口 |

---

### Task 1: 建立可复现的 Python 包和启动配置

**Files:**
- Create: `pyproject.toml`
- Create: `crawler/__init__.py`
- Create: `crawler/settings.py`
- Create: `.env.example`
- Test: `tests/unit/test_settings.py`

**Interfaces:**
- Produces `Settings` and `get_settings() -> Settings`.
- `Settings` fields: `redis_url`, `api_base_url`, `api_token`, `artifact_root`, `user_agent`, `http_timeout_seconds`, `http_max_response_bytes`.

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path

import pytest
from pydantic import ValidationError

from crawler.settings import Settings


def test_settings_accepts_explicit_values(tmp_path: Path) -> None:
    settings = Settings(
        redis_url="redis://localhost:6379/0",
        api_base_url="https://api.example.test",
        api_token="token",
        artifact_root=tmp_path,
        user_agent="LaptopCatalogBot/1.0 (+mailto:ops@example.com)",
    )
    assert settings.http_timeout_seconds == 30
    assert settings.artifact_root == tmp_path


def test_settings_rejects_user_agent_without_contact(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        Settings(
            redis_url="redis://localhost:6379/0",
            api_base_url="https://api.example.test",
            api_token="token",
            artifact_root=tmp_path,
            user_agent="Mozilla/5.0",
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/unit/test_settings.py -q`  
Expected: FAIL with `ModuleNotFoundError: No module named 'crawler'`.

- [ ] **Step 3: Write minimal implementation**

```python
from functools import lru_cache
from pathlib import Path

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CRAWLER_", env_file=".env", extra="ignore")

    redis_url: str
    api_base_url: AnyHttpUrl
    api_token: SecretStr
    artifact_root: Path = Path("/data/artifacts")
    user_agent: str = Field(min_length=12)
    http_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    http_max_response_bytes: int = Field(default=10_000_000, gt=0, le=100_000_000)

    @field_validator("user_agent")
    @classmethod
    def require_contact(cls, value: str) -> str:
        if "mailto:" not in value:
            raise ValueError("user_agent must contain a mailto contact")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
```

`pyproject.toml` 必须声明 `requires-python = ">=3.14,<3.15"`、运行依赖和 `[project.optional-dependencies].dev` 中的测试工具；提交前运行 `uv lock` 生成 `uv.lock`。`.env.example` 提供 Redis、API、Artifact 路径、User-Agent 和超时的完整示例，不放真实凭据。

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_settings.py -q`  
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock .env.example crawler tests/unit/test_settings.py
git commit -m "feat: add crawler package settings"
```

### Task 2: 固化 Jobs、Observation 和 Report 契约

**Files:**
- Create: `crawler/contracts/base.py`
- Create: `crawler/contracts/jobs.py`
- Create: `crawler/contracts/observations.py`
- Create: `crawler/contracts/reports.py`
- Create: `tests/unit/test_contracts.py`
- Create: `tests/support/factories.py`

**Interfaces:**
- `SourceJob(job_id, source_id, mode, requested_at, schema_version)`.
- `ProductJob(job_id, task_id, source_id, canonical_url, source_product_id, fetch_mode, attempt, schema_version)`.
- `ProductObservation` with `source`, `product_identity`, `variants`, `artifact`, `field_provenance`, `quality`.
- `PageState(etag, last_modified, artifact_uri, raw_hash, semantic_hash, parser_version, normalizer_version, last_status)`.
- `CrawlReport(job_id, source_id, started_at, ended_at, discovered, succeeded, skipped, warnings, failed, failure_reasons)`.

- [ ] **Step 1: Write the failing tests**

```python
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from crawler.contracts.observations import Money, ProductObservation


def test_money_rejects_float() -> None:
    with pytest.raises(ValidationError):
        Money(amount=6999.0, currency="CNY")


def test_observation_round_trips_multiple_variants() -> None:
    value = ProductObservation.model_validate({
        "schema_version": 1,
        "parser_version": "mock-1",
        "normalizer_version": "1",
        "observed_at": datetime(2026, 7, 29, tzinfo=UTC),
        "source": {"source_id": "mock-official", "source_type": "official_website",
                   "canonical_url": "https://example.test/p/1", "source_product_id": "p-1"},
        "product_identity": {"brand_family": "Mock", "name": "Demo", "model_number": "M1"},
        "variants": [
            {"source_sku": "sku-16", "specifications": {"memory_gb": 16}, "offers": []},
            {"source_sku": "sku-32", "specifications": {"memory_gb": 32}, "offers": []},
        ],
        "artifact": {"artifact_uri": "artifact://mock/a.gz", "raw_hash": "a" * 64,
                      "semantic_hash": None, "media_type": "text/html"},
        "field_provenance": [],
        "quality": {"status": "warning", "completeness_score": Decimal("0.5"), "warnings": []},
    })
    assert [item.source_sku for item in value.variants] == ["sku-16", "sku-32"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_contracts.py -q`  
Expected: FAIL because contract modules do not exist.

- [ ] **Step 3: Write minimal implementation**

Create a frozen `ContractModel` with `extra="forbid"`; define `Money.amount: Decimal` with a `before` validator that raises on `float` and accepts `str`, `int` or `Decimal`; define all timestamps as `AwareDatetime`; constrain hashes to 64 lowercase hexadecimal characters. Use enums for `FetchMode`, `CrawlMode`, `QualityStatus` and `Availability`. Keep `specifications` typed as a dedicated `HardwareSpecifications` model, not an unbounded JSON field.

`tests/support/factories.py` must export `make_observation(observed_at: str | None = None) -> ProductObservation` so later unit tests use one valid fixture instead of duplicating contract payloads.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_contracts.py -q`  
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/contracts tests/unit/test_contracts.py
git commit -m "feat: define crawler data contracts"
```

### Task 3: 建立 Adapter Protocol、Registry 和模拟来源

**Files:**
- Create: `crawler/adapters/base.py`
- Create: `crawler/adapters/registry.py`
- Create: `crawler/adapters/mock.py`
- Create: `tests/adapter_contract/test_mock_adapter.py`
- Test: `tests/unit/test_registry.py`

**Interfaces:**
- `SourceManifest(source_id, source_type, allowed_domains, parser_version, normalizer_version, enabled)`.
- `DiscoveredProduct(canonical_url, source_product_id, fetch_mode)`.
- `FetchRequest(url, headers, wait_for_selector, max_bytes, robots_allowed)`.
- `SourceAdapter.discover()`, `.build_fetch_request()` and `.parse()`.
- `AdapterRegistry.register(adapter)`, `.get(source_id)` and `.enabled()`.

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from crawler.adapters.mock import MockAdapter
from crawler.adapters.registry import AdapterRegistry


def test_registry_rejects_duplicate_source_id() -> None:
    registry = AdapterRegistry()
    registry.register(MockAdapter())
    with pytest.raises(ValueError, match="duplicate source_id"):
        registry.register(MockAdapter())


@pytest.mark.asyncio
async def test_mock_adapter_discovers_and_parses_fixture() -> None:
    adapter = MockAdapter()
    products = [item async for item in adapter.discover()]
    assert products[0].source_product_id == "mock-001"
    request = adapter.build_fetch_request(products[0])
    parsed = adapter.parse(b"<html><title>Demo 16GB 1TB</title></html>")
    assert request.fetch_mode.value == "http"
    assert parsed.name == "Demo"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_registry.py tests/adapter_contract/test_mock_adapter.py -q`  
Expected: FAIL with missing Adapter modules.

- [ ] **Step 3: Write minimal implementation**

Use a runtime-checkable Protocol. `MockAdapter` must return one deterministic product and parse only the fixture text; it must not make a network request. `AdapterRegistry.register` indexes by `manifest.source_id` and raises before replacing an existing adapter. `SourceManifest` validates non-empty domains, unique source IDs and supported `source_type` values. Protocol methods must have explicit signatures and `raise NotImplementedError` bodies.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_registry.py tests/adapter_contract/test_mock_adapter.py -q`  
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/adapters tests/unit tests/adapter_contract
git commit -m "feat: add adapter registry and mock source"
```

### Task 4: 实现 ArtifactStore 和任务检查点

**Files:**
- Create: `crawler/storage/artifacts.py`
- Create: `tests/unit/test_artifacts.py`

**Interfaces:**
- `ArtifactStore.put_response(source_id, job_id, task_id, content, media_type) -> ArtifactRef`.
- `ArtifactStore.read(artifact_uri) -> bytes`.
- `ArtifactStore.save_checkpoint(checkpoint)`, `.load_checkpoint(job_id, task_id)`.
- `ArtifactStore.save_pending_observation(job_id, task_id, observation) -> str`.
- `ArtifactStore.clear_pending(job_id, task_id)`.
- `ArtifactStore.prune_expired(now, retention_days, max_bytes) -> int`.

- [ ] **Step 1: Write the failing tests**

```python
from crawler.storage.artifacts import ArtifactStore, ProcessingStage


def test_response_is_compressed_and_round_trips(tmp_path) -> None:
    store = ArtifactStore(tmp_path)
    reference = store.put_response("mock-official", "job-1", "task-1", b"<html>x</html>", "text/html")
    assert reference.raw_hash and reference.artifact_uri.startswith("artifact://")
    assert store.read(reference.artifact_uri) == b"<html>x</html>"


def test_checkpoint_is_atomic_and_persists_pending_uri(tmp_path) -> None:
    store = ArtifactStore(tmp_path)
    checkpoint = store.new_checkpoint("job-1", "task-1", "mock-official", "https://example.test/p/1")
    checkpoint = checkpoint.model_copy(update={"stage": ProcessingStage.SUBMISSION_READY,
                                                "pending_observation_uri": "artifact://pending/job-1/task-1.json.gz"})
    store.save_checkpoint(checkpoint)
    assert store.load_checkpoint("job-1", "task-1") == checkpoint
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_artifacts.py -q`  
Expected: FAIL because `ArtifactStore` is missing.

- [ ] **Step 3: Write minimal implementation**

Hash response bytes with SHA-256; gzip to a temporary sibling path and use `Path.replace` for atomic publication. Generate `artifact://` URIs from validated relative paths and reject `..`, absolute paths and unknown URI schemes on reads. Store checkpoints as JSON under `checkpoints/<job_id>/<task_id>.json`; store pending Observation as gzip JSON under `pending/<job_id>/<task_id>.json.gz`. A checkpoint must contain `stage`, `artifact_uri`, `pending_observation_uri`, `updated_at`, `source_id` and `canonical_url`. Implement `prune_expired` to delete only successful Artifact files older than the retention cutoff or beyond the byte quota; retain failure, drift and pending files, and return the deletion count.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_artifacts.py -q`  
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/storage tests/unit/test_artifacts.py
git commit -m "feat: add artifact store and checkpoints"
```

### Task 5: 实现 HTTP Fetcher、robots 检查和错误分类

**Files:**
- Create: `crawler/fetching/errors.py`
- Create: `crawler/fetching/policy.py`
- Create: `crawler/fetching/http.py`
- Create: `tests/unit/test_http_fetcher.py`

**Interfaces:**
- `FetchPolicy(timeout_seconds, max_response_bytes, user_agent, allowed_content_types)`.
- `HttpFetcher.fetch(request: FetchRequest, previous_state: PageState | None = None) -> FetchResult`.
- `FetchResult(status, content, headers, final_url, raw_hash, not_modified)`.
- Errors: `RetryableFetchError`, `BlockedFetchError`, `PermanentFetchError`, `ResponseTooLargeError`.

- [ ] **Step 1: Write the failing tests**

```python
import httpx
import pytest
import respx

from crawler.adapters.base import FetchRequest
from crawler.fetching.errors import BlockedFetchError, RetryableFetchError
from crawler.fetching.http import HttpFetcher
from crawler.fetching.policy import FetchPolicy
from crawler.contracts.jobs import PageState


@pytest.mark.asyncio
@respx.mock
async def test_304_is_returned_without_body() -> None:
    route = respx.get("https://example.test/p/1").mock(return_value=httpx.Response(304, headers={"ETag": '"v1"'}))
    result = await HttpFetcher(FetchPolicy(user_agent="Bot/1 (+mailto:ops@example.com)")).fetch(
        FetchRequest(url="https://example.test/p/1"), previous_state=PageState(etag='"v1"')
    )
    assert route.called and result.not_modified is True and result.content == b""


@pytest.mark.asyncio
@respx.mock
async def test_429_is_retryable_and_robots_is_blocking() -> None:
    respx.get("https://example.test/p/1").mock(return_value=httpx.Response(429))
    with pytest.raises(RetryableFetchError):
        await HttpFetcher(FetchPolicy(user_agent="Bot/1 (+mailto:ops@example.com)")).fetch(
            FetchRequest(url="https://example.test/p/1")
        )
    with pytest.raises(BlockedFetchError):
        await HttpFetcher(FetchPolicy(user_agent="Bot/1 (+mailto:ops@example.com)")).fetch(
            FetchRequest(url="https://example.test/p/1", robots_allowed=False)
        )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_http_fetcher.py -q`  
Expected: FAIL with missing fetching modules.

- [ ] **Step 3: Write minimal implementation**

Use one `httpx.AsyncClient` per Worker process, pass the explicit User-Agent on every request, send `If-None-Match`/`If-Modified-Since` when supplied, reject bodies above `max_response_bytes`, and map status codes exactly: 429/5xx/timeouts to retryable, 401/403/451 to permanent or blocked according to policy, 404/410 to permanent-unavailable, and 2xx to success. Do not retry inside the Fetcher. Fetch and cache `robots.txt` per domain with a bounded TTL using `urllib.robotparser`; `robots_allowed=False` must raise `BlockedFetchError` before the product request.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_http_fetcher.py -q`  
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/fetching tests/unit/test_http_fetcher.py
git commit -m "feat: add compliant http fetcher"
```

### Task 6: 加入 Redis 域名限速和并发信号量

**Files:**
- Modify: `crawler/fetching/limiter.py`
- Modify: `crawler/fetching/http.py`
- Create: `tests/integration/test_redis_limiter.py`
- Modify: `docker-compose.yml`

**Interfaces:**
- `DomainLimiter.acquire(domain, rate_per_second, max_concurrency) -> AsyncContextManager[None]`.
- `RedisDomainLimiter(redis_client)` implements a global per-domain limiter.

- [ ] **Step 1: Write the failing integration test**

```python
import os
import pytest
from redis.asyncio import Redis

from crawler.fetching.limiter import RedisDomainLimiter


@pytest.mark.asyncio
async def test_domain_limiter_never_exceeds_concurrency():
    url = os.getenv("CRAWLER_TEST_REDIS_URL")
    if not url:
        pytest.skip("set CRAWLER_TEST_REDIS_URL to run Redis integration tests")
    redis = Redis.from_url(url, decode_responses=True)
    await redis.flushdb()
    limiter = RedisDomainLimiter(redis)
    async with limiter.acquire("example.test", rate_per_second=100, max_concurrency=1):
        assert await limiter.current_concurrency("example.test") == 1
    assert await limiter.current_concurrency("example.test") == 0
    await redis.aclose()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `docker compose up -d redis; $env:CRAWLER_TEST_REDIS_URL='redis://localhost:6379/0'; uv run pytest tests/integration/test_redis_limiter.py -q`  
Expected: FAIL because the limiter implementation is missing.

- [ ] **Step 3: Write minimal implementation**

Use Redis Lua scripts for atomic token reservation and concurrency increment/decrement. Store keys under `crawler:limit:<domain>:next` and `crawler:limit:<domain>:concurrency` with TTLs. Release must never decrement below zero. The context manager must release in `finally`, including cancellation. `HttpFetcher` receives the limiter through dependency injection and wraps every product request with `async with limiter.acquire(domain, policy.rate_per_second, policy.max_concurrency)`.

- [ ] **Step 4: Run test to verify it passes**

Run the same Redis integration command.  
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/fetching docker-compose.yml tests/integration/test_redis_limiter.py
git commit -m "feat: add distributed domain limiter"
```

### Task 7: 实现标准化、语义哈希和质量判定

**Files:**
- Create: `crawler/processing/normalization.py`
- Create: `crawler/processing/identity.py`
- Create: `crawler/processing/quality.py`
- Create: `tests/unit/test_processing.py`

**Interfaces:**
- `normalize_memory_gb(text: str) -> int | None`.
- `normalize_storage_gb(text: str) -> int | None`.
- `normalize_weight_kg(text: str) -> Decimal | None`.
- `normalize_price(text: str) -> Decimal | None`.
- `build_semantic_hash(observation: ProductObservation) -> str`.
- `evaluate_quality(observation) -> QualityResult`.

- [ ] **Step 1: Write the failing tests**

```python
from decimal import Decimal

from crawler.processing.normalization import normalize_memory_gb, normalize_storage_gb, normalize_weight_kg


def test_normalizes_common_units_without_guessing():
    assert normalize_memory_gb("32 GB LPDDR5X") == 32
    assert normalize_storage_gb("1TB SSD") == 1024
    assert normalize_weight_kg("约 1.90 千克") == Decimal("1.90")
    assert normalize_memory_gb("高性能内存") is None


def test_semantic_hash_ignores_observation_time(observation_factory):
    first = observation_factory(observed_at="2026-07-29T00:00:00Z")
    second = observation_factory(observed_at="2026-07-30T00:00:00Z")
    from crawler.processing.identity import build_semantic_hash
    assert build_semantic_hash(first) == build_semantic_hash(second)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_processing.py -q`  
Expected: FAIL because processing functions are missing.

- [ ] **Step 3: Write minimal implementation**

Normalize Unicode spaces and full-width punctuation first. Accept only explicit numeric unit patterns: GB/G, TB/T, kg/千克, inch/英寸 and CNY/¥. Convert TB to GB with 1024 multiplier and reject non-positive or implausible values. Never infer a missing number. Build semantic hashes from sorted stable product, variant specification and offer value fields while excluding timestamps, warning order and raw HTML. `evaluate_quality` must return `invalid` for missing brand/name or impossible price/spec ranges, `warning` for missing optional fields, and `valid` when required fields pass.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_processing.py -q`  
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/processing tests/unit/test_processing.py
git commit -m "feat: add normalization and quality processing"
```

### Task 8: 实现 FastAPI 内部契约客户端

**Files:**
- Create: `crawler/clients/errors.py`
- Create: `crawler/clients/api.py`
- Create: `tests/unit/test_api_client.py`

**Interfaces:**
- `ApiClient.lookup_page_state(source_id, canonical_url) -> PageState | None`.
- `ApiClient.submit_observation(observation: ProductObservation, idempotency_key: str) -> SubmissionResult`.
- `ApiClient.post_job_event(job_id, event) -> None`.
- `ApiClient.post_crawl_report(report) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
import httpx
import pytest
import respx

from crawler.clients.api import ApiClient
from tests.support.factories import make_observation


@pytest.mark.asyncio
@respx.mock
async def test_submit_sends_idempotency_key_and_accepts_duplicate():
    route = respx.post("https://api.example.test/internal/crawler/v1/observations").mock(
        side_effect=[httpx.Response(503), httpx.Response(409, json={"observation_id": "obs-1", "duplicate": True})]
    )
    async with ApiClient("https://api.example.test", "token") as client:
        result = await client.submit_observation(make_observation(), "idem-1")
    assert route.call_count == 2
    assert route.calls.last.request.headers["Idempotency-Key"] == "idem-1"
    assert result.observation_id == "obs-1"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_api_client.py -q`  
Expected: FAIL because ApiClient is missing.

- [ ] **Step 3: Write minimal implementation**

Use an injected `httpx.AsyncClient`, service-token Bearer authentication, JSON request bodies, and a single explicit retry loop for 502/503/504, connection errors and timeouts. Honor `Retry-After`, cap attempts at three, and raise typed `ApiTemporaryError` after exhaustion. Treat 409 as a successful idempotent response; raise `ApiPermanentError` for other 4xx responses. Keep endpoint paths exactly as defined in the design document.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_api_client.py -q`  
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/clients tests/unit/test_api_client.py
git commit -m "feat: add fastapi contract client"
```

### Task 9: 组装可恢复的产品处理流水线

**Files:**
- Create: `crawler/processing/pipeline.py`
- Create: `tests/unit/test_pipeline.py`
- Create: `scripts/replay_artifact.py`

**Interfaces:**
- `CrawlerPipeline.process_product(job: ProductJob) -> ProductTaskResult`.
- Constructor dependencies: `AdapterRegistry`, `HttpFetcher`, `ArtifactStore`, `ApiClient`, `build_observation`, `evaluate_quality`.
- `replay_artifact(uri, source_id, parser_version, normalizer_version) -> ProductObservation`.

- [ ] **Step 1: Write the failing tests**

```python
import pytest


@pytest.mark.asyncio
async def test_api_failure_retries_from_checkpoint_without_refetching(pipeline, job, artifact_store, fake_fetcher):
    await pipeline.process_product(job)
    fake_fetcher.fetch_count = 0
    pipeline.api.submit_observation.side_effect = None
    await pipeline.process_product(job)
    assert fake_fetcher.fetch_count == 0


@pytest.mark.asyncio
async def test_304_with_same_parser_version_is_skipped(pipeline, job, fake_api):
    fake_api.page_state.not_modified = True
    result = await pipeline.process_product(job)
    assert result.status == "unchanged"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_pipeline.py -q`  
Expected: FAIL because the pipeline and fixtures are missing.

- [ ] **Step 3: Write minimal implementation**

Implement the exact order: load checkpoint; if a pending Observation exists, submit it first; query page state; choose conditional fetch, existing Artifact replay, or unconditional fetch; persist response before parsing; parse through the registered Adapter; build normalized Observation; persist pending Observation and a `SUBMISSION_READY` checkpoint; submit with deterministic idempotency key; mark checkpoint complete. Map `BlockedFetchError` to blocked result, `RetryableFetchError` to a typed task failure, and parser/quality errors to an Artifact-backed warning or invalid result. Never call `fetch` when a pending checkpoint can be resumed.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_pipeline.py -q`  
Expected: 5 passed.

- [ ] **Step 5: Implement offline replay CLI and test it**

`replay_artifact.py` accepts exactly one Artifact URI, source ID and optional parser/normalizer versions, loads settings, resolves the URI locally and prints the validated Observation JSON. It must not construct an HTTP client. Test with the MockAdapter fixture and assert no network mock was called.

- [ ] **Step 6: Commit**

```bash
git add crawler/processing/pipeline.py scripts/replay_artifact.py tests/unit/test_pipeline.py
git commit -m "feat: add recoverable crawler pipeline"
```

### Task 10: 加入日志、指标和 Celery Worker

**Files:**
- Create: `crawler/observability/logging.py`
- Create: `crawler/observability/metrics.py`
- Create: `crawler/workers/celery_app.py`
- Create: `crawler/workers/tasks.py`
- Create: `crawler/workers/schedules.py`
- Test: `tests/unit/test_workers.py`

**Interfaces:**
- `configure_logging()` configures JSON logs.
- `get_metrics()` returns counters/histograms keyed by source and stage.
- Celery tasks: `crawl_source(source_job_dict)`, `crawl_product(product_job_dict)`, `schedule_sources()`.

- [ ] **Step 1: Write the failing tests**

```python
from crawler.workers.schedules import stagger_seconds


def test_stagger_is_deterministic_and_within_window():
    first = stagger_seconds("lenovo-cn-official", 6 * 60 * 60)
    assert first == stagger_seconds("lenovo-cn-official", 6 * 60 * 60)
    assert 0 <= first < 6 * 60 * 60
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/unit/test_workers.py -q`  
Expected: FAIL because worker modules are missing.

- [ ] **Step 3: Write minimal implementation**

Configure Celery with Redis broker, `task_acks_late=True`, `task_reject_on_worker_lost=True`, explicit soft/hard time limits, and broker visibility timeout greater than the hard limit. Disable the Celery result backend. `crawl_source` discovers products and enqueues only small `ProductJob` dictionaries to the HTTP or Browser queue; `crawl_product` calls `CrawlerPipeline` through `asyncio.run`; `schedule_sources` computes `sha256(source_id) % window_seconds` and uses `apply_async(countdown=delay)`. Bind `job_id` and `source_id` into every structlog event. Metrics must include `crawl_tasks_total`, `crawl_failures_total`, `crawl_duration_seconds`, `parse_failures_total`, `api_submissions_total`, `queue_wait_seconds` and `page_unchanged_total`.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/unit/test_workers.py -q`  
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add crawler/workers crawler/observability tests/unit/test_workers.py
git commit -m "feat: add celery workers and observability"
```

### Task 11: 完成 Docker Compose、集成测试和开发文档

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `tests/integration/test_pipeline_with_redis.py`
- Create: `tests/support/mock_api.py`
- Create: `README.md` section “Crawler Foundation”
- Modify: `.gitignore` to ignore `.superpowers/` and local Artifact data

**Interfaces:**
- Compose services: `redis`, `crawler-beat` and `crawler-worker-http`; the Browser Worker service is intentionally omitted until the separate Browser plan.
- Test fixture `CRAWLER_TEST_REDIS_URL` starts against the Compose Redis service.

- [ ] **Step 1: Write the failing integration test**

```python
import os
import pytest


@pytest.mark.integration
def test_mock_source_job_can_be_enqueued_and_consumed():
    if not os.getenv("CRAWLER_TEST_REDIS_URL"):
        pytest.skip("set CRAWLER_TEST_REDIS_URL for Docker integration")
    from crawler.workers.tasks import crawl_source
    result = crawl_source.apply(args=[{"job_id": "job-1", "source_id": "mock-official", "mode": "incremental"}])
    assert result.successful()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `docker compose up -d redis; $env:CRAWLER_TEST_REDIS_URL='redis://localhost:6379/0'; uv run pytest -m integration tests/integration/test_pipeline_with_redis.py -q`  
Expected: FAIL until Compose, task wiring and mock API fixture exist.

- [ ] **Step 3: Write minimal implementation**

Build one locked Python image, mount `./data/artifacts:/data/artifacts`, load `.env`, expose Redis only on localhost, and run separate commands for Beat and HTTP Worker. Do not start a Browser Worker in this phase; document its omission and the later Browser plan in README. The mock API fixture must implement the four internal endpoints in memory and assert idempotency keys. Add `.superpowers/`, `data/artifacts/` and `.env` to `.gitignore` without changing unrelated existing entries.

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
docker compose config
docker compose up -d redis
$env:CRAWLER_TEST_REDIS_URL = "redis://localhost:6379/0"
uv run pytest -m integration -q
uv run ruff check crawler tests
uv run mypy crawler
```

Expected: Compose validation succeeds; integration tests pass; Ruff and mypy report no errors.

- [ ] **Step 5: Run full offline verification**

Run: `uv run pytest -q`  
Expected: all unit, Adapter contract and integration tests pass; no test makes a real external HTTP request.

- [ ] **Step 6: Commit**

```bash
git add Dockerfile docker-compose.yml tests README.md .gitignore
git commit -m "feat: package crawler foundation for docker"
```

## Verification Checklist Before Moving to Real Sources

- [ ] `uv.lock` is committed and resolves on Python 3.14.
- [ ] `pytest`, Ruff and mypy pass in the Docker image.
- [ ] Mock source can discover, fetch, normalize, quality-check, checkpoint and submit.
- [ ] Re-running the same ProductJob does not refetch when a pending checkpoint exists.
- [ ] API 409 is treated as idempotent success.
- [ ] 304 with unchanged parser/normalizer skips processing.
- [ ] 304 with missing/expired Artifact forces an unconditional fetch.
- [ ] Retryable, content, compliance and unavailable errors have distinct terminal states.
- [ ] Redis limiter is global across two Worker instances in the integration test.
- [ ] No real brand source is enabled until a separate source-batch plan is approved.
