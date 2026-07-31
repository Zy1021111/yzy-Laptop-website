# 笔记本电脑目录平台

这是一个可运行的笔记本电脑目录整合项目，包含 PostgreSQL、Redis、FastAPI、Crawler Worker 和 Next.js Web 应用。

## 一键启动

```powershell
Copy-Item .env.example .env
docker compose --env-file .env up -d --build
```

启动后可访问：

- Web：<http://localhost:3000>
- API：<http://localhost:8000>
- API 文档：<http://localhost:8000/docs>
- PostgreSQL：`localhost:15432`
- Redis Broker：`localhost:16379`
- Redis Cache：`localhost:16380`

默认端口使用 `15xxx` 和 `16xxx`，用于避免与本机已有的数据库和 Redis 冲突；可以在 `.env` 中覆盖这些配置。

模拟采集任务通过 `POST /api/v1/internal/crawler/products` 调用，并使用 `X-Crawler-Token` 进行认证。默认数据源为 `mock-lenovo-official`，不会访问外部品牌网站。

## 当前集成范围

- API 和 Web 已接入同一个 Docker Compose 环境。
- PostgreSQL 迁移文件位于 `infra/postgres/migrations`，API 启动时会自动执行迁移并使用真实的 PostgreSQL Repository。
- Crawler Worker 已连接 Redis 并能够消费 Celery 队列；首轮流程使用固定的 `mock-lenovo-official` 样本写入 API。
- 集成测试默认禁止访问真实品牌网站，使用固定样本完成端到端验证。

停止预览环境：

```powershell
docker compose --env-file .env down
```

## 验证命令

首次使用时准备 Python 3.14 环境：

```powershell
.\scripts\setup-python.ps1
```

运行全部验证：

```powershell
.\scripts\test-all.ps1
```

也可以分别运行：

```powershell
.\scripts\test-web.ps1
.\scripts\test-python.ps1
```

Python 验证使用 `.venv` 工作区，其中包含 Crawler 和 API 的开发依赖。单元测试和适配器契约测试不启动 Docker，也不访问外部网络。

## Redis / Celery 本地启动

```powershell
Copy-Item infra/redis/.env.example infra/redis/.env
docker compose --env-file infra/redis/.env -f infra/redis/compose.yaml up -d
.\.venv\Scripts\celery.exe -A crawler.workers.celery_app:celery_app worker -Q crawl-source-high,crawl-source-default,crawl-source-low -l INFO
.\.venv\Scripts\celery.exe -A crawler.workers.celery_app:celery_app beat -l INFO
```

Core Redis 的 Broker 和协调状态使用 `noeviction`，Cache Redis 使用 `allkeys-lru`。Worker 任务处理器以及 PostgreSQL 认证和对账适配器必须在服务进程启动时完成注册；未注册时任务会显式失败。

## 真实数据源边界探测

Crawler 提供了一个安全且有边界的探测命令，用于检查五个官方数据源和京东公开目录。命令会检查 `robots.txt`、执行数据源白名单限制，每个数据源最多发现 10 个商品并访问 3 个详情页，同时将观测结果写入 JSONL。无效观测会进入待审核队列，不会直接发布到网站。

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m crawler.cli probe --source all --max-products 10 --max-details 3 --output artifacts\probe.jsonl
```

不要绕过 robots.txt、登录、验证码、403 响应或反爬控制。如果数据源阻止探测，命令会将其标记为 `blocked` 并记录原因。
