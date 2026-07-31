# Redis 任务队列优化设计

## 1. 文档状态

- 分支：`feature/queue-redis`
- 目标：为 Laptop Platform 定义可与 FastAPI、Crawler、PostgreSQL 直接集成的 Redis 任务队列、协调状态和缓存框架。
- 技术路线：Redis 7+、Celery 5.x、Celery Beat、redis-py。
- 当前阶段：仅确认架构和接口，不实现代码。

## 2. 优化结论

原始框架的方向正确：Redis 只保存短期、可重建的数据，PostgreSQL 保存业务事实。但需要修正以下问题：

1. 原方案使用 RQ，而现有 Crawler 已声明 `celery[redis]>=5.5,<6`，并采用 Celery 的 Worker、重试和调度语义。统一改为 Celery，禁止并存两套任务系统。
2. 队列、锁和缓存不能共同使用 `allkeys-lru`。内存压力可能淘汰未消费任务或有效锁。核心 Redis 使用 `noeviction`；缓存使用独立实例和 `allkeys-lru`。
3. 队列不能只按高、中、低优先级划分。HTTP 与 Browser 的资源模型不同，必须使用独立 Worker 和队列。
4. “先写 PostgreSQL，再写 Redis”存在双写失败窗口。以 PostgreSQL 任务记录为事实源，并使用执行租约、attempt 门禁、固定任务 ID 和定时对账恢复，保证至少一次投递下的幂等执行。
5. Redis `SET NX` 只能提供短期请求抑制，不能替代数据库唯一约束。请求级幂等必须由 PostgreSQL 约束兜底。
6. Redis 锁必须使用随机所有权令牌和原子续租、释放，不能直接执行无条件 `DEL`。
7. API readiness 不依赖 Worker 心跳。Worker 滚动发布时，API 仍可提供非采集接口；Worker 状态单独进入运行监控。

## 3. 目标与非目标

### 3.1 目标

- 为 FastAPI 提供稳定、可测试的采集任务入队边界。
- 为 Crawler 提供按工作负载隔离的 Celery 队列、重试和调度约定。
- 提供跨 Worker 的来源锁、域名限速、并发控制和短期幂等控制。
- 为 FastAPI 公共读接口提供 cache-aside 缓存能力。
- Redis 故障或数据丢失后，可依据 PostgreSQL 恢复未完成任务。
- 所有 Key、消息和指标都能定位环境、任务、来源和用途。

### 3.2 非目标

- Redis 不保存产品、报价、来源配置、原始页面、完整 Observation、永久日志或最终任务状态。
- Redis 不作为 Celery result backend；任务结果和状态以 PostgreSQL 为准。
- 不绕过 robots.txt、登录、验证码、访问条款或服务端限流。
- 本阶段不引入 Redis Cluster、Sentinel、跨地域复制或多租户体系。
- 不建立供 FastAPI 与 Crawler 共同导入的中央业务包；两个服务通过版本化消息契约和内部 API 解耦。

## 4. 组件职责

| 组件 | 负责 | 不负责 |
|---|---|---|
| FastAPI | 校验请求、生成幂等键、创建 `crawl_jobs`、发送 Celery 任务、提供原子任务认领和事件接口、读写公共 API 缓存 | 执行采集、保存 Redis 任务状态作为最终状态 |
| Core Redis | Celery Broker、锁、限速、信号量、短期幂等和健康标记 | 可淘汰缓存、业务事实、永久死信 |
| Cache Redis | 公共读接口缓存和防击穿短锁 | Celery Broker、长任务锁、权威状态 |
| Crawler Worker | 消费任务、原子认领数据库任务、合规抓取、上报事件、分类重试 | 创建权威任务记录、保存最终业务状态到 Redis |
| Celery Beat | 周期性采集触发、维护任务和队列对账 | 保存调度历史作为业务事实 |
| PostgreSQL | 任务、状态、日志、产品、报价、来源配置和请求幂等事实 | 临时队列、短期缓存、分布式租约 |

