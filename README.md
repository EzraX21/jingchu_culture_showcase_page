# 荆楚非遗 · AI 文化旅游平台

> 让每一次看见，都成为读懂荆楚的开始。

面向荆楚（湖北）非物质文化遗产的多语言 AI 文化旅游平台：145 项官方名录、141 位传承人、12 个文化坐标、
3D 数字展厅、UE5 数字展厅集成、带引用的 AI 讲解、资料/视频知识库问答、行囊收藏与 PWA 离线浏览。

## 功能一览

| 模块 | 说明 |
| --- | --- |
| 标签页 | **云游 / 图鉴 / 问答 / 策展** 四个顶层标签，每类各有一个主打亮点 |
| 大屏演示 | 顶栏「演示」切换；≥1440px 默认开启，放大字号与留白，适合远距离观看 |
| 多语言 | 中 / 英 / 日 / 韩 / 德 五语切换，Web Speech 语音讲解 |
| 荆楚非遗图鉴 | **145 项国家级非遗**，按 10 大门类、批次、申报地区检索；每条附官方来源与核验日期 |
| 传承人档案 | **141 位国家级代表性传承人**，按姓名/项目/地区搜索；每人附官方档案链接，项目详情页联动展示 |
| 运营看板 | 来源完整度、传承人关联率、问答零引用、门类分布与待补项目；只读，数据来自本地 SQLite |
| 文化地图 | **12 个博物馆/传习所/景区坐标**，按城市筛选，支持高德导航深链；坐标明确标注“近似定位” |
| 我的行囊 | 收藏名录项目与文化坐标，本机持久化，可复制清单 / 导出 JSON |
| 3D 数字展厅 | Three.js 程序化建模（青瓷莲瓣纹尊 / 曾侯乙式编钟 / 楚式漆器），拖动旋转、自动旋转、全屏 |
| UE5 数字展厅 | **8 个展厅 / 24 个展品点位**，按需下载资源包、三档画质分级、子关卡流送；APP↔UE 双向桥协议（REST + WebSocket）；签名下载、ETag 清单、OTA 更新与审计；统一坐标与精灵导览（见 `docs/UE-INTEGRATION.md`） |
| 可信问答 | BM25 + 领域同义词检索，统一检索上传资料与 145 项名录；返回来源、置信度与“未收录”拒答 |
| 资料知识库 | Word / Excel / PDF / 网页 / MP4 入库，自动抽取摘要、关键词、分类；已导入 **145 条官方非遗项目页**（中国非物质文化遗产网，28.9 万字 / 547 个检索块） |
| 视频章节 | MP4 自动转写（ASR）、切分章节与知识点 |
| 研究档案 | 结构化资料卡，可导出 JSON |
| 明信片工坊 | 三套东方配色生成 SVG 明信片并下载 |
| 影像复原演示 | 上传图片，滑块对比「复原」效果并导出 |
| 非遗悬浮精灵 | 浮动讲解 widget（音量 / 氛围光 / 唤醒） |
| PWA | 生产构建注册 Service Worker，离线缓存名录/坐标与应用外壳 |

## 四大亮点

| 标签 | 亮点 | 为什么值得来 |
| --- | --- | --- |
| **云游** | **一钟双音声学实验室** | 用 Web Audio 合成曾侯乙编钟的双音：敲鼓部正中是「正鼓音」，敲两侧是「侧鼓音」，两音相隔三度。真实音域 C2–D7、十二律盘、8 件示例钟，可听可看。 |
| **图鉴** | **文化基因图谱** | 「门类 → 项目 → 传承人」三列分层钻取，逐层展开；文字带同色描边光晕，连线从文字背后穿过。关系只来自官方档案。 |
| **问答** | **证据链 + 学术引用导出** | 每个回答可展开证据链：来源条目、原文片段、核验日期；一键导出 APA / BibTeX / RIS，写论文可直接用。 |
| **策展** | **AI 策展人** | 输入时长（60/120/240 分钟）、兴趣门类、城市，生成可执行的观展路线：先看哪件、停多久、讲什么，含导航深链，可导出 JSON。 |

