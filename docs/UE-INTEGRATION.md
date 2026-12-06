# UE5 × APP 集成规范

> 对应八个工程问题：资源体积、双向通信、移动端性能、场景更新、资源版本、
> 游览模式、坐标体系、精灵导障分离。
>
> 本仓库交付的是 **APP 侧**（React + FastAPI）：资源清单、分包下发、
> 桥协议、画质分级、点位映射、游览配置。UE 侧按本文档对接即可。

---

## 1. 总体结构

```
React / 移动 APP                     FastAPI 后端                   UE5 运行时
─────────────────                   ─────────────                  ─────────────
展厅列表 / 下载进度   ── GET  /api/halls ──────────►  资源清单表
选画质（设备评分）   ── GET  /api/halls/{slug}/session ─►  选包 + 下发配置
                                              └──────────►  加载子关卡
                                    ◄── POST /api/bridge/.../events ── 展品点击/位置
讲解文案 / 学术资料   ◄── 事件补齐（APP 侧文案）
```

**关键原则**：UE 只做渲染与交互采样；文案、资料、模式、路线、点位全部在 APP 侧。
UE 不硬编码任何中文讲解词，也不持有业务版本号。

---

## 2. 资源分包与按需下载（问题 1 / 4 / 5）

### 清单驱动
每个展厅是一份独立清单（`GET /api/halls/{slug}`），包含：

| 字段 | 含义 |
| --- | --- |
| `levelName` | UE 子关卡资源路径，如 `/Game/Halls/Bronze/Main_Bronze` |
| `packages[].quality` | `high` / `medium` / `low` |
| `packages[].url` | 该档位的 `.pak` 地址（CDN） |
| `packages[].sizeMb` | 体积，下载前展示给用户 |
| `packages[].hash` | 校验值，下载后校验 |
| `packages[].version` | 资源版本，更新只换包 |

### UE 侧落地
1. **持久主大堂**：`/Game/Halls/Lobby/Main_Lobby` 常驻，只加载导航与加载界面。
2. **展厅为子关卡**：每个 `Main_*` 是独立子关卡，通过 Level Streaming 动态加载。
3. **分包**：按 `quality` 打成独立 `.pak`，挂到 `Chunk`（`PrimaryAssetLabel` 或
   `AssetManager` 的 chunk id），安装包只带 `low` 档位与主大堂。
4. **按需下载**：APP 点击展厅 → 调 `GET /api/halls/{slug}/session` → 拿到
   `package.url` → 交给平台下载器（Android `Play Asset Delivery` / iOS
   `On-Demand Resources`，或自建 CDN + 本地解压）→ 完成后再进入关卡。
5. **新增展厅**：只新增一份种子清单 + 一个新的子关卡 `.pak`，不动原有场景。

> 说明：本仓库的 `packages[].url` 为示例 CDN 地址，接入时替换为真实分发地址。

---

## 3. APP ↔ UE 双向通信（问题 2）

协议标识：`jingchu.ue.bridge/1`。提供两种通道：

- **HTTP 轮询**（默认，兼容性好）：UE 侧用 `UHttpRequest`
- **WebSocket**（低延迟，适合 UE 常驻连接）：`/api/bridge/ws/{sessionId}`

WS 消息格式：

```json
// UE → 服务端：下行请求
{ "kind": "command", "type": "set.language", "payload": { "language": "en" } }

// UE → 服务端：上行事件
{ "kind": "event", "event": { "type": "exhibit.clicked", "anchorId": "A-BELL-01" } }

// 服务端 → UE
{ "ok": true, "record": { ... }, "seq": 12, "pendingEvents": [ ... ] }
```


### 3.1 建会话（APP → 后端 → UE）

```
POST /api/bridge/sessions
{ "hallSlug": "hall-bronze", "language": "zh", "quality": "high",
  "deviceScore": 90, "mode": "spirit" }
```

返回 `config`，UE 直接消费：

```json
{
  "protocol": "jingchu.ue.bridge/1",
  "sessionId": "ue-1a2b3c4d5e6f",
  "levelName": "/Game/Halls/Bronze/Main_Bronze",
  "language": "zh",
  "quality": "high",
  "package": { "url": "...", "sizeMb": 1820, "hash": "sha256:..." },
  "mode": "spirit",
  "tour": { "mode": "spirit", "waypoints": ["exhibit-bells"], "narration": [...] },
  "anchors": [
    { "anchorId": "A-BELL-01", "exhibitSlug": "exhibit-bells",
      "virtual": { "x": 1.2, "y": 0, "z": -3.5, "yaw": 0 }, "label": "曾侯乙编钟" }
  ]
}
```

