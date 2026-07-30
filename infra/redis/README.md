# Redis 本地服务

启动双实例：

```powershell
docker compose --env-file .env -f infra/redis/compose.yaml up -d
```

`redis-core` 同时提供 Celery Broker（DB 0）和协调状态（DB 1），采用 `noeviction` 与 AOF；`redis-cache` 只提供 API 缓存，采用 `allkeys-lru` 且不持久化。生产环境应使用不同凭据，并禁止把端口暴露到公网。