这四项都由真实数据驱动，不依赖大模型额度即可使用。

## 界面设计

界面遵循 **Material Design 3**：

- 设计令牌集中在 `src/styles/tokens.css`（颜色角色 / 字体阶梯 / 形状 / 高度 / 动效），
  以荆楚玉色为种子色，提供深色与浅色两套完整配色。
- `src/styles/legacy.css` 保留布局规则（grid/flex/尺寸），`src/styles/material.css`
  在其上套 Material 视觉层，避免布局回归。
- 组件规范：M3 顶栏、Primary Tabs、Elevated/Filled 卡片、Filled/Tonal/Outlined 按钮、
  Outlined 输入框、Chips、28dp 圆角对话框、Snackbar、FAB。
- **5 套配色**：玉青（默认）/ 楚漆 / 编钟 / 汉绣 / 玄墨，每套都有深色与浅色两版，共 10 种组合。
  顶栏调色盘图标切换，选择写入 `localStorage`；已用脚本审计 10 种组合的正文对比度，均无低于 2.2 的文字。
- 顶栏右侧另有深浅色切换。

### 导航层级

- **一级：左侧导航栏（14 项）**，按 5 组组织：云游 / 图鉴 / 问答 / 策展 / 工具。
  整栏可折叠（244px ↔ 76px，只留图标），分组标题可点击折叠，状态写入 `localStorage`。
  每一项对应一个独立面板，页面只放一块内容，不再把多个模块挤在同一屏。
- 整页 `100vh` 不滚动；面板内部用网格/伸缩布局铺满视口，长列表各自内部滚动。
- 图形类内容（湖北地图、基因图谱、编钟示意）按可用高度等比缩放，保证整幅完整可见。
- **不使用横向标签栏**：分区切换全部交给左侧导航；知识库内部的分区也改为左侧竖向列表。
- **二级：全屏子视图**。明信片工坊、匠人展播、影像复原属于"从面板里再打开的编辑器"，用带统一关闭按钮的全屏二级视图承载。
- **弹窗用于详情**：名录条目、传承人、展厅详情的查看都在居中对话框里完成（28dp 圆角 + 遮罩 + 固定关闭按钮）。
  知识库、运营看板、研究档案、行囊、UE 展厅、声学实验室已提升为一级导航项，直接占满内容区。
- **弹窗只保留确认类**：删除确认、清空确认等短交互。不再用居中小弹窗承载列表、看板或编辑器。

## 技术栈

- **前端**：React 19 + TypeScript + Vite 6 + Three.js + lucide-react
- **后端**：Python 3 + FastAPI + uvicorn
- **数据库**：SQLite（WAL），数据目录 `data/`（自动创建）
- **检索**：BM25 + 中文 bigram + 领域同义词；不依赖向量库即可运行
- **可选外部服务**：OpenAI 兼容 LLM 接口（智能体抽取 / 生成式问答）、ASR 语音转写
- **PWA**：manifest + Service Worker（仅生产构建注册）
- **媒体处理**：ffmpeg / ffprobe（优先系统安装，回退 `node_modules` 内的预装二进制）

## 目录结构

