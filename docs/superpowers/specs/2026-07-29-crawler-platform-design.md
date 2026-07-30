# 长期可维护的 Laptop Crawler 设计

日期：2026-07-29  
状态：已完成方案确认，等待书面复核

## 1. 背景与目标

本项目为中国大陆消费级笔记本目录提供独立 Crawler。Crawler 只负责发现公开商品、获取页面、保存原始证据、解析、标准化、质量判定并通过 FastAPI 提交结果，不直接写 PostgreSQL，也不决定商品合并或发布。

运行环境为 Windows 11 上的 Docker Desktop，服务使用 Linux 容器。所有来源每天采集一次，并在时间窗口内错峰调度。

长期接入范围为 15 个品牌族的官网和对应京东旗舰店：

- 国内：联想/ThinkPad、华为、荣耀、小米/Redmi、机械革命、雷神。
- 国外：Apple、华硕/ROG、惠普、戴尔/Alienware、宏碁、微星、三星、Microsoft Surface、LG。

“接入”表示提供来源清单、Adapter、测试样本和合规采集能力。若来源要求登录、出现验证码、robots.txt 禁止采集或明确拒绝自动访问，来源必须进入 `blocked` 状态；本项目不绕过访问控制。如果某品牌不存在可核验的京东官方旗舰店，则记录为 `source_unavailable` 并附核验信息，不能误报为访问阻断。

## 2. 非目标

- 不实现 FastAPI、PostgreSQL、审核后台或前端页面。
- 不自动合并跨来源产品，只生成重复候选及匹配证据。
- 不实现验证码绕过、登录模拟、付费墙绕过或指纹对抗。
- 不在第一阶段引入 Kubernetes、MinIO、分布式追踪或独立数据湖。
- 不将 Redis 用作业务数据库、原始页面存储或永久死信库。

## 3. 技术路线

采用模块化异步流水线和 Celery/Redis：

- Python 3.14。
- `httpx` 处理静态页面和公开 JSON 接口。
- Playwright 只用于经过确认必须运行 JavaScript 的来源。
- `selectolax` 解析 HTML，Pydantic v2 定义内部模型和外部契约。
- Celery 负责调度、任务拆分、超时和任务级重试。
- Redis 只作为 Broker，并开启 AOF。
- `structlog` 输出结构化日志，`prometheus-client` 暴露指标。
- FastAPI 是唯一业务数据入口；本仓库只实现客户端并定义所需契约。

不采用 Scrapy，是因为它会改变现有 Adapter 和异步客户端边界，并增加与领域标准化、API 提交生命周期的适配成本。不采用单进程 asyncio/APScheduler，是因为 30 个左右来源长期运行时需要任务恢复、资源隔离和可观测的失败状态。

## 4. 总体架构

系统包含以下运行角色：

1. `crawler-beat` 每天创建来源级任务，并对来源启动时间做确定性错峰。
2. Redis Broker 保存待处理任务，不保存 HTML 或业务结果。
3. `crawler-worker-http` 执行来源发现和静态产品任务。
4. `crawler-worker-browser` 低并发执行需要 Playwright 的产品任务。
5. Source Adapter 提供来源发现、抓取要求和字段提取规则。
6. 公共处理流水线保存 Artifact、标准化字段、执行质量判定并提交 API。
7. FastAPI/PostgreSQL 保存任务状态、页面状态、产品观察和重复候选。
8. Docker 共享卷保存压缩 HTML/JSON 和必要截图；API 仅保存 Artifact URI、哈希和元数据。

来源任务只负责发现产品并生成产品任务。单个产品任务完成预检、获取、保存证据、解析、标准化、质量判定和提交，避免在 Redis 中传递大对象。HTTP 与 Browser 使用不同队列，浏览器资源耗尽或崩溃不会阻塞静态来源。

## 5. 模块边界

### 5.1 SourceAdapter

每个来源 Adapter 只负责：