## 5. Redis 拓扑

### 5.1 本地和测试环境

使用两个 Redis 7+ 实例，避免实例级淘汰策略互相污染：

```text
redis-core:6379
  db 0  Celery Broker
  db 1  Lock / Rate Limit / Semaphore / Idempotency / Health
  maxmemory-policy noeviction
  appendonly yes
  appendfsync everysec

redis-cache:6379
  db 0  FastAPI Cache
  maxmemory-policy allkeys-lru
  appendonly no
```

即使 Redis 支持逻辑数据库，`maxmemory-policy` 仍是实例级配置，因此不能用一个实例同时安全实现 `noeviction` Broker 和 `allkeys-lru` Cache。

### 5.2 生产环境

- Core 与 Cache 必须使用独立实例或独立托管服务。
- Core 禁止公网访问，启用 ACL/密码；跨不可信网络时启用 TLS。
- Cache 允许在内存压力下淘汰，Core 内存不足时必须显式拒绝写入并告警。
- Core 的 AOF 用于降低短期队列丢失概率，但恢复依据仍是 PostgreSQL，不把 AOF 当作业务备份。
- 所有连接必须设置连接超时、命令超时、健康检查间隔和有界连接池。

## 6. 目标目录与所有权

Redis 分支合入集成分支后的目标布局如下；实际实现沿用各服务已有目录，不创建重复业务层：

```text
infra/redis/
├── compose.yaml
├── redis-core.conf
├── redis-cache.conf
├── .env.example
└── README.md

apps/api/app/infrastructure/redis/
├── clients.py              # Core / Cache 客户端生命周期
├── enqueue.py              # FastAPI 入队适配器
├── idempotency.py          # 请求抑制与数据库幂等协作
└── cache.py                # cache-aside 封装

crawler/workers/
├── celery_app.py           # Celery 配置与路由
├── source_tasks.py         # 来源发现任务
├── product_tasks.py        # HTTP / Browser 产品任务
├── maintenance_tasks.py    # 对账和维护任务
└── schedules.py            # Beat 调度定义

crawler/fetching/
└── limiter.py              # Redis Lua 限速与并发信号量

crawler/coordination/
└── locks.py                # 所有权令牌锁与续租

tests/integration/redis/
├── test_delivery.py
├── test_retry.py
├── test_locks.py
├── test_limiter.py
├── test_idempotency.py
├── test_cache.py
└── test_reconciliation.py
```

目录是集成后的职责目标，不要求 Redis 分支复制 FastAPI 或 Crawler 已有代码。实现前应先把对应已完成分支合入 `integration/preview`，再从该集成基线更新本分支。

## 7. 队列与 Worker

### 7.1 队列

| 队列 | 消费者 | 用途 |
|---|---|---|
| `crawl-source-high` | Source Worker | 管理员手动重试、指定来源紧急刷新 |
| `crawl-source-default` | Source Worker | 日常增量来源发现 |
| `crawl-source-low` | Source Worker | 全量来源发现和低优先级刷新 |
| `crawl-product-http` | HTTP Worker | 静态页面产品采集 |
| `crawl-product-browser` | Browser Worker | 明确需要 Playwright 的低并发任务 |
| `maintenance` | Maintenance Worker | 任务对账、缓存维护、过期协调 Key 清理和统计汇总 |

Source Worker 按 `high → default → low` 声明消费顺序，但不能把 Redis Transport 的优先级近似实现当作严格实时调度。HTTP 与 Browser 始终分离，避免浏览器崩溃或资源耗尽阻塞静态采集。

### 7.2 路由

- `SourceJob.mode=incremental` 默认进入 `crawl-source-default`。
- `SourceJob.mode=full` 默认进入 `crawl-source-low`。
- 管理员明确指定高优先级时进入 `crawl-source-high`。
- `ProductJob.fetch_mode=http` 进入 `crawl-product-http`。
- `ProductJob.fetch_mode=browser` 进入 `crawl-product-browser`。
- 对账、清理和统计任务进入 `maintenance`。

