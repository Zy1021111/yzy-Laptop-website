# Real Crawler Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复 crawler 双重契约并实现官网与京东的限速、可验证、可重复真实采集入口。

**Architecture:** 统一 `SourceManifest` 和 `ProductObservation` 契约，保留品牌适配器负责解析，新增 `CrawlerRunner` 负责网络策略与流水线，新增 `ObservationPublisher` 负责 JSONL/API 发布。来源入口集中配置，首轮以小批量增量探测验证真实站点，再允许扩大批次。

**Tech Stack:** Python 3.14、httpx、selectolax、pydantic、现有 crawler adapters、pytest、JSONL、FastAPI internal crawler endpoint。

## Global Constraints

- 所有请求必须经过 robots 检查和 manifest 域名白名单。
- 首轮每个来源最多发现 10 个产品、抓取 3 个详情页，单来源并发为 1。
- 官网请求间隔 3–5 秒，京东请求间隔至少 5 秒。
- 不绕过登录、验证码、403、反爬或 robots 禁止规则。
- 低质量观察只写待审核结果，不自动发布到网站。

---

### Task 1: 统一共享契约并复现当前导入错误

**Files:**
- Modify: `crawler/adapters/base.py`
- Modify: `crawler/contracts/jobs.py`
- Create: `crawler/contracts/observations.py`
- Modify: `crawler/quality/normalizer.py`
- Test: `tests/test_framework.py`

**Interfaces:**
- Produces `SourceManifest`, `ProductObservation`, `ParsedObservation` compatible with every existing official and JD adapter.

- [ ] **Step 1: Add failing contract tests**

```python
def test_official_manifest_contains_brand_and_normalizer_defaults():
    from crawler.adapters.lenovo_cn.manifest import MANIFEST
    assert MANIFEST.brand == "Lenovo"
    assert MANIFEST.normalizer_version

def test_product_observation_can_be_normalized():
    from crawler.quality.normalizer import normalize_observation
    from crawler.adapters.lenovo_cn.manifest import MANIFEST
    result = normalize_observation({"name": "Test", "brand": "Lenovo"}, MANIFEST)
    assert result.name == "Test"
    assert result.source_id == MANIFEST.source_id
```

- [ ] **Step 2: Run the focused tests and observe the current failure**

Run: `pytest tests/test_framework.py tests/test_price_history.py -q -p no:cacheprovider`

Expected: collection/import failure showing missing `ProductObservation` or `SourceManifest` keyword incompatibility.

- [ ] **Step 3: Implement the shared fields and model**

Add `brand` to `SourceManifest`, make `normalizer_version` default to `"1"` while preserving explicit values, and move the existing observation shape into `crawler/contracts/observations.py`; re-export it from `crawler.adapters.base` for compatibility.

- [ ] **Step 4: Re-run focused tests**

Run: `pytest tests/test_framework.py tests/test_price_history.py -q -p no:cacheprovider`

Expected: PASS.

### Task 2: Unify adapter protocol and source registry

**Files:**
- Modify: `crawler/adapters/base.py`
- Modify: `crawler/adapters/common.py`
- Modify: `crawler/scheduling/source_policy.py`
- Create: `crawler/scheduling/source_catalog.py`
- Modify: `crawler/adapters/*/manifest.py`
- Test: `tests/test_registry.py`

**Interfaces:**
- Produces `SourceCatalogEntry(source_id, brand, landing_url, allowed_domains, fetch_mode)` and a registry containing five official sources plus `jd-public-catalog`.

- [ ] **Step 1: Add failing registry test**

```python
def test_default_source_catalog_contains_official_sites_and_jd():
    from crawler.scheduling.source_catalog import default_source_catalog
    ids = {entry.source_id for entry in default_source_catalog()}
    assert {"lenovo-cn-official", "asus-cn-official", "hp-cn-official", "dell-cn-official", "acer-cn-official", "jd-public-catalog"} <= ids
```

- [ ] **Step 2: Run the test to verify the catalog is missing**

Run: `pytest tests/test_registry.py::test_default_source_catalog_contains_official_sites_and_jd -q -p no:cacheprovider`

Expected: FAIL with module or function missing.

- [ ] **Step 3: Implement the catalog and policies**

Create immutable entries for the six URLs from the design spec, add source-specific intervals and queue names, and make `SourceRegistry` load them with `PENDING_REVIEW` until the runner validates the entry.

- [ ] **Step 4: Verify registry and existing adapter contract tests**

Run: `pytest tests/test_registry.py tests/adapter_contract -q -p no:cacheprovider`

Expected: PASS.

### Task 3: Implement the unified runner and safe publisher

**Files:**
- Create: `crawler/runtime/runner.py`
- Create: `crawler/runtime/publisher.py`
- Create: `crawler/runtime/__init__.py`
- Modify: `crawler/fetching/http.py` only for explicit redirect/domain checks.
- Test: `tests/unit/test_crawler_runner.py`

**Interfaces:**
- `CrawlerRunner.run_source(entry, adapter, max_products=10, max_details=3) -> RunReport`.
- `ObservationPublisher.publish(observation) -> PublishResult`.

- [ ] **Step 1: Add failing offline runner tests**

