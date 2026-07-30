# PostgreSQL 数据库

本目录提供 PostgreSQL 16、本地 Docker 配置和 Alembic 初始迁移。

## 使用

1. 复制 `.env.example` 为 `.env` 并设置强密码。
2. `docker compose --env-file .env -f docker-compose.db.yml up -d`
3. 配置迁移连接串后执行 `alembic upgrade head`。

迁移是唯一结构变更入口；`schema/` 仅用于生成快照。生产环境应使用独立的 owner、API、只读和备份角色，并通过整库备份验证恢复。