优先级只影响来源发现顺序。来源任务生成的产品任务仍按 FetchMode 路由，防止形成优先级与执行资源的队列组合爆炸。

### 7.3 Worker 基线

- Source Worker：低并发，消费三个来源队列。
- HTTP Worker：按来源限速后可适度并发。
- Browser Worker：独立进程、低并发、明确内存和 hard time limit。
- Maintenance Worker：单独消费，不能与高优先级来源任务争抢槽位。
- Beat：生产环境只能有一个有效调度者；调度任务自身仍需幂等。

## 8. 消息契约

消息复用 Crawler 已存在的 Pydantic 契约，不重新定义第二套 Job 模型。

### 8.1 SourceJob

```json
{
  "job_id": "uuid",
  "source_id": "uuid-or-stable-source-id",
  "mode": "incremental",
  "requested_at": "2026-07-30T10:00:00+08:00",
  "schema_version": 1
}
```

### 8.2 ProductJob

```json
{
  "job_id": "uuid",
  "task_id": "stable-product-task-id",
  "source_id": "uuid-or-stable-source-id",
  "canonical_url": "https://example.com/product/1",
  "source_product_id": "source-native-id",
  "fetch_mode": "http",
  "attempt": 0,
  "schema_version": 1
}
```

### 8.3 约束

- 消息只使用 JSON 可序列化的基本类型，禁止 pickle。
- 禁止传递 HTML、Cookie、Token、完整 Observation、数据库连接信息或用户隐私数据。
- `requested_by`、`retry_of`、详细错误和最终统计保存在 PostgreSQL，不放入必须长期追溯的消息字段。
- Celery task name 必须版本化，例如 `crawler.v1.run_source`、`crawler.v1.run_product`。
- SourceJob 的 Celery `task_id` 固定为 `job_id`；ProductJob 的 Celery `task_id` 固定为其业务 `task_id`。固定 ID 用于关联和诊断，不能被误认为 Broker 会自动去重。
- SourceJob 的当前 attempt 取 Celery `request.retries`；ProductJob 使用消息中的 `attempt`。Worker 必须把 attempt 传给任务认领接口。
- 未识别的 `schema_version` 必须拒绝执行并上报永久契约错误，不能猜测字段含义。
- Celery 序列化器只允许 `json`，`accept_content` 只允许 `json`。

### 8.4 现有字段映射

| Crawler 契约 | PostgreSQL | 规则 |
|---|---|---|
| `CrawlMode.INCREMENTAL` | `crawl_job_type.incremental` | 直接映射 |
| `CrawlMode.FULL` | `crawl_job_type.full` | 直接映射 |
| `CrawlMode.PRODUCT` | `crawl_job_type.single_product` | 服务边界显式映射 |
| `CrawlMode.RETRY` | 原任务类型 + `metadata.retry_of` | 不新增持久化任务类型 |
| `cleanup` | 无 `crawl_jobs` 类型 | 仅作为 `maintenance` 内部任务，不进入采集任务枚举 |

## 9. 投递、认领与状态流

### 9.1 创建流程

```text
FastAPI 校验请求和来源
  → 计算 idempotency_key
  → PostgreSQL 事务内创建或返回已有 crawl_jobs 记录
  → 事务提交
  → 发送 Celery SourceJob，设置 Celery task_id=job_id
  → 返回 crawl_job
```

如果 PostgreSQL 提交成功但 Redis 入队失败，API 返回可重试的依赖错误，同时保留 `queued` 任务。Maintenance 对账任务会扫描超过宽限期仍为 `queued` 的任务并重新投递。

### 9.2 Worker 认领

`crawl_jobs` 需要保存 `execution_token`、`execution_lease_until` 和 `last_attempt`。Worker 收到消息后，必须先通过 FastAPI 在 PostgreSQL 中执行原子认领：