### 3.2 下行指令（APP → UE）

```
POST /api/bridge/sessions/{sessionId}/commands
{ "type": "set.language", "payload": { "language": "en" } }
```

| type | payload | UE 行为 |
| --- | --- | --- |
| `set.language` | `language` | 切换 UI 语言与语音语言 |
| `set.mode` | `mode` | 切换游览模式（不重建场景） |
| `set.quality` | `quality` | 切换画质档位（必要时重载资源） |
| `focus.exhibit` | `anchorId` | 相机聚焦到展品 |
| `spirit.toggle` | `enabled` | 显隐虚拟精灵 |

UE 轮询：

```
GET /api/bridge/sessions/{sessionId}/commands?after=<上次 seq>
```

### 3.3 上行事件（UE → APP）

```
POST /api/bridge/sessions/{sessionId}/events
{ "type": "exhibit.clicked", "hallSlug": "hall-bronze",
  "anchorId": "A-BELL-01", "language": "zh" }
```

服务端**补齐 APP 侧文案**后返回：

```json
{ "seq": 3, "event": {
  "handled": true,
  "exhibit": {
    "slug": "exhibit-bells", "name": "曾侯乙编钟",
    "heritageSlug": "ich-23564", "detailRoute": "/api/heritage/ich-23564"
  }
}}
```

事件类型：`exhibit.clicked`、`position` / `spirit.position`、`mode.changed`、`ready`、`heartbeat`。

APP 轮询：

```
GET /api/bridge/sessions/{sessionId}/events?after=<上次 seq>
```

> 文案、学术资料链接都由 APP 按 `exhibit.slug` / `heritageSlug` 查，
> UE 只回传 `anchorId` 与坐标 —— 满足“不硬编码、可热更”。

---

## 4. 移动端画质分级（问题 3）

`GET /api/quality/tiers` 返回三档：

| 档位 | Lumen | Nanite | 分辨率 | 目标帧率 |
| --- | --- | --- | --- | --- |
| high | 是 | 是 | 1.0 | 60 |
| medium | 否（烘焙） | 否 | 0.85 | 45 |
| low | 否 | 否 | 0.65 | 30 |

APP 用 `navigator.hardwareConcurrency` + `deviceMemory` 估算设备评分，
后端按 `packages[].minDeviceScore` 选包（`GET /api/halls/{slug}/session?deviceScore=60`）。

**UE 侧**:用 `r.DynamicRes.Operation` 与 `Scalability` 控制；
低档关闭 Lumen/Nanite、降低 `ScreenPercentage`、限制 `r.Streaming.PoolSize`。
关卡流送只加载当前展厅，卸载上一展厅，控制发热与内存。

---

## 5. 游览模式配置在 APP 侧（问题 6）

每个展厅的 `tours` 定义四种模式：`free` / `spirit` / `auto` / `scholar`。

- **waypoints**：有序展品 slug 列表
- **narration[].at**：在某展品处播报的文案（多语言）

UE 只接收 `mode` 与 `waypoints`，切换模式不需要重打包场景 ——
APP 下发 `set.mode`，UE 换个相机路径即可。

---

## 6. 统一坐标体系（问题 7）

`GET /api/halls/{slug}/coordinates` 返回同一套点位：

```json
{
  "points": [{
    "anchorId": "A-BELL-01",
    "virtual":  { "x": 1.2, "y": 0, "z": -3.5, "yaw": 0 },
    "physical": { "zone": "一楼·曾侯乙展厅", "x": 12.4, "y": 0, "z": 8.2 }
  }]
}
```

`anchorId` 是两套环境的唯一主键：虚拟精灵与实体悬浮精灵共用同一份点位，
现实场馆布点只认 `anchorId`，避免“虚拟一条路、现实一条路”。

UE 侧在关卡里为每个展品放一个 `TargetPoint`，Actor Tag 设为对应 `anchorId`，
点击时把 Tag 作为事件回传。

---

## 7. 虚拟 / 实体精灵逻辑分离（问题 8）

`GET /api/halls/{slug}/spirit-route?mode=spirit` 返回的每一步都带两套指引：

```json
{
  "order": 0,
  "anchorId": "A-BELL-01",
  "virtual":  { "target": {...}, "navigation": "navmesh" },
  "physical": { "target": {...}, "navigation": "onboard-sensor",
                "note": "实体精灵由设备端感应避障，APP 只下发点位" }
}
```