```
├── index.html            # 入口
├── src/                  # 前端
│   ├── App.tsx           # 主页面与弹窗（研究档案 / 匠人展播 / 明信片等）
│   ├── data.ts           # 文物数据、五语文案、本地知识库
│   ├── hubeiGeo.ts       # 湖北市级边界 SVG（DataV GeoAtlas 简化）
│   ├── api.ts            # 后端 API 客户端（类型化）
│   ├── styles.css
│   ├── hooks/
│   │   └── useFavorites.ts  # 行囊 localStorage
│   └── components/
│       ├── Chat.tsx      # AI 向导聊天（来源链接 + 置信度）
│       ├── HeritageExplorer.tsx # 145 项名录、筛选、详情、朗读
│       ├── InheritorExplorer.tsx # 141 位传承人档案
│       ├── OpsDashboard.tsx     # 内容运营看板
│       ├── CultureMap.tsx # 文化坐标地图 + 高德深链
│       ├── ExhibitionHalls.tsx # UE 数字展厅（按需下载 / 画质 / 桥接视口）
│       ├── TravelPouch.tsx # 行囊清单
│       ├── Museum3D.tsx  # Three.js 3D 展厅
│       ├── Restore.tsx   # 影像复原演示
│       └── Spirit.tsx    # 非遗悬浮精灵
├── backend/              # Python 后端
│   ├── main.py           # FastAPI 路由与自定义文档页
│   ├── config.py         # .env 与路径配置
│   ├── db.py             # SQLite 数据访问
│   ├── parsers.py        # Word / Excel / PDF / 网页解析
│   ├── agent.py          # 资料富化队列 + 问答
│   ├── video.py          # 视频转写与章节切分
│   ├── heritage.py       # 名录种子、查询、检索文档
│   ├── halls.py          # UE 展厅清单、分包、坐标、游览模式、桥协议
│   ├── bridge.py         # APP↔UE 桥会话（指令/事件中转）
│   ├── retrieval.py      # BM25 + 同义词 + 引用
│   ├── analytics.py      # 内容健康度 / 问答 / 缺口统计
│   ├── eval_retrieval.py # 25 条检索评测
│   ├── seed/             # 145 项名录 + 141 位传承人 + 12 个文化坐标
│   ├── llm.py            # OpenAI 兼容客户端
│   ├── serve_web.py      # 无 Node 环境时托管 dist/ 并代理 /api
│   └── requirements.txt
├── public/assets/        # 静态图片
├── data/                 # 运行时数据（git 忽略）
└── dist/                 # 构建产物（git 忽略）
```

## 快速开始

### 1. 前端

```bash
npm install
npm run dev        # http://localhost:5173（/api 自动代理到 :8000）
```

### 2. 后端

```bash
pip install -r backend/requirements.txt
npm run server     # 即 python -m uvicorn backend.main:app --port 8000
```

接口文档：`http://localhost:8000/docs`

### 3. 构建

```bash
npm run build      # tsc 类型检查 + vite build → dist/
```

无 Node 环境时可用 `python backend/serve_web.py` 直接托管 `dist/`（端口 5173，/api 代理到 :8000）。

## 测试

后端带四组测试，均为隔离运行、跑完不残留数据：

- **接口契约测试**（`backend/test_contract.py`）：钉死 `src/api.ts` 声明的每个端点响应结构，
  保证后端改动不会删字段、改名或改类型而破坏前端调用。
- **名录/传承人/地图/问答测试**（`backend/test_heritage.py`）：145 项名录、141 位传承人、12 个坐标、
  名录引用、地图引用、看板统计与离题拒答。
- **视频处理测试**（`backend/test_video_pipeline.py`）：覆盖字幕解析、分块、分章等纯函数，
  并用内置 ffmpeg 生成带字幕的 MP4 跑通 `process_video` 全链路（probe → 抽字幕 → 分块 →
  分章 → 入库），校验视频资料的章节接口契约。
- **UE 状态测试**（`backend/test_unreal.py`）：覆盖虚幻引擎接入的配置/探测/回退。

```bash
pip install -r backend/requirements-dev.txt
.venv/bin/python -m pytest backend/ -v          # 全部（45 个）
.venv/bin/python -m pytest backend/test_contract.py -v   # 仅契约
.venv/bin/python -m pytest backend/test_heritage.py -v   # 名录/地图/问答
.venv/bin/python -m pytest backend/test_video_pipeline.py -v  # 仅视频

# 检索层评测（不调用大模型）
.venv/bin/python -m backend.eval_retrieval
```