```text
输入：job_id, celery_task_id, attempt, lease_duration

queued：
  → status=running
  → 生成并写入新的随机 execution_token
  → 写入 execution_lease_until、last_attempt
  → 返回 execution_token 并获得执行权

running 且 attempt > last_attempt：
  → 这是 Celery 的下一次重试
  → 生成新 execution_token，更新租约和 last_attempt
  → 返回 execution_token 并获得执行权

running 且 execution_lease_until 已过期：
  → 这是 Worker 丢失后的合法接管
  → 生成新 execution_token，更新租约和 attempt
  → 返回 execution_token 并获得执行权

running 且租约有效、attempt <= last_attempt：
  → 重复或并发消息，跳过

completed / failed / cancelled：
  → 过期消息，跳过
```

`celery_task_id` 用于关联日志，不能充当租约所有权令牌。`execution_token` 由认领接口为每次成功认领随机生成；运行期间按不超过租约时长 1/3 的周期续租。续租和状态提交只允许当前 token 成功，防止旧 Worker 在租约被接管后继续提交。来源锁限制跨任务的来源并发，数据库执行租约限制同一业务任务的执行权，两者职责不同。

对产品子任务使用稳定业务 `task_id`、attempt 和处理检查点保证重复执行安全。数据库写入必须使用唯一约束或 upsert，不能依赖 Celery “只投递一次”。

### 9.3 状态机

```text
queued → running → completed
                 ↘ failed
                 ↘ cancelled
```

- Celery 内部重试期间数据库任务保持 `running`，下一次更大的 attempt 可重新认领；重试次数和下次时间写入 `crawl_logs.context` 或 `crawl_jobs.metadata`。
- 只有重试耗尽或永久错误才进入 `failed`。
- Redis 中的 active、scheduled、reserved 状态只用于运行观测，不覆盖 PostgreSQL 状态。
- 已取消任务即使仍在 Broker 中，也会因认领/状态检查而跳过。

### 9.4 对账

Maintenance 定时执行以下只读判定和幂等恢复：

- `queued` 超过入队宽限期：重新发送 SourceJob。
- `running` 的执行租约到期：等待 Broker visibility 重投或由受控恢复任务接管；接管前再次检查终态和检查点，不盲目从头执行。
- PostgreSQL 已终态但 Redis 仍有重复消息：由 Worker 状态门禁跳过。

## 10. Celery 可靠性配置

- `task_acks_late = True`。
- `task_reject_on_worker_lost = True`。
- `worker_prefetch_multiplier = 1`，防止长任务被单个 Worker 过量预取。
- `task_track_started = False`；权威 started 状态由 PostgreSQL 认领产生。
- 不配置 Redis result backend。
- `visibility_timeout` 必须大于最长 hard time limit、网络宽限和关停宽限之和。
- 每类任务设置明确 soft/hard time limit，Browser 任务可比 HTTP 任务更长。
- Worker 关停先停止取新任务，再在宽限期内完成或安全重投现有任务。
- Broker 连接启用启动重试和有界退避；单个任务内部不无限重连 Redis。

Redis Broker 提供至少一次而不是恰好一次投递。系统正确性来自数据库认领、幂等处理和唯一约束，而不是假设消息永不重复。

## 11. 重试策略

### 11.1 默认退避

```text
最大自动重试：3 次
第 1 次：5 分钟后
第 2 次：30 分钟后
第 3 次：2 小时后
```

延迟加入小幅随机抖动，避免同一时间大量恢复任务再次冲击来源。`Retry-After` 合法且更长时应尊重服务端值，并设置平台允许的上限。

### 11.2 可重试

- 网络超时、连接中断和临时 DNS 故障。
- HTTP 429。
- HTTP 500、502、503、504。
- FastAPI 或 Redis 的短时不可用。
- Worker 异常退出导致的未确认任务。

### 11.3 不自动重试

- robots.txt 或条款明确禁止。
- 需要登录、出现验证码或其他访问控制。
- 来源配置错误、消息版本不支持或数据契约不合法。
- HTTP 404、410。
- 解析规则确定性失败；应进入 drift/人工处理流程，而不是重复请求来源。