- **虚拟精灵**：UE 内 `NavMesh` 寻路，`AIController::MoveTo`。
- **实体悬浮精灵**：自带感应模块避障，APP 只下发目标点位；不参与 UE 导航。

---

## 8. 接口速查

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/halls` | 展厅清单 |
| GET | `/api/halls/{slug}` | 分包、展品、游览模式 |
| GET | `/api/halls/{slug}/manifest` | 资源清单（带 ETag，可 304） |
| GET | `/api/halls/{slug}/packages/{quality}/download` | 短时效签名下载链接 |
| GET | `/api/halls/{slug}/packages/{quality}/download/verify` | 校验签名链接 |
| GET | `/api/halls/{slug}/session` | 下发 UE 的会话配置 |
| GET | `/api/halls/{slug}/coordinates` | 虚拟 ↔ 现实坐标映射 |
| GET | `/api/halls/{slug}/spirit-route` | 精灵导览路线（双端分离） |
| GET | `/api/quality/tiers` | 画质分级表 |
| POST | `/api/bridge/sessions` | 建桥会话 |
| GET | `/api/bridge/sessions/{id}` | 会话快照 |
| DELETE | `/api/bridge/sessions/{id}` | 关闭会话 |
| POST | `/api/bridge/sessions/{id}/commands` | APP → UE 指令 |
| GET | `/api/bridge/sessions/{id}/commands` | UE 拉取指令 |
| POST | `/api/bridge/sessions/{id}/events` | UE → APP 事件 |
| GET | `/api/bridge/sessions/{id}/events` | APP 拉取事件 |
| WS | `/api/bridge/ws/{id}` | 实时双向通道（command / event） |
| POST | `/api/admin/halls/{slug}/packages/{quality}` | 发布新资源包（需 Bearer 令牌） |
| GET | `/api/admin/halls/{slug}/packages` | 资源包更新审计历史（需令牌） |

---

## 9. 接入检查清单

- [ ] 主大堂常驻，展厅为独立子关卡（Level Streaming）
- [ ] 三档画质各自独立 `.pak`，安装包只带 low + 主大堂
- [ ] 展厅 `.pak` 按 `package.url` 按需下载，下载后校验 `hash`
- [ ] UE 收到 `set.language / set.mode / set.quality` 均无需重建场景
- [ ] 展品 Actor 的 Tag 等于 `anchorId`，点击回传该 ID
- [ ] 讲解文案从 APP 拉取，UE 内无硬编码中文
- [ ] 低档关闭 Lumen / Nanite，分辨率缩放生效
- [ ] 点位只认 `anchorId`，虚拟与实体两套导航分离


---

## 10. 资源分发与运维（最佳实践）

### 10.1 签名下载链接

清单与详情里只出现**稳定的原始地址**；真正下载前调用：

```
GET /api/halls/{slug}/packages/{quality}/download
```

返回：

```json
{
  "url": "https://cdn.../high.pak?exp=1790000000&sig=xxx",
  "expiresAt": 1790000000,
  "ttl": 300,
  "signature": "xxx",
  "sizeMb": 1820,
  "hash": "sha256:...",
  "ephemeralKey": false
}
```

- 签名算法：`HMAC-SHA256(PACKAGE_SIGNING_KEY, "<url>|<exp>")`，Base64URL
- 默认有效期 `PACKAGE_URL_TTL_SECONDS=300`
- CDN 侧按同样规则校验 `exp` 与 `sig`；过期或篡改即拒绝
- `ephemeralKey: true` 表示服务端未配置 `PACKAGE_SIGNING_KEY`，用了进程内临时密钥（仅开发用）

CDN 校验伪代码：

```
expected = base64url(hmac_sha256(secret, url + "|" + exp))
allow  = now < exp and constant_time_equal(expected, sig)
```

### 10.2 清单缓存（ETag）

```
GET /api/halls/{slug}/manifest
→ 200 + ETag: W/"<sha256 前 32 位>" + Cache-Control: private, max-age=60