- 发现产品入口并生成规范化 URL 和来源产品 ID。
- 声明抓取模式、等待条件和来源级提取规则。
- 从 Artifact 中提取来源字段及字段证据。

Adapter 不直接创建 HTTP/Browser 客户端，不实现公共重试，不执行跨来源合并，也不复制通用标准化逻辑。

核心接口概念如下：

```python
class SourceAdapter(Protocol):
    manifest: SourceManifest

    async def discover(self, context: DiscoveryContext) -> AsyncIterator[DiscoveredProduct]: ...
    def build_fetch_request(self, product: DiscoveredProduct) -> FetchRequest: ...
    def parse(self, artifact: FetchArtifact) -> ParsedObservation: ...
```

### 5.2 Fetcher

`HttpFetcher` 和 `BrowserFetcher` 实现统一的抓取结果接口，公共负责：

- 连接池和浏览器生命周期。
- 超时、响应大小限制和内容类型校验。
- ETag、Last-Modified 和 `304 Not Modified`。
- 明确 User-Agent、robots.txt 检查和每域名限速。
- 将网络错误映射为统一错误分类。

来源只能通过 `FetchRequest` 声明必要行为，不能任意覆盖全局安全和合规限制。

### 5.3 ArtifactStore

首期实现 `LocalVolumeArtifactStore`：

- HTML/JSON 使用压缩格式保存。
- 路径由来源、日期和内容哈希生成，不信任远端文件名。
- 写入使用临时文件和原子替换，避免 Worker 中断产生半文件。
- 返回 `artifact_uri`、`raw_hash`、媒体类型、字节数和创建时间。
- 截图默认关闭，只在解析失败或结构漂移时保存。
- 以 `job_id` 和产品任务 ID 保存原子写入的处理检查点，记录最近完成阶段、Artifact URI 和待提交结果 URI。

### 5.4 Processing

公共 Processing 包含：

- URL 与来源身份规范化。
- 品牌、CPU、GPU、内存、存储、屏幕、重量和价格标准化。
- 字段完整度、范围检查、来源一致性和结构漂移判定。
- 重复候选特征生成，但不做最终合并。

Parser 和 Normalizer 都有显式语义版本。页面未变但任一规则版本升级时，系统从已有 Artifact 离线重放，不重新访问来源。

### 5.5 ApiClient

ApiClient 统一负责服务认证、超时、响应校验和有限的进程内提交重试。它不能直接访问数据库。

## 6. 数据契约

对外提交模型为 `ProductObservation`：

```text
ProductObservation
├── schema_version
├── parser_version
├── normalizer_version
├── observed_at
├── source
│   ├── source_id
│   ├── source_type
│   ├── canonical_url
│   └── source_product_id
├── product_identity
│   ├── brand_family
│   ├── name
│   └── model_number
├── variants[]
│   ├── source_sku
│   ├── specifications
│   └── offers[]
├── artifact
│   ├── artifact_uri
│   ├── raw_hash
│   ├── semantic_hash
│   └── media_type
├── field_provenance[]
└── quality
    ├── status
    ├── completeness_score
    └── warnings[]
```

契约规则：

- 一页可以包含多个 Variant，每个 Variant 可以包含多个带 `observed_at` 的 Offer。
- 价格使用 `Decimal` 和 ISO 4217 货币代码，禁止浮点数。
- 内部时间一律使用带时区的 UTC；界面和报告可转换为北京时间。
- 无法解析的字段保持 `null` 并保留来源文本，不猜测参数。
- `field_provenance` 记录字段路径、原始值以及 JSONPath、CSS 选择器或派生规则。
- `raw_hash` 代表保存的原始响应；`semantic_hash` 由稳定业务字段生成，忽略广告、埋点和无关脚本。
- 来源产品 ID 和 SKU 优先作为身份；缺失时使用规范化 URL 作为来源内回退身份。

Celery 消息只包含 `schema_version`、`job_id`、`source_id`、URL/来源产品 ID、抓取模式和尝试次数。消息中禁止出现 HTML、Cookie、Token 或完整 Pydantic Observation。