## 配置

复制 `.env.example` 为 `.env` 并按需填写：

| 变量 | 说明 |
| --- | --- |
| `PORT` | 后端端口，默认 `8000` |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | OpenAI 兼容接口（DeepSeek / 通义 / Kimi / Ollama 等）。未配置时资料富化与问答自动回退本地算法 |
| `ASR_BASE_URL` / `ASR_API_KEY` / `ASR_MODEL` | 语音转写（如硅基流动 SenseVoice、Groq whisper）。未配置时视频走内置字幕轨抽取 |
| `UE_STREAM_URL` / `UE_STREAM_NAME` / `UE_APP_PATH` / `UE_API_KEY` | 虚幻引擎渲染接入。UE 通过 Pixel Streaming 以服务形式运行，后端探测存活并向前端提供接入信息，前端据此把 3D 展示切换为虚幻引擎渲染。未配置或不可达时回退原有渲染 |
| `UPLOAD_MAX_MB` / `VIDEO_MAX_MB` | 上传大小上限 |
| `ADMIN_TOKEN` | 后台运维令牌；未配置时资源包更新接口返回 503 |
| `ADMIN_RATE_LIMIT` / `ADMIN_RATE_WINDOW_SECONDS` | 写接口限流（默认 30 次 / 60 秒） |
| `PACKAGE_SIGNING_KEY` | 资源包签名密钥（HMAC-SHA256）；未配置时用进程内临时密钥（仅开发） |
| `PACKAGE_URL_TTL_SECONDS` | 签名下载链接有效期，默认 300 秒 |
| `BRIDGE_SESSION_TTL_SECONDS` / `BRIDGE_MAX_SESSIONS` | 桥会话 TTL 与并发上限 |

## 项目状态

- **已实现**：8 个展厅 / 24 个展品点位、分包与签名下载、ETag 清单、OTA 更新与审计、桥协议（REST + WebSocket）、统一坐标、精灵导览、145 条官方资料入库。
- **未完成**：真实 CDN 对接、UE5 工程本体、真实 `.pak` 资源包、ASR 配置、移动端原生壳、多用户鉴权。
- 完整清单与验收标准见 [`docs/UNFINISHED.md`](docs/UNFINISHED.md)。
- 各阶段交付、功能完成度与质量数据见 [`docs/DEVELOPMENT-PROGRESS.md`](docs/DEVELOPMENT-PROGRESS.md)。

### 导入官方资料

知识库数据存放在 `data/`（不入库）。新环境可一键重建：

```bash
python scripts/import-official.py --base http://127.0.0.1:8000/api
```

按原始 URL 去重，可重复执行；导入后后端会异步抽取摘要与关键词。