### 11.4 失败记录

最终失败写入 PostgreSQL：

```text
crawl_jobs.status = failed
crawl_logs.context = {
  error_class,
  error_code,
  url_fingerprint,
  attempt,
  retryable,
  http_status,
  next_retry_at
}
```

日志禁止保存认证信息和完整敏感 URL 查询参数。

## 12. Key 命名与数据生命周期

统一前缀：

```text
laptop:<environment>:<domain>:<purpose>:<identifier>
```

示例：

```text
laptop:dev:lock:source:<source_id>
laptop:dev:lock:product:<source_id>:<source_product_hash>
laptop:dev:rate:domain:<domain_hash>
laptop:dev:semaphore:domain:<domain_hash>
laptop:dev:idempotency:crawl:<request_hash>
laptop:dev:health:worker:<worker_id>
laptop:dev:cache:v1:brands
laptop:dev:cache:v1:laptop:<slug>
laptop:dev:cache:v1:facets:<query_hash>
```

约束：

- `<environment>` 只能来自受控枚举，如 `dev`、`test`、`staging`、`prod`。
- URL、查询参数和任意用户输入先规范化并哈希，不能直接拼接为 Key。
- Cache Key 包含版本号，结构性变化时提升版本，不批量扫描旧 Key。
- 禁止生产代码使用 `KEYS`；诊断和清理使用前缀明确的 `SCAN`，并设置批量上限。
- Celery Transport 使用独立全局前缀，例如 `laptop:<environment>:celery:`。

## 13. 锁、限速与并发

### 13.1 来源锁

```text
Key: laptop:<env>:lock:source:<source_id>
Value: 随机 128-bit ownership token
初始 TTL: 30 分钟
续租周期: 不超过 TTL 的 1/3
```

- 获取：`SET key token NX PX ttl`。
- 续租：Lua 脚本比较 token 后执行 `PEXPIRE`。
- 释放：Lua 脚本比较 token 后执行 `DEL`。
- 获取失败：记录 `duplicate_active_source` 并跳过，不启动第二个相同来源任务。
- 续租失败：停止产生新的外部副作用并上报任务异常。
- 锁只限制并发，数据库原子认领和唯一约束仍是正确性基础。

产品级锁使用：

```text
laptop:<env>:lock:product:<source_id>:<source_product_hash>
```

### 13.2 域名限速

限速以规范化域名为主、来源配置为参数，使用 Lua 原子维护令牌桶：

- 品牌官网静态页面默认每秒最多 1 次。
- 动态官方店铺默认每 2–5 秒最多 1 次。
- 同一域名跨 Worker 的并发上限由 Redis 信号量控制。
- 获取许可支持超时和取消；取消必须在 `finally` 中释放并发槽。
- 信号量条目带租约 TTL，Worker 崩溃后可自动回收。
- 收到 429 后记录域名冷却时间；冷却期内不发送新请求。
- 不通过更换 IP、伪造登录或规避验证码绕开限制。

默认值必须可按来源配置覆盖，并设置平台级安全上限。

## 14. 请求幂等

### 14.1 幂等键

FastAPI 根据以下规范化字段计算请求哈希：

```text
source_id + mode + canonical_product_url(if any) + explicit_idempotency_key(if any)
```

Redis 短期 Key：

```text
laptop:<env>:idempotency:crawl:<request_hash> → job_id
```

建议 TTL：

| 请求 | TTL |
|---|---:|
| 增量来源任务 | 10 分钟 |
| 全量来源任务 | 2 小时 |
| 单产品任务 | 5 分钟 |

### 14.2 一致性要求

- Redis `SET NX EX` 用于快速返回已有 `job_id`，但数据丢失后仍可能收到重复请求。
- PostgreSQL 的 `crawl_jobs` 应增加稳定 `idempotency_key` 和唯一约束，作为最终兜底。
- 相同幂等键返回原任务，不创建新任务。
- 用户明确要求再次执行时必须提供新的显式幂等键或使用受权限保护的重试接口。
- 重试不是新的业务任务；记录 `retry_of`，沿用原任务语义。