幂等键由以下值生成：

```text
source_id
+ source_product_id/source_sku/canonical_url
+ effective_content_hash
+ parser_version
+ normalizer_version
```

有解析结果时 `effective_content_hash` 使用 `semantic_hash`，解析失败时使用 `raw_hash`。相同幂等键重复提交不会创建重复记录；规则版本升级会形成可审计的新观察版本。

## 7. FastAPI 依赖契约

Crawler 定义以下内部 API 期望，但不实现服务端：

1. 页面状态查询：根据 `source_id` 和 `canonical_url` 返回 ETag、Last-Modified、Artifact URI、哈希、Parser/Normalizer 版本和最近状态。
2. Observation 提交：接收 `ProductObservation` 和 `Idempotency-Key`，重复提交返回既有结果。
3. 任务事件上报：接收开始、心跳、部分完成、完成和终态失败事件。
4. CrawlReport 提交：接收来源级发现数、成功数、跳过数、警告数、失败数和错误分类汇总。

建议路径固定为：

```text
POST /internal/crawler/v1/page-states/lookup
POST /internal/crawler/v1/observations
POST /internal/crawler/v1/jobs/{job_id}/events
POST /internal/crawler/v1/crawl-reports
```

服务认证令牌只从环境变量或 Docker Secret 读取。客户端日志不得输出令牌、Cookie、完整请求正文或完整响应正文。

## 8. 产品任务数据流

1. Worker 根据 `source_id` 载入注册的 Adapter 和 SourceManifest。
2. 调用页面状态查询，取得条件请求头、历史哈希和处理规则版本。
3. 若远端返回 304 且规则版本未变化，记录 `unchanged` 并结束。
4. 若规则版本变化且既有 Artifact 可用，直接读取 Artifact 离线重放，不发送来源请求。
5. 若规则版本变化但 Artifact 已过期或丢失，不携带条件请求头，执行一次完整获取，避免收到无法重放的 304。
6. 若取得新内容，先原子保存 Artifact 和任务检查点，再执行解析；解析失败仍保留证据。
7. 执行公共标准化和质量判定，计算 `semantic_hash`，将待提交 Observation 原子保存为检查点载荷。
8. 以确定的幂等键向 FastAPI 提交 Observation；API 故障后的任务重试先恢复检查点，不重新访问来源。
9. 更新任务事件和来源级 CrawlReport，成功后清理临时待提交载荷，保留 Artifact 元数据。

仅产品列表中消失不能直接判定下架。详情页连续两个每日周期返回 404/410 后，Crawler 才提交 `unavailable_candidate`，由 API/审核层决定最终状态。

## 9. 错误处理与恢复

错误分为三类：

### 9.1 可恢复错误

网络超时、连接中断、429、5xx、浏览器进程崩溃和 API 暂时不可用使用指数退避与随机抖动。必须遵守 `Retry-After`。抓取默认每轮最多尝试三次；达到上限后上报终态失败，等待下一次计划任务或人工重放。

### 9.2 内容异常

解析器失效、字段漂移和质量不合格不重复下载相同内容。系统保存 Artifact、错误分类和字段证据，修复 Parser 后通过离线重放验证并重新提交。

### 9.3 合规阻断

robots.txt 禁止、登录要求、验证码和明确拒绝访问立即标记为 `blocked`。此类错误不自动重试，也不尝试规避。

Worker 使用 late acknowledgement，并开启 worker 丢失后的任务重新入队。Redis visibility timeout 必须大于任务 hard time limit。任务可能重复执行，因此所有外部写入都必须幂等。终态失败写入 FastAPI，不依赖 Redis 保存永久死信。

每域名使用 Redis 分布式令牌桶和并发信号量，保证跨 Worker 的全局限制。Celery 自带的每 Worker rate limit 不能作为唯一限速手段。

## 10. 来源组织和交付批次

