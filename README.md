# Laptop Platform

Architecture-first workspace for a China mainland consumer laptop catalog.

## Redis / Celery 本地启动

```powershell
Copy-Item infra/redis/.env.example infra/redis/.env
docker compose --env-file infra/redis/.env -f infra/redis/compose.yaml up -d
.\.venv\Scripts\celery.exe -A crawler.workers.celery_app:celery_app worker -Q crawl-source-high,crawl-source-default,crawl-source-low -l INFO
.\.venv\Scripts\celery.exe -A crawler.workers.celery_app:celery_app beat -l INFO
```

Core Redis 的 Broker/协调状态使用 `noeviction`，Cache Redis 使用 `allkeys-lru`。Worker 任务处理器和 PostgreSQL 认领/对账适配器必须在服务进程启动时完成注入；未注入时任务会显式失败。