## 主要 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查（数据库 / LLM / ASR / UE / 队列 / 统计） |
| GET | `/api/stats` | 资料 + 名录 + 坐标统计 |
| GET | `/api/heritage` | 非遗名录（q / category / region / batch / level / limit / offset） |
| GET | `/api/heritage/{slug}` | 非遗项目详情（含官方来源与核验日期） |
| GET | `/api/inheritors` | 代表性传承人（q / category / heritage / city） |
| GET | `/api/inheritors/{slug}` | 传承人详情（含官方档案链接） |
| GET | `/api/analytics/summary` | 内容完整度、问答质量、门类分布与内容缺口（只读） |
| GET | `/api/sites` | 文化坐标（city / type） |
| POST | `/api/materials` | 上传资料（multipart `files`） |
| POST | `/api/materials/url` | 网页 URL 入库 |
| GET | `/api/unreal/stream` | 获取虚幻引擎渲染接入信息（前端据此切换 3D 渲染） |
| GET | `/api/unreal/status` | 虚幻引擎渲染接入状态与服务探测 |
| GET | `/api/materials` | 资料列表（q / type / limit / offset） |
| GET | `/api/materials/{id}` | 资料详情（`?chunks=1` 带分块） |
| POST | `/api/materials/{id}/enrich` | 手动触发富化 |
| DELETE | `/api/materials/{id}` | 删除资料 |
| GET | `/api/materials/{id}/chapters` | 视频章节 |
| GET | `/api/chapters` | 章节归档（category / materialId） |
| POST | `/api/ask` | 基于已入库资料 + 名录 + 坐标的问答（带引用、置信度与拒答） |
| GET | `/api/ask/history` | 最近问答记录 |
| GET | `/api/acoustics/bells` | 曾侯乙编钟声学数据（一钟双音实验室） |
| GET | `/api/graph` | 文化基因图谱（项目/传承人/门类/地域） |
| POST | `/api/curator/plan` | AI 策展：按时长/兴趣/城市生成路线 |
| GET | `/api/heritage/{slug}/citation` | 导出学术引用（apa/chicago/bibtex/ris） |
| GET | `/api/halls` | UE 展厅清单（按需下载） |
| GET | `/api/halls/{slug}` | 展厅详情：分包、展品、游览模式 |
| GET | `/api/halls/{slug}/manifest` | 资源清单（ETag，支持 304） |
| GET | `/api/halls/{slug}/session` | 下发 UE 的会话配置（选包 + 模式 + 锚点） |
| GET | `/api/halls/{slug}/packages/{quality}/download` | 短时效签名下载链接 |
| GET | `/api/halls/{slug}/coordinates` | 虚拟 ↔ 现实坐标映射 |
| GET | `/api/halls/{slug}/spirit-route` | 精灵导览路线（虚拟/实体分离） |
| GET | `/api/quality/tiers` | 画质分级表（Lumen/Nanite/帧率） |
| POST | `/api/bridge/sessions` | 建 APP↔UE 桥会话 |
| GET | `/api/bridge/sessions/{id}` | 桥会话快照（含 TTL） |
| DELETE | `/api/bridge/sessions/{id}` | 关闭桥会话 |
| POST | `/api/bridge/sessions/{id}/commands` | APP → UE 指令（支持 clientId 幂等） |
| GET | `/api/bridge/sessions/{id}/commands` | UE 拉取指令 |
| POST | `/api/bridge/sessions/{id}/events` | UE → APP 事件（补齐 APP 侧文案） |
| GET | `/api/bridge/sessions/{id}/events` | APP 拉取事件 |
| WS | `/api/bridge/ws/{id}` | 实时双向通道 |
| POST | `/api/admin/halls/{slug}/packages/{quality}` | 发布资源包（需 `ADMIN_TOKEN`） |
| GET | `/api/admin/halls/{slug}/packages` | 资源包更新审计（需 `ADMIN_TOKEN`） |


## 路线图与对标

- 功能缺口、需求判断与优先级：[docs/FEATURE-BACKLOG.md](docs/FEATURE-BACKLOG.md)
- 14 个 GitHub 同类项目对标（2026-12-02 数据快照）：[docs/github-benchmark-report.md](docs/github-benchmark-report.md)

## 数据来源与边界

- **名录**：中国非物质文化遗产网湖北省国家级名录 145 项，抓取日期 2026-12-03；每条保留
  `sourceUrl`，简介为官方文本摘录。详见 `backend/seed/README.md`。
- **传承人**：同源国家级代表性传承人 141 位，含姓名、性别、民族、出生年、项目、地区、生平摘录与官方档案链接。
- **文化坐标**：12 个博物馆/传习所/景区，坐标为城市/景区级近似定位，界面与导出行均提示“导航前请核实”。
- **不包含**：传承人全量数据、实时门票/营业信息、用户账号、支付/票务。这些在
  `docs/FEATURE-BACKLOG.md` 中列为 P0/P1/P2，而不是假装已经支持。
- **AI 边界**：未配置 LLM 时返回检索摘录；配置后仍要求“严格依据资料 + 标注引用”。低置信度或离题问题会拒答。