官网使用独立 Adapter；京东使用共享 `JdPlatformAdapter`，品牌差异放在 SourceManifest 或小型钩子中。不得复制 15 套平台级请求和解析代码。

每个 SourceManifest 包含：

- 稳定 `source_id`、品牌族和来源类型。
- 入口 URL、允许域名和产品 URL 规则。
- HTTP/Browser 策略、调度窗口、域名速率和并发上限。
- Adapter、Parser 版本和启用状态。
- 合规检查日期、限制说明和联系信息。

交付顺序：

1. 基础设施：模拟来源、固定样本和完整任务闭环。
2. 第一批：联想/ThinkPad、华硕/ROG、惠普、戴尔/Alienware及对应京东来源。
3. 第二批：Apple、宏碁、微星、华为、荣耀及对应京东来源。
4. 第三批：小米/Redmi、机械革命、雷神、三星、Microsoft Surface、LG及对应京东来源。

一个来源只有在通过公共 Adapter 契约测试、固定样本回归测试和连续七天每日运行检查后才算完成。受访问限制的来源以正确、可解释的 `blocked` 状态验收；不存在可核验官方店铺的来源以 `source_unavailable` 和核验记录验收。

## 11. 测试策略

### 11.1 单元测试

覆盖 URL 规范化、哈希、幂等键、标准化、质量分级和错误分类。测试不访问网络，并使用参数化样例覆盖正常、边界和非法输入。

### 11.2 Adapter 契约测试

所有 Adapter 运行同一套公共测试，验证来源元数据、发现结果、分页终止、重复消除、字段来源、错误映射和禁止职责。新增来源不能绕过该测试套件。

### 11.3 固定样本回归测试

每个来源保存脱敏压缩样本，至少包含列表、详情、多配置、缺字段、下架和结构异常。Parser/Normalizer 变更时重放全部相关样本并比较 Observation。

### 11.4 集成测试

Docker Compose 启动 Redis 和模拟 FastAPI，验证消费、重试、超时、Worker 崩溃恢复、幂等提交、Artifact 原子写入和 CrawlReport。Playwright 只访问本地测试页面。

### 11.5 受控烟雾测试

真实来源烟雾测试默认关闭，只能手动启用，每个来源只请求少量公开页面，并使用生产 User-Agent 和限速。真实来源不可作为 CI 必需条件。

质量门禁为：

```text
ruff format --check
ruff check
mypy
pytest
docker compose config
```

## 12. 可观测性和 Artifact 生命周期

所有日志包含 `job_id`、`source_id`、任务类型和 URL 指纹。指标至少包含：

- 发现商品数及其相对历史变化。
- HTTP 状态、304 命中率、429 和 blocked 次数。
- 抓取、解析、标准化和 API 提交耗时。
- 字段完整度、解析失败字段和结构漂移率。
- 语义变更率、重试次数和终态错误分类。
- 队列等待时间、Worker 心跳和浏览器异常退出次数。

Artifact 使用可配置磁盘配额和保留策略：不为 304 创建新文件；优先保留解析失败、结构漂移和语义变更样本；成功且长期不变的旧快照可按策略清理。清理只删除 Artifact 文件，不删除 API 中的哈希、URI 元数据和审计记录；已清理 URI 必须能明确返回 `expired`，不能伪装为文件损坏。

## 13. 项目结构

```text
crawler-python/
├── crawler/
│   ├── app.py
│   ├── settings.py
│   ├── contracts/
│   │   ├── jobs.py
│   │   ├── observations.py
│   │   └── reports.py
│   ├── adapters/
│   │   ├── base.py
│   │   ├── registry.py
│   │   ├── manifests.py
│   │   ├── official/<brand>/
│   │   └── platforms/jd/
│   ├── fetching/
│   │   ├── http.py
│   │   ├── browser.py
│   │   ├── limiter.py
│   │   └── policy.py
│   ├── processing/
│   │   ├── pipeline.py
│   │   ├── normalization.py
│   │   ├── quality.py
│   │   └── identity.py
│   ├── storage/artifacts.py
│   ├── clients/api.py
│   ├── workers/
│   │   ├── celery_app.py
│   │   ├── tasks.py
│   │   └── schedules.py
│   └── observability/
│       ├── logging.py
│       └── metrics.py
├── tests/
│   ├── fixtures/
│   ├── unit/
│   ├── adapter_contract/
│   └── integration/
├── scripts/replay_artifact.py
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── uv.lock
├── .env.example
└── README.md
```

