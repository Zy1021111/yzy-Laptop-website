# Laptop Platform

可运行的笔记本目录整合预览：PostgreSQL、Redis、FastAPI、Crawler Worker 和 Next.js Web。

## 一键启动整合预览

```powershell
Copy-Item .env.example .env
docker compose --env-file .env up -d --build
```

访问：

- Web：http://localhost:3000
- API：http://localhost:8000
- API 文档：http://localhost:8000/docs
- PostgreSQL：localhost:15432
- Redis Broker：localhost:16379
- Redis Cache：localhost:16380

默认端口使用 15xxx/16xxx，避免与本机已有数据库和 Redis 冲突；可在 `.env` 中覆盖。

模拟采集任务会调用 `POST /api/v1/internal/crawler/products`，使用 `X-Crawler-Token` 鉴权；固定来源为 `mock-lenovo-official`，不会访问外部品牌网站。

## 当前整合边界

- API 和 Web 已接入统一 Compose，配置数据库后 API 使用 PostgreSQL Repository。
- PostgreSQL 迁移位于 `infra/postgres/migrations`，API 启动时会自动执行迁移并使用真实 Repository。
- Crawler Worker 已连接 Redis 并能消费 Celery 队列；首轮使用 `mock-lenovo-official` 固定样本写入 API。
- 首次整合禁止访问真实品牌网站，使用固定样本完成端到端测试。

停止预览：

```powershell
docker compose --env-file .env down
```

## 验证命令

首次准备 Python 3.14 环境：

```powershell
.\scripts\setup-python.ps1
```

运行本阶段全部无需服务的验证：

```powershell
.\scripts\test-all.ps1
```

也可以分开运行：

```powershell
.\scripts\test-web.ps1
.\scripts\test-python.ps1
```

Python 验证使用工作区 `.venv`，包含 Crawler 和 API 的开发依赖；单元/适配器契约测试不启动 Docker，也不访问外部网络。

## Redis / Celery 本地启动

```powershell
Copy-Item infra/redis/.env.example infra/redis/.env
docker compose --env-file infra/redis/.env -f infra/redis/compose.yaml up -d
.\.venv\Scripts\celery.exe -A crawler.workers.celery_app:celery_app worker -Q crawl-source-high,crawl-source-default,crawl-source-low -l INFO
.\.venv\Scripts\celery.exe -A crawler.workers.celery_app:celery_app beat -l INFO
```

Core Redis 的 Broker/协调状态使用 `noeviction`，Cache Redis 使用 `allkeys-lru`。Worker 任务处理器和 PostgreSQL 认领/对账适配器必须在服务进程启动时完成注入；未注入时任务会显式失败。

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
