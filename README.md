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