GET .../manifest  If-None-Match: W/"..."
→ 304 Not Modified（清单未变，省流量）
```

ETag 由规范化 JSON 计算，包没变就不变；发布新包后自动变化。

### 10.3 OTA 资源更新（不发新版 APP）

```
POST /api/admin/halls/{slug}/packages/{quality}
Authorization: Bearer <ADMIN_TOKEN>
{
  "url": "https://cdn.../medium-v4.pak",
  "sizeMb": 800,
  "hash": "sha256:medium-v4",
  "version": "2026-12-07.1",   // 可省略，自动 +1
  "note": "修复编钟展厅贴图"
}
```

约束：

- **未配置 `ADMIN_TOKEN` 时接口返回 503**，不会以匿名方式开放写权限
- 令牌用 `hmac.compare_digest` 常数时间比较，防计时攻击
- `url` 只接受 `http(s)`，拒绝 `javascript:` / `file:` 等
- 每次更新写入 `hall_package_audit`（谁、何时、从哪个版本到哪个版本）
- 更新后清单 ETag 变化，客户端下次拉取即拿到新包地址

```
GET /api/admin/halls/{slug}/packages?limit=20
Authorization: Bearer <ADMIN_TOKEN>
```

### 10.4 桥会话约束

- 会话默认 TTL `BRIDGE_SESSION_TTL_SECONDS=1800`，无活动自动回收
- 会话总数上限 `BRIDGE_MAX_SESSIONS=500`，超出淘汰最久未活跃
- 下行指令支持 `clientId` 幂等：重试不会重复执行
- 指令/事件队列各上限 200 条，防止异常刷屏撑爆内存

### 10.5 环境变量

| 变量 | 说明 | 必填 |
| --- | --- | --- |
| `ADMIN_TOKEN` | 后台运维令牌；未配置则写接口关闭 | 生产必填 |
| `PACKAGE_SIGNING_KEY` | 资源包签名密钥 | 生产必填 |
| `PACKAGE_URL_TTL_SECONDS` | 签名有效期，默认 300 | 否 |
| `BRIDGE_SESSION_TTL_SECONDS` | 桥会话 TTL，默认 1800 | 否 |
| `BRIDGE_MAX_SESSIONS` | 桥会话上限，默认 500 | 否 |


---

## 11. 内容规模与数据来源

当前内置 **8 个展厅 / 24 个展品点位**，覆盖礼乐青铜、楚式漆艺、汉绣织造、
戏曲声腔、民间乐音、民俗舞蹈、节庆民俗、传统技艺八类：

| 展厅 | 子关卡 | 关联真实名录 |
| --- | --- | --- |
| 礼乐青铜厅 | `Main_Bronze` | 青铜编钟制作技艺（ich-23564） |
| 楚式漆艺厅 | `Main_Lacquer` | 楚式漆器髹饰技艺（ich-14549） |
| 汉绣织造厅 | `Main_Textile` | 汉绣（ich-14180）、西兰卡普、黄梅挑花 |
| 戏曲声腔厅 | `Main_Opera` | 汉剧、楚剧、江汉平原皮影戏 |
| 民间乐音厅 | `Main_Music` | 兴山民歌、宜昌丝竹、武当山宫观道乐 |
| 民俗舞蹈厅 | `Main_Dance` | 土家摆手舞、撒叶儿嗬、高龙 |
| 节庆民俗厅 | `Main_Festival` | 屈原故里端午习俗、武当山庙会、董永传说 |
| 传统技艺厅 | `Main_Craft` | 恩施玉露、赵李桥砖茶、土家吊脚楼 |

每个展品的 `heritageSlug` 都能在 `/api/heritage/{slug}` 查到官方条目，
测试 `test_all_halls_seeded_and_links_valid` 会逐条校验，防止悬空引用。

数据来源（写入 `backend/seed/halls.json` 的 `sources` 字段）：

- 中国非物质文化遗产网·国家级非物质文化遗产代表性项目名录（湖北省，145 项）
- 维基百科：曾侯乙编钟、汉绣、黄梅戏、漆器、西兰卡普（用于展厅简介措辞）

> 说明：展厅简介为基于上述来源的概述性文字，不是官方全文转载；
> 具体文物数据以各馆官方发布为准。

---

## 12. 可观测性与防护

### 12.1 访问日志与请求 ID

每个请求都会：

- 生成或沿用 `X-Request-ID`（客户端可传入用于链路追踪）
- 输出一行结构化 JSON 到 stdout：`ts / requestId / method / path / status / ms`

```
[access] {"ts":"2026-12-06T06:20:11Z","requestId":"c0fde2cad8e54bb5","method":"GET","path":"/api/halls","status":200,"ms":3.4}
```

便于接入 ELK / Loki 等日志系统，也方便按 requestId 串联前后端问题。

### 12.2 写接口限流

- 后台写接口按客户端 IP 做滑动窗口限流
- 默认 `ADMIN_RATE_LIMIT=30` 次 / `ADMIN_RATE_WINDOW_SECONDS=60` 秒
- 超限返回 `429 RATE_LIMITED`
- 单实例内存实现；多实例部署应在网关层做全局限流
