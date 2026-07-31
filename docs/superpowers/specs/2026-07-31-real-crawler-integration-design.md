# 官网与京东真实采集整合设计

## 目标

修复当前 crawler 的双重契约冲突，建立一条统一、可测试、可暂停、遵守 robots 和域名白名单的真实采集链路，并为联想、华硕、惠普、戴尔、宏碁中国官网及京东公开笔记本目录提供首轮增量采集入口。

## 当前根因

合并后的代码同时存在两套模型：品牌官网适配器依赖 `BaseAdapter`、`ProductObservation`、`manifest.brand`，而调度与 JD 适配器依赖 `SourceAdapter`、`ParsedObservation`。共享 `SourceManifest` 缺少旧适配器要求的字段，质量模块导入的 `ProductObservation` 也不存在，因此真实任务无法稳定运行。

## 优化后的统一框架

统一保留以下边界：

1. `SourceManifest`：保存 source id、品牌、来源类型、允许域名、解析/标准化版本、限速与启用状态。
2. `SourceAdapter`：提供 `discover(list_html, base_url)`、`parse(detail_html, source_url)`、`normalize(raw)` 三个来源内行为；官网和 JD 通过适配器实现，不把 HTTP、队列和数据库逻辑塞进适配器。
3. `CrawlerRunner`：负责 robots、域名白名单、请求限速、重试、发现 URL、详情抓取、标准化和质量评估；默认只产生 `ProductObservation`，由发布层决定是否入库。
4. `ObservationPublisher`：通过现有内部 API 提交质量合格的数据；失败可重试，未配置 API 时只写本地 JSONL 原始结果，避免静默丢数据。
5. `SourceCatalog`：集中维护已确认的中国官网目录入口和京东公开目录入口；每个入口拥有来源 ID、入口 URL、品牌、域名和抓取模式。

## 来源入口

首轮使用以下公开入口作为候选，并在实际请求前验证 robots 和 HTTP 状态：

- Lenovo China：`https://www.lenovo.com.cn/`，候选产品入口由站内链接发现。
- ASUS China：`https://www.asus.com.cn/laptops/`。
- HP China：`https://www.hp.com/cn-zh/shop/laptops-tablets/personal-laptops.html`。
- Dell China：`https://www.dell.com/zh-cn/shop/laptops-2-in-1-pcs/scr/laptops`。
- Acer China：`https://www.acer.com.cn/laptops`。
- JD public catalog：`https://list.jd.com/list.html?cat=670,671,672`，只保留标题明确为笔记本且品牌规则匹配的条目。

入口验证失败时记录为 `skipped`，不会绕过重定向、验证码、登录或反爬限制，也不会猜测替代接口。

## 采集策略

- 首轮使用 `incremental` 模式，每个来源最多发现 10 个产品、抓取 3 个详情页作为探测批次。
- 单来源并发为 1；官网请求间隔 3–5 秒，京东请求间隔至少 5 秒。
- 所有请求先检查 robots；仅允许 manifest 中的域名，禁止跨域详情链接。
- 429、5xx、超时走指数退避；401、403、验证码和 robots 禁止直接重试。
- 标准化后运行质量评估；缺型号、缺价格/库存或无法匹配品牌的结果只进入待审核 JSONL，不自动发布。

## 成功标准

- crawler 全部现有单元、适配器契约测试通过。
- 五个官网和京东入口均能完成“入口验证”并给出明确状态；被 robots/403 阻断时有可读原因。
- 至少一个允许访问的来源能完成发现、详情解析、标准化和 JSONL 输出闭环。
- 真实采集命令可重复运行、可限制批次，不依赖 Docker 或外部数据库才能验证解析结果。
- 网站只展示已通过现有发布门禁并成功写入 API 的数据。

