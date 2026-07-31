# Laptop Web Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将现有 API、数据库、Crawler、Redis 与 Next.js 页面整合为可运行的笔记本目录网站，并完成关键交互验证。

**Architecture:** 以 `codex/compare-product-variants` 为代码基线，Next.js 服务端页面通过 `API_INTERNAL_BASE_URL` 调用 FastAPI；列表查询条件保存在 URL，加入对比通过 `/compare?variants=` 传递配置 ID。保留现有 PostgreSQL/Redis/Crawler 边界，仅补齐网站端真实数据链路和错误状态。

**Tech Stack:** Next.js 15、React 19、TypeScript、FastAPI、PostgreSQL、Redis/Celery、现有 npm/Python 测试工具链。

## Global Constraints

- 不新增登录、支付、推荐算法或真实外部品牌网站采集功能。
- 保持 API 字段和现有 Repository 契约兼容；参数差异不解释为综合推荐。
- 页面必须支持移动端；对比表使用横向滚动。
- API 不可用时显示明确空态或错误态。
- 代码变更保持最小范围，不做无关重构。

---

### Task 1: 将已完成整合基线并入当前 main

**Files:**
- Modify: Git branch state only; merge `codex/compare-product-variants` into `main`.

**Interfaces:**
- Produces: 当前工作区包含 Next.js、FastAPI、Crawler、数据库和 Redis 的整合代码。

- [ ] **Step 1: 检查工作区和未跟踪设计文档**

Run: `git status --short`

Expected: 只有本次新增的 `docs/superpowers/` 文档；不覆盖用户改动。

- [ ] **Step 2: 合并基线分支**

Run: `git merge --no-ff codex/compare-product-variants -m "merge: integrate laptop platform foundation"`

Expected: 合并完成；若发生冲突，只解决当前设计文档路径冲突，不删除已有源代码。

- [ ] **Step 3: 确认 Web/API 入口文件存在**

Run: `git ls-files app apps/api/app crawler | Select-Object -First 30`

Expected: 能看到 Next.js 页面、FastAPI 路由和 crawler 包。

### Task 2: 完善笔记本列表查询和 URL 状态

**Files:**
- Modify: `app/laptops/page.tsx`
- Modify: `apps/api/app/api/v1/laptops.py` only if existing API lacks supported filter parameters.
- Test: `apps/api/tests/contract/test_public_api.py` or the existing Web check scripts.

**Interfaces:**
- Consumes: `GET /api/v1/laptops` with `q`, `sort`, `page`, `page_size`.
- Produces: URL-driven list page accepting `q`, `sort`, `page`, `brand`, and `category` without dropping unrelated parameters.

- [ ] **Step 1: Add a failing contract check for query forwarding**

Verify a request to `/laptops?q=pro&sort=price_asc&page=2` calls the API with the same values, and that an empty API response renders the empty state.

- [ ] **Step 2: Run the focused check and confirm the current behavior is incomplete**

Run: `npm run lint`

Expected: The check either passes before the change or identifies the list-page implementation gap; no unrelated lint errors are introduced.

- [ ] **Step 3: Implement the smallest query-aware list page**

Parse `searchParams`, build a `URLSearchParams`, call the existing endpoint, render a search form, sort control, pagination links, and preserve current filters in every generated link.

- [ ] **Step 4: Verify the list page**

Run: `npm run lint`

Expected: PASS, with query parameter types valid under Next.js typed routes.

### Task 3: 统一页面壳层和加载/错误状态

**Files:**
- Modify: `app/layout.tsx`
- Modify: `app/error.tsx`
- Modify: `app/laptops/loading.tsx`
- Modify: `app/laptops/error.tsx`
- Modify: `app/compare/loading.tsx`
- Modify: `app/compare/error.tsx`
- Modify: `app/globals.css`

**Interfaces:**
- Consumes: Existing page content and CSS tokens.
- Produces: Shared brand/navigation shell and readable loading/error/empty states across the primary routes.

- [ ] **Step 1: Add the shared header/footer structure**

Use one semantic header with links to `/`, `/laptops`, `/brands`, `/compare`, and `/about`; keep page-specific content below it.

- [ ] **Step 2: Add accessible state styling**

Provide visible focus styles, `aria-live` messaging for errors, disabled-looking buttons, and responsive spacing without changing the existing visual direction.

- [ ] **Step 3: Run lint and inspect route imports**

Run: `npm run lint`

Expected: PASS; all primary pages use the shared shell without duplicate conflicting navigation.

### Task 4: 完成对比交互闭环

**Files:**
- Modify: `app/components/compare/add-to-compare-button.tsx`
- Modify: `app/components/compare/compare-table.tsx`
- Modify: `app/compare/page.tsx`
- Modify: `app/globals.css`

**Interfaces:**
- Consumes: `variant_id` values from product list/detail pages and `GET /api/v1/compare?variant_id=...` response.
- Produces: Add/remove behavior for up to four variants, stable URL state, and a responsive comparison table.

- [ ] **Step 1: Verify the failing interaction cases**

Check zero selected, one selected, two selected, five selected, and one invalid ID. Expected UI messages are respectively “去选择配置”, “至少选择 2 款配置”, valid table, “最多比较 4 款配置”, and an invalid-item warning.

- [ ] **Step 2: Implement URL-based add/remove behavior**

Read the current pathname/search string, de-duplicate IDs, cap additions at four, and navigate to `/compare?variants=` while preserving valid existing IDs.

- [ ] **Step 3: Render typed comparison values**

Render spec keys, price summaries, offers, stale flags, and difference highlighting from API data; do not fabricate missing values.

- [ ] **Step 4: Verify the comparison route**

Run: `npm run lint` and the existing API comparison contract tests.

Expected: PASS; invalid and boundary states remain explicit.

### Task 5: 端到端构建与回归验证

**Files:**
- Modify: `README.md` only if the final run instructions are inaccurate.
- Test: Existing Web and Python test suites.

**Interfaces:**
- Consumes: All implemented pages and existing service contracts.
- Produces: A verified buildable integration baseline.

- [ ] **Step 1: Run Web lint**

Run: `npm run lint`

Expected: PASS.

- [ ] **Step 2: Run Web production build**

Run: `npm run build`

Expected: PASS with all routes compiled.

- [ ] **Step 3: Run Python tests**

Run: `python -m pytest -q`

Expected: PASS for crawler, API, contract, and integration tests that do not require external services.

- [ ] **Step 4: Review final diff and status**

Run: `git diff --check; git status --short`

Expected: no whitespace errors; only intentional integration changes remain.