Use an `httpx.MockTransport` with robots, listing, and detail responses. Assert the runner returns `discovered_count == 1`, `parsed_count == 1`, and writes one JSONL record without contacting an unapproved host.

- [ ] **Step 2: Run the test and observe missing runner behavior**

Run: `pytest tests/unit/test_crawler_runner.py -q -p no:cacheprovider`

Expected: FAIL because `crawler.runtime.runner` does not exist.

- [ ] **Step 3: Implement the runner**

Use `HttpFetcher`, an injectable async client, a monotonic per-source limiter, `urlparse` domain validation, adapter discovery, detail parsing, `normalize`, `publication_assessment`, and a `RunReport` containing skipped reasons. Stop at the configured caps.

- [ ] **Step 4: Implement JSONL/API publisher**

Write one JSON object per observation to an explicit output path; if API URL and token are configured, POST only observations whose assessment is publishable, otherwise return `queued_for_review`.

- [ ] **Step 5: Run focused runner tests**

Run: `pytest tests/unit/test_crawler_runner.py -q -p no:cacheprovider`

Expected: PASS.

### Task 4: Adapt official and JD sources to the runner

**Files:**
- Modify: `crawler/adapters/lenovo_cn/__init__.py`
- Modify: `crawler/adapters/asus_cn/__init__.py`
- Modify: `crawler/adapters/hp_cn/__init__.py`
- Modify: `crawler/adapters/dell_cn/__init__.py`
- Modify: `crawler/adapters/acer_cn/__init__.py`
- Modify: `crawler/adapters/jd/__init__.py`
- Create: `crawler/adapters/jd/runtime_adapter.py`
- Test: `crawler/adapters/*/tests/test_adapter.py`

**Interfaces:**
- Every official adapter exposes `discover(list_html, base_url)`, `parse(detail_html, source_url)`, and `normalize(raw)` through one runner-facing wrapper.

- [ ] **Step 1: Add one adapter contract test for official and JD wrappers**

Assert each wrapper has a manifest, accepts fixture HTML, and returns an observation with the manifest source ID.

- [ ] **Step 2: Run the adapter tests and record failures**

Run: `pytest crawler/adapters -q -p no:cacheprovider`

Expected: existing fixture failures identify signature and model mismatches.

- [ ] **Step 3: Implement thin wrappers only**

Keep selectors and brand rules in their existing modules; wrappers translate legacy dicts and `JdProductPage/JdOffer` into `ProductObservation` without network calls.

- [ ] **Step 4: Re-run all adapter tests**

Run: `pytest crawler/adapters tests/adapter_contract -q -p no:cacheprovider`

Expected: PASS.

### Task 5: Add the real-source probe command

**Files:**
- Create: `crawler/cli.py`
- Create: `scripts/probe-sources.ps1`
- Modify: `README.md`
- Test: `tests/unit/test_cli.py`

**Interfaces:**
- Command: `python -m crawler.cli probe --source all --max-products 10 --max-details 3 --output artifacts/probe.jsonl`.

- [ ] **Step 1: Add failing CLI test**

Assert `build_source_selection(["all"])` returns the six catalog IDs and `--max-products`/`--max-details` are passed to `CrawlerRunner`.

- [ ] **Step 2: Run the test and verify the command is absent**

Run: `pytest tests/unit/test_cli.py -q -p no:cacheprovider`

Expected: FAIL because `crawler.cli` is missing.

- [ ] **Step 3: Implement the probe command**

Use argparse, default output under `artifacts/`, print one line per source with status/counts/skipped reason, and return non-zero only for configuration or internal errors; blocked external sources remain reported as `skipped`.

- [ ] **Step 4: Add documented PowerShell entry point**

The script sets `PYTHONPATH` to the repository root and invokes the CLI with the six-source default probe caps.

- [ ] **Step 5: Verify CLI offline and help output**

Run: `python -m crawler.cli --help; pytest tests/unit/test_cli.py -q -p no:cacheprovider`

Expected: help text and tests pass.

### Task 6: Run source probes, optimize, and verify final integration

**Files:**
- Modify: `crawler/scheduling/source_catalog.py` if a verified URL redirects or is blocked.
- Modify: `README.md` with actual probe output semantics.
- Test: Full crawler and API suites.

- [ ] **Step 1: Run all offline tests**

Run: `pytest tests/unit tests/adapter_contract apps/api/tests -q --basetemp .pytest-tmp-crawler-final -p no:cacheprovider`

Expected: PASS.

- [ ] **Step 2: Run the six-source bounded real probe**

Run: `python -m crawler.cli probe --source all --max-products 10 --max-details 3 --output artifacts/probe.jsonl`

Expected: every source prints `validated`, `skipped`, or `blocked` with a reason; no source exceeds its cap.

- [ ] **Step 3: Optimize only evidence-backed issues**

If a source redirects to a canonical domain, update only its allowlist; if selectors yield zero products, record the HTML shape and update that adapter’s selectors plus a fixture test; if blocked, leave it skipped and do not bypass the block.

- [ ] **Step 4: Re-run final checks**

Run: `python -m pytest tests/unit tests/adapter_contract apps/api/tests -q --basetemp .pytest-tmp-crawler-final2 -p no:cacheprovider; npm run lint; npm run build; git diff --check`

Expected: all commands pass; real-source output remains bounded and auditable.