## 15. API 缓存

FastAPI 使用 Cache Redis 实现 cache-aside：

```text
读取：查缓存 → miss 时查 PostgreSQL → 带 TTL 写缓存 → 返回
写入：先提交 PostgreSQL → 再删除相关缓存 → 删除失败只告警
```

建议 TTL：

| 数据 | TTL |
|---|---:|
| 品牌列表 | 30 分钟，加随机抖动 |
| 首页最新产品 | 5 分钟，加随机抖动 |
| 产品详情 | 5 分钟，加随机抖动 |
| 筛选聚合 | 5 分钟，加随机抖动 |
| 搜索建议 | 10 分钟，加随机抖动 |

不缓存后台审核数据、采集日志、任务实时状态、草稿、隐藏产品或权限相关响应。

缓存要求：

- 缓存值包含 `schema_version` 和生成时间。
- 使用稳定 JSON，不使用 pickle。
- 空结果可短时缓存，防止缓存穿透。
- 热点 miss 使用短租约重建锁防止击穿；未获得锁的请求可直接回源或短暂等待，不能无限阻塞。
- 产品发布、隐藏、报价更新、品牌更新和采集完成触发精确失效。
- 缓存删除失败不能回滚 PostgreSQL 写入；短 TTL 是最终收敛保障。

## 16. 调度

Celery Beat 负责：

- 按来源 `crawl_interval_minutes` 生成错峰增量任务。
- 定期执行 `queued` 任务投递对账。
- 清理过期协调 Key 的辅助索引；TTL Key 本身不依赖全库扫描。
- 汇总运行指标，不把统计结果只保存在 Redis。

每个周期任务都使用固定时间窗幂等键。例如每日任务的幂等输入包含日期和来源 ID。Beat 重启或重复调度不能产生重复业务任务。

## 17. 健康检查与可观测性

### 17.1 API 健康语义

- `/health`：仅表示 API 进程存活，不访问依赖。
- `/ready`：检查 PostgreSQL、Core Redis 和 Cache Redis 的快速连通性；每项有严格短超时。
- Worker 心跳不作为 API readiness 的硬条件，单独暴露为采集子系统状态。

### 17.2 指标

至少提供：

- 各队列长度、最老消息等待时间和投递失败数。
- Worker 在线数、active/reserved 数、任务运行时和 Worker 丢失数。
- 成功、失败、重试、重复跳过和超时任务数。
- 按域名的 429、冷却、限速等待和并发使用情况。
- Core/Cache 内存、连接数、拒绝连接数、命令延迟和淘汰数。
- 缓存 hit/miss、重建锁竞争和失效失败数。
- PostgreSQL `queued`/`running` 状态与 Broker 运行状态的对账差异。

### 17.3 日志

所有任务日志包含：

```text
job_id, task_id, source_id, task_name, queue, attempt,
worker_id, schema_version, url_fingerprint, event
```

日志不得记录 Redis 密码、API Token、Cookie、完整页面内容和敏感查询参数。

## 18. 故障处理

| 故障 | 预期行为 |
|---|---|
| Core Redis 暂时不可用 | API 保留 PostgreSQL `queued` 记录并返回可重试错误；对账恢复投递 |
| Core Redis 数据丢失 | 依据 PostgreSQL 未完成任务重新投递；锁和限速状态自然重建 |
| Cache Redis 不可用 | API 回源 PostgreSQL，记录降级指标，不影响写入 |
| Worker 处理时崩溃 | late ack 和 visibility timeout 触发重投；数据库认领与检查点保证幂等 |
| Worker 在提交成功后、确认消息前崩溃 | 重投消息读取终态后安全跳过 |
| 锁续租失败 | 停止新增副作用，上报异常，依靠 TTL 回收租约 |
| 任务契约版本未知 | 拒绝执行并记录永久契约错误 |
| Core 达到内存上限 | `noeviction` 显式失败并告警，禁止静默丢队列或锁 |