不提前创建空模块。品牌目录只包含当前 Adapter 实际需要的 Manifest、发现器、Parser 和样本；单文件确实过大或职责出现第二个稳定变化原因时再拆分。

## 14. 依赖与运行配置

运行依赖保持为：

```text
celery[redis]
httpx
playwright
selectolax
pydantic
pydantic-settings
structlog
prometheus-client
```

开发依赖为：

```text
pytest
pytest-asyncio
respx
pytest-cov
ruff
mypy
```

使用 `pyproject.toml` 声明 Python 3.14，并提交 `uv.lock` 固定完整依赖图。Docker 构建和 CI 必须使用锁文件。若某个关键依赖尚不支持 Python 3.14，应在实现前停止并记录兼容性证据，不静默降级运行时版本。

Docker Compose 包含 `redis`、`crawler-beat`、`crawler-worker-http` 和 `crawler-worker-browser`。FastAPI/PostgreSQL 从外部 Docker 网络接入。Celery 不启用结果后端，任务状态以 FastAPI 为准。Browser Worker 使用低并发和明确内存限制，Artifact 目录挂载到 Windows 持久化路径。

所有配置由 Pydantic Settings 在启动时校验。SourceManifest 不保存密钥、Cookie 或 Token。环境变量缺失、来源 ID 重复、域名不在允许列表或速率无效时，进程必须启动失败并给出明确错误。

## 15. 实施分解

本文件是整个 Crawler 项目的总设计，不作为单次大提交的实施范围。实施拆成以下相互验收的计划：

1. 平台基础计划：项目骨架、契约、配置、模拟 Adapter、HTTP Fetcher、Artifact/检查点、Processing、ApiClient、Celery/Redis、日志指标和测试基础设施。
2. Browser 能力计划：Playwright Worker、浏览器生命周期、资源限制、本地动态页面测试和故障恢复。
3. 第一批来源计划：联想/ThinkPad、华硕/ROG、惠普、戴尔/Alienware官网及对应京东来源。
4. 第二批来源计划：Apple、宏碁、微星、华为、荣耀官网及对应京东来源。
5. 第三批来源计划：小米/Redmi、机械革命、雷神、三星、Microsoft Surface、LG官网及对应京东来源。
6. 七日稳定性计划：错峰调度、磁盘配额验证、来源状态复核、运行报告和验收修复。

下一步只为“平台基础计划”编写实施计划。每个来源批次开始前，需要根据当时可公开访问的页面、合规状态和固定样本补充批次级设计，不能在总设计中猜测具体选择器或接口。

## 16. 验收标准

- 15 个品牌族的官网和对应京东来源都有 SourceManifest 与 Adapter，或有可审计的 `blocked` / `source_unavailable` 结论。
- 每个来源通过公共契约测试和固定样本回归测试。
- HTTP 与 Browser 队列隔离，单一来源故障不阻塞其他来源。
- Worker 中断后任务能够恢复；重复执行不产生重复 Observation。
- 页面未变时使用条件请求；规则升级时可从 Artifact 离线重放。
- 原始证据先于解析保存，解析失败不会丢失诊断材料。
- 日志、指标和 CrawlReport 能定位到 job、source、任务阶段和错误分类。
- 连续七天每日运行不存在未分类错误；所有阻断和失败都有明确终态。
- Crawler 不直接访问 PostgreSQL，不执行商品发布或跨来源自动合并。
