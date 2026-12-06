# 未完成项清单

> 更新时间：2026-12-06
> 原则：已交付的写「已实现」，没做的写「未完成」，并说明卡在哪、怎么补、怎么验收。
> 不把「占位」写成「完成」。

---

## 一、资源分发：真实 CDN 未对接

**状态：未完成（代码结构已就绪，只差替换实现）**

### 现状
- `backend/seed/halls.json` 里每个资源包的 `url` 是示例地址：
  `https://cdn.example.com/ue/halls/hall-bronze/high.pak`
  `example.com` 是保留域名，**永远不存在**。
- 前端点「下载」看到的进度条，是按 `sizeMb` **模拟**的，并没有真的拉取文件。
- 签名用的是自定义规则：`HMAC-SHA256(密钥, "<url>|<exp>")` → `?exp=&sig=`。
  真实 CDN 不认识这个规则。

### 影响
- 无法真正下载资源包。
- 无法验证断点续传、大文件分片、CDN 缓存命中率。

### 怎么完成
两条路线，任选其一：

**路线 A（推荐）让 CDN 签**
1. 把 `.pak` 上传到对象存储（阿里云 OSS / 腾讯 COS / Cloudflare R2 / 七牛）。
2. 把 `backend/halls.py:482 _sign()` 与 `488 sign_package()` 改成调用该 CDN 的
   预签名 SDK。
3. `507 verify_signature()` 与 `/download/verify` 路由可以删除（CDN 自己校验）。
4. 更新 `backend/seed/halls.json` 里所有 `packages[].url` 为真实地址。

**路线 B 让 CDN 认我们的规则**
1. 在 CDN 控制台配置回源鉴权，或写边缘函数按 `exp + sig` 校验。
2. 后端代码零改动，`verify` 继续可用。

**路线 C（最简，先跑通）**
把 `.pak` 放到任意静态服务器（nginx），`url` 指向它，暂时不签名。
功能可跑通，但没有防盗链。

### 验收标准
- [ ] 页面点下载能真实拿到文件，字节数与 `sizeMb` 一致
- [ ] 文件 sha256 与清单里的 `hash` 一致
- [ ] 过期链接返回 403
- [ ] 生产环境配置了 `PACKAGE_SIGNING_KEY`（当前默认是进程内临时密钥，重启即失效）

---

## 二、UE5 工程本体：未实现

**状态：未完成（本仓库只交付 APP 侧 + 接入规范）**

### 现状
- 仓库里没有任何 `.uproject` / C++ / Blueprint / `.pak` 产物。
- 交付的是：资源清单、桥协议、画质分级、坐标体系、`docs/UE-INTEGRATION.md` 接入规范。

### 影响
- 无法端到端验证 Level Streaming、Lumen/Nanite 画质切换、Pixel Streaming 播放。

### 怎么完成
1. 在 UE 5.x 里建持久主大堂 `Main_Lobby`。
2. 每个展厅建独立子关卡 `Main_Bronze` 等，按 `levelName` 命名。
3. 用 `PrimaryAssetLabel` / `AssetManager` 把每个子关卡打独立 Chunk。
4. 实现桥客户端：轮询或 WebSocket 接 `/api/bridge/ws/{id}`。
5. 展品 Actor 的 Tag 设为 `anchorId`，点击回传 `exhibit.clicked`。
6. 接 Pixel Streaming 播放器（前端需引入 `@epicgames-ps/lib-pixelstreamingfrontend-ue5.x`）。

### 验收标准
- [ ] 只安装 low 包 + 主大堂时能启动
- [ ] 进入展厅时才下载并加载对应子关卡
- [ ] 切换 `set.mode` 不重建场景
- [ ] 低档关闭 Lumen/Nanite，帧率达标

---

## 三、生成式 AI 问答：当前不可用（余额不足）

**状态：代码已完成，服务不可用**

### 现状
- 接入的是 DeepSeek `deepseek-chat`，配置在 `.env`（不入库）。
- 实测返回 **HTTP 402 Insufficient Balance**，因此 `/api/ask` 全部回退 `mode=local`。
- 资料抽取同理：`enrich_mode` 回退为 `local`（本地摘要/关键词算法）。

### 影响
- 问答是「检索摘录」而非「生成式回答」。
- 摘要/关键词由本地算法生成，质量低于模型。

### 怎么完成
1. 给 DeepSeek 账户充值，或
2. 换一家 OpenAI 兼容服务：改 `.env` 的 `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL`，
   或直接跑 `./scripts/setup-ai.sh`。
3. 重启后端，`/api/health` 的 `llm.configured` 应为 `true`。

### 验收标准
- [ ] `/api/ask` 返回 `mode: "agent"`
- [ ] 回答带 `[1][2]` 引用且基于资料
- [ ] 新上传资料的 `enrich_mode` 为 `agent`

---

## 四、语音识别（ASR）：未配置

**状态：未完成**

### 现状
- `ASR_BASE_URL` / `ASR_API_KEY` 为空，`ASR_CONFIGURED = false`。
- 上传 MP4 时若视频无字幕轨，会因无法转写而失败或跳过章节。