## 19. 安全配置

- Redis 仅监听容器私网或受控内网，禁止直接暴露公网端口。
- 开发示例使用占位凭据；仓库不提交真实密码和 Token。
- Core 与 Cache 使用不同凭据；生产环境按最小权限配置 ACL。
- 禁用或重命名危险管理命令不能替代网络隔离和 ACL。
- 跨主机连接必须验证 TLS 证书。
- Celery 禁止 pickle、yaml 等非 JSON 反序列化格式。
- Key 和日志中不保存 Cookie、Token、密码或完整敏感 URL。

## 20. 测试与验收

### 20.1 单元测试

- 消息版本、枚举和字段映射。
- 任务路由到正确队列。
- 可重试/永久错误分类和退避时间。
- Cache Key 规范化、版本和 TTL。
- 敏感 URL 指纹化与日志脱敏。

### 20.2 Redis 集成测试

- 锁只能由所有者续租和释放，TTL 到期后可重新获取。
- 限速与并发在多个客户端间保持全局约束，取消和异常会释放槽位。
- 幂等并发请求只返回一个权威 `job_id`。
- Core `noeviction` 与 Cache `allkeys-lru` 分别生效。
- Cache miss、空值缓存、失效和防击穿行为正确。

### 20.3 端到端测试

- FastAPI 创建数据库任务后成功入队并由 Worker 消费。
- Redis 在数据库提交后故障，恢复后由对账任务补投。
- Worker 崩溃、visibility timeout 后重投且业务只提交一次。
- 429 按 `Retry-After` 或平台退避进入冷却，不绕过限制。
- robots.txt、登录和验证码错误不自动重试。
- HTTP 与 Browser 队列互不阻塞。
- Cache Redis 故障时公共 API 可回源 PostgreSQL。

集成测试使用真实 Redis 7 容器，不用 fakeredis 代替 Lua、TTL、阻塞和并发语义。测试必须清理自己的环境前缀，禁止执行无前缀 `FLUSHALL` 连接共享环境。

### 20.4 第一阶段验收标准

- 两类 Redis 实例的 Docker 配置、健康检查和安全默认值可运行。
- Celery 队列、路由、Worker 和 Beat 配置与现有 Crawler 契约一致。
- PostgreSQL 创建任务、Redis 投递失败和对账恢复路径经过测试。
- 重复投递、Worker 崩溃和重复 API 请求不会产生重复业务写入。
- 来源锁、域名限速、并发信号量和 429 冷却经过并发测试。
- FastAPI 公共缓存可降级，缓存故障不阻塞数据库写入。
- 日志和指标能按 `job_id`、`source_id`、队列和尝试次数定位问题。
- README 提供本地启动、Worker 启动、Beat 启动、测试和故障恢复说明。

## 21. 实施前置条件

1. 将 FastAPI、Crawler 和 PostgreSQL 已完成分支合入同一个集成基线，避免 Redis 分支复制或猜测上下游实现。
2. 统一 `source_id` 在消息中的格式；当前 Crawler 使用字符串，而数据库主键是 UUID，必须确定是直接传 UUID 字符串还是稳定 slug。
3. 为 FastAPI 增加任务创建、带执行租约的认领/续租、事件和终态更新内部契约。
4. 为 PostgreSQL 补充请求幂等唯一约束，以及 `execution_token`、`execution_lease_until`、`last_attempt` 执行门禁字段；确认幂等使用独立列还是专用请求表。
5. 确认 Celery、redis-py 及完整依赖图在 Python 3.14 下通过安装和测试；不静默降低 Python 版本。
6. 根据实际最长任务时间确定 soft/hard time limit、visibility timeout、锁 TTL 和续租周期。

这些条件未确认前可以实现基础 Redis 容器和纯协调原语，但不能宣称端到端任务可靠性已经完成。
