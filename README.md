# 荆楚非遗 · AI 文化旅游平台

> 让每一次看见，都成为读懂荆楚的开始。

面向荆楚（湖北）非物质文化遗产的多语言 AI 文化旅游展示站点：3D 数字展厅、AI 讲解、
资料/视频知识库问答、明信片创作等互动体验。

## 功能一览

| 模块 | 说明 |
| --- | --- |
| 多语言 | 中 / 英 / 日 / 韩 / 德 五语切换，Web Speech 语音讲解 |
| 3D 数字展厅 | Three.js 程序化建模（青瓷莲瓣纹尊 / 曾侯乙式编钟 / 楚式漆器），拖动旋转、自动旋转、全屏 |
| AI 向导 | 页面内聊天问答（当前为前端本地知识库，可接入后端 RAG） |
| 资料知识库 | Word / Excel / PDF / 网页 / MP4 入库，自动抽取摘要、关键词、分类 |
| 视频章节 | MP4 自动转写（ASR）、切分章节与知识点 |
| 研究档案 | 结构化资料卡，可导出 JSON |
| 明信片工坊 | 三套东方配色生成 SVG 明信片并下载 |
| 影像复原演示 | 上传图片，滑块对比「复原」效果并导出 |
| 非遗悬浮精灵 | 浮动讲解 widget（音量 / 氛围光 / 唤醒） |

## 技术栈

- **前端**：React 19 + TypeScript + Vite 6 + Three.js + lucide-react
- **后端**：Python 3 + FastAPI + uvicorn
- **数据库**：SQLite（WAL），数据目录 `data/`（自动创建）
- **可选外部服务**：OpenAI 兼容 LLM 接口（智能体抽取 / 生成式问答）、ASR 语音转写
- **媒体处理**：ffmpeg / ffprobe（优先系统安装，回退 `node_modules` 内的预装二进制）

## 目录结构

```
├── index.html            # 入口
├── src/                  # 前端
│   ├── App.tsx           # 主页面与弹窗（研究档案 / 匠人展播 / 明信片等）
│   ├── data.ts           # 文物数据、五语文案、本地知识库
│   ├── api.ts            # 后端 API 客户端（类型化）
│   ├── styles.css
│   └── components/
│       ├── Chat.tsx      # AI 向导聊天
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
│   ├── retrieval.py      # 本地检索（无 LLM 回退）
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

后端带两组测试，均为隔离运行、跑完不残留数据：

- **接口契约测试**（`backend/test_contract.py`）：钉死 `src/api.ts` 声明的每个端点响应结构，
  保证后端改动不会删字段、改名或改类型而破坏前端调用。
- **视频处理测试**（`backend/test_video_pipeline.py`）：覆盖字幕解析、分块、分章等纯函数，
  并用内置 ffmpeg 生成带字幕的 MP4 跑通 `process_video` 全链路（probe → 抽字幕 → 分块 →
  分章 → 入库），校验视频资料的章节接口契约。

```bash
pip install -r backend/requirements-dev.txt
.venv/bin/python -m pytest backend/ -v          # 全部
.venv/bin/python -m pytest backend/test_contract.py -v   # 仅契约
.venv/bin/python -m pytest backend/test_video_pipeline.py -v  # 仅视频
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

## 主要 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查（数据库 / LLM / ASR / UE / 队列 / 统计） |
| GET | `/api/stats` | 资料统计 |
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
| POST | `/api/ask` | 基于已入库资料的问答（带引用） |
| GET | `/api/ask/history` | 最近问答记录 |