### 怎么完成
在 `.env` 配置任一 OpenAI 兼容的 `/audio/transcriptions` 服务，例如：
```
ASR_BASE_URL=https://api.siliconflow.cn/v1
ASR_API_KEY=sk-xxx
ASR_MODEL=FunAudioLLM/SenseVoiceSmall
```

### 验收标准
- [ ] 上传无字幕 MP4 能自动转写并切分章节
- [ ] `/api/health` 的 `asr.configured` 为 `true`

---

## 五、移动端原生壳：未实现

**状态：未完成**

### 现状
- 交付的是 Web 应用（React + Vite），可 PWA 安装，但没有 Android/iOS 原生壳。
- 原需求里的「APP 下发配置给 UE」在 Web 端等价为「浏览器 → 后端 → UE」。

### 怎么完成
用 Capacitor / React Native WebView 套壳，或原生工程接同一套 API。
桥协议与坐标体系可直接复用，不需要改后端。

### 验收标准
- [ ] 原生壳内能建立桥会话并接收 UE 事件
- [ ] 离线时能看已下载的展厅清单

---

## 六、资源包内容：未制作

**状态：未完成**

### 现状
- 8 个展厅的分包大小（1820/760/240 MB 等）是**估算值**，用于演示清单结构。
- 没有真实 `.pak` 文件。

### 怎么完成
在 UE 里按画质档位烘焙、打包，产出 `.pak` 后替换清单里的 `url` / `sizeMb` / `hash`。

### 验收标准
- [ ] 清单里的 `sizeMb` 与真实文件一致
- [ ] `hash` 与文件校验值一致

---

## 七、鉴权体系：仅单一管理员令牌

**状态：部分完成**

### 现状
- 后台写接口用 `ADMIN_TOKEN` 单一 Bearer 令牌 + 常数时间比较 + 限流。
- 没有多用户、角色、审计到人。

### 影响
- 无法区分「谁」做的变更（审计里 `actor` 恒为 `admin`）。

### 怎么完成
接 OAuth2 / JWT，或对接现有 SSO；`hall_package_audit.actor` 记录真实用户。

### 验收标准
- [ ] 不同用户操作可区分
- [ ] 令牌可轮换、可吊销

---

## 八、多实例部署：内存态限制

**状态：未完成**

### 现状
- 桥会话、限流计数都存在**进程内存**里。
- 多实例部署时会话不共享、限流不全局。

### 怎么完成
- 桥会话 → Redis（带 TTL）
- 限流 → Redis 滑动窗口或网关层
- 资源包清单 → 已经是 SQLite，可平滑迁 PostgreSQL

### 验收标准
- [ ] 两个实例之间会话可见
- [ ] 限流在全局生效

---

## 九、官方资料导入：数据在本地，未入库版本控制

**状态：已完成导入，但数据不可复现**

### 现状
- 已导入 **145 条**官方项目页（中国非物质文化遗产网），共 28.9 万字 / 547 个检索块。
- 数据存在 `data/heritage.db`，该目录被 `.gitignore` 忽略，**不会随仓库分发**。

### 影响
- 新环境 clone 后知识库是空的，需要重新导入。

### 怎么完成
已提供可复现脚本：
```bash
python scripts/import-official.py --base http://127.0.0.1:8000/api
```
按 `source_name` 去重，可重复执行。

### 验收标准
- [x] 脚本可重复执行不产生副本
- [ ] 新环境执行一次后 `/api/stats` 的 `materials` 为 145

---

## 十、其他已知小问题

| 问题 | 影响 | 建议 |
| --- | --- | --- |
| 检索对同类别项目区分度一般 | 问「汉剧」可能召回「襄阳花鼓戏」 | 引入向量检索或 rerank |
| 展厅简介为概述性文字 | 非官方全文转载 | 如需逐字引用，改为抓取官方原文并标注 |
| 前端下载进度为模拟 | 不是真实字节进度 | 接真实 CDN 后改为 `fetch` + `ReadableStream` |
| 无端到端 UE 联调 | 协议未在真机验证 | 需 UE 工程配合 |

---

## 汇总

| 项 | 状态 |
| --- | --- |
| 8 个工程问题的架构与 APP 侧实现 | 已完成 |
| 资源清单 / 分包 / 版本 / 审计 | 已完成 |
| 签名下载 / ETag / OTA / 限流 / 日志 | 已完成（算法为自定义，未接真 CDN） |
| 8 展厅 / 24 展品 / 关联官方名录 | 已完成 |
| 145 条官方资料入库 | 已完成（数据不入库，脚本可复现） |
| **真实 CDN 对接** | **未完成** |
| **UE5 工程本体** | **未完成** |
| **生成式问答（402 余额不足）** | **不可用** |
| **ASR 语音转写** | **未配置** |
| **移动端原生壳** | **未实现** |
| **真实 .pak 资源包** | **未制作** |
| **多用户鉴权 / 多实例** | **未完成** |
