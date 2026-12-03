# 荆楚非遗 AI 文化旅游平台 · GitHub 同类项目调研与对标报告

> 对标对象：本地 `jingchu_culture_showcase_page`（React 19 + FastAPI + SQLite 的可演示原型）  
> 数据快照：**2026-12-02 22:25–22:55（UTC+8）**  
> 检索规模：32 组关键词，29 组成功返回，去重 **867** 个仓库  
> 人工核验：**29** 个仓库元数据，核心与可疑样本逐个读 README/文件树；最终 **14** 个对标样本、12 个观察样本、3 个排除样本  
> 数据来源：GitHub REST API（stars / forks / commits / contributors / releases）+ 仓库 README 与文件树  
> 原则：**只把 API 指标当事实；功能与性能数字只要来自 README，就标注“自述”；没有逐个部署运行。**

---

## 0. 先看结论

1. **没有找到与“荆楚非遗 + AI + 文旅”完全同构、且足够成熟的 GitHub 项目。** 最接近的省域样本是[陕西非遗智能旅游平台](https://github.com/Elaine-one/shaanxi-heritage-ai-platform)：15★、79 次提交、2 位贡献者，2026-08 后没有新提交；非遗业务系统 [ich-platform](https://github.com/starry0616/ich-platform) 只有 2★，但数据说明和测试反而是最扎实的。
2. **可借鉴的有三条路线**：省域“非遗 + AI + 旅游规划”（陕西）、非遗业务闭环（ich-platform / WeTravel）、AI 行程智能体（TripStar / 智旅云图 / ai-tourism）。三条路线解决的是不同问题，不应混成一个“大而全”的产品。
3. **星标极度长尾**：14 个样本合计 4,037★，TripStar 一家 2,618★，占 65%；样本中位数只有 **37.5★**。星标衡量的是传播，不是完成度。
4. **维护和生产可用性偏弱**：14 个样本中只有 **6 个**近 90 天有提交；明确宽松许可（MIT / BSD）只有 **3 个**；6 个没有 LICENSE；另有 1 个 Apache-2.0 被 GitHub 误判为 NOASSERTION，1 个 GPL-3.0 与 README 声明冲突。
5. **我方真实家底要看清**：3 件数字研究样本、5 语、Three.js 程序化 3D、FastAPI + SQLite、bigram 检索（不是向量 RAG）、3 组 pytest；没有官方名录全量数据、账号、地图 POI、预约交易、完整运营后台。当前是“可演示原型”，不是“运营平台”。
6. **建议定位**：不做“全能行程规划”，做**“可信的荆楚非遗知识入口 + 沉浸式讲解层”**。P0 补官方名录与来源字段、向量 RAG + 引用 + 评测、地图 POI；P1 补账号/收藏/后台/音频离线；P2 再考虑行程智能体、数字人和交易。

---

## 1. 调研方法与口径

### 1.1 怎么找的

- **关键词四类**：非遗/文化遗产（非遗、非物质文化遗产、非遗平台、非遗数字化、非遗小程序、非遗 AI、文化遗产 AI、intangible cultural heritage、heritage tourism 等）；文旅/旅游（文旅、智慧旅游、旅游推荐、AI 导游、AI tour guide、scenic spot）；博物馆/3D（数字博物馆、虚拟博物馆、博物馆导览、virtual museum、museum AI guide）；荆楚/湖北（荆楚、楚文化、湖北 非遗、汉绣、编钟、漆器 非遗）。
- **32 组关键词，29 组成功返回**（3 组因网络/接口中断未拿到完整结果），按 stars 降序取前 30–50 个，去重 **867** 个仓库。
- **初筛**：名称、描述、topics 至少一个命中相关词；剔除书籍、政治、操作系统、游戏等噪声；保留有代码、有 README、主题相关的仓库。
- **深核**：对 29 个仓库拉取 stars / forks / open issues / created_at / pushed_at / license / language / size；对 14 个核心样本和 3 个可疑样本读 README、文件树、测试目录、release 和演示站。
- **最终样本**：14 个对标 + 12 个观察 + 3 个排除。

### 1.2 指标定义

| 指标 | 口径 |
|---|---|
| ★ / fork | 2026-12-02 GitHub API 快照，非实时 |
| 最近提交 | 默认分支最新 commit 日期，不是 `pushed_at` |
| 近 90 天提交 | `since=2026-09-03`，按默认分支提交数计 |
| 贡献者 | GitHub contributors 计数（含匿名） |
| License | GitHub 识别结果；与 README/LICENSE 文件冲突时单独说明 |
| 规模 | 仓库大小（KB），含图片/模型/依赖，不等于代码量 |
| 工程化 | 综合测试、CI、release、监控、文档的判断，非单一指标 |

### 1.3 局限

- 没有逐个部署运行；功能判断来自 README + 文件树，性能数字来自作者自述，未独立复现。
- 中文搜索存在模糊匹配噪声，867 个去重结果并不都相关；已人工剔除。
- 只查 GitHub，不含 Gitee / GitLab / 闭源产品。
- 星标、提交、贡献者都会变化；引用本报告时请注明快照日期。

---

## 2. 总览：14 个样本的基本盘

| # | 项目 | 赛道 | 技术栈 | ★ | fork | 最近提交 | 90d 提交 | 贡献者 | License |
|---|---|---:|---|---:|---:|---|---:|---:|---|
| 1 | [陕西非遗智能旅游平台](https://github.com/Elaine-one/shaanxi-heritage-ai-platform) | 省域非遗 + AI 旅游 | Django + FastAPI + LangGraph + MySQL/Redis/Neo4j/Chroma | 15 | 3 | 2026-08-08 | 0 | 2 | GPL-3.0（README 冲突） |
| 2 | [ich-platform](https://github.com/starry0616/ich-platform) | 非遗业务系统 | Spring Boot 3 + Vue 3 + MySQL/H2 | 2 | 0 | 2026-10-21 | 10 | 1 | 无 |
| 3 | [湖湘非遗数字平台](https://github.com/JasonRainbow/culture_heritage) | 区域非遗 3D/AR | SpringBoot + Vue + A-Frame | 26 | 1 | 2023-11-03 | 0 | 6 | MIT |
| 4 | [彝漆器数字平台](https://github.com/zyd123-cmd/Zhiyun-Yi-Lacquer) | 单品类非遗小程序 | uniapp + 微信小程序 + 3D | 18 | 2 | 2026-04-17 | 0 | 1 | 无 |
| 5 | [遗韵 heritage.skill](https://github.com/Rhi637/heritage.skill) | 3D 非遗 + AI 角色 | React 18 + Three.js + GLM-4-Flash | 4 | 0 | 2026-05-22 | 0 | 2 | GPL-3.0 |
| 6 | [Museum-AI](https://github.com/Tswoen/Museum-AI) | 博物馆知识库 | FastAPI + LangGraph + Chroma/Neo4j + CN-CLIP | 25 | 10 | 2026-03-02 | 0 | 3 | 无（README 标 MIT） |
| 7 | [MuseHub](https://github.com/xiangsir4088/muse-hub) | 3D 数字展厅 | React + Three.js + Express | 7 | 0 | 2026-10-10 | 101 | 1 | MIT |
| 8 | [SmartCompanion 导览](https://github.com/smartcompanion-app/audioguide-app) | 语音导览 PWA | Stencil + Ionic | 49 | 7 | 2026-11-24 | 23 | 2 | BSD-2-Clause |
| 9 | [TripStar 旅途星辰](https://github.com/1sdv/TripStar) | AI 文旅多智能体 | Vue 3 + FastAPI + HelloAgents | 2,618 | 311 | 2026-10-22 | 27 | 9 | GPL-2.0 |
| 10 | [智旅云图](https://github.com/tutu-zzz/zhilv-yuntu) | RAG 旅行规划 | FastAPI + LangChain + Chroma + AMap | 377 | 68 | 2026-07-26 | 0 | 1 | 无 |
| 11 | [ai-tourism](https://github.com/1937983507/ai-tourism) | Java AI 旅游助手 | Spring Boot + LangChain4j + MCP | 136 | 16 | 2026-03-09 | 0 | 1 | 无 |
| 12 | [WeTravel](https://github.com/nanbouking/WeTravel) | 景区门户小程序 | 微信小程序 + 腾讯云开发 | 383 | 69 | 2024-12-28 | 0 | 3 | 无 |
| 13 | [travel-website](https://github.com/888newstep/travel-website) | 智慧旅游工程 | Spring Cloud + React 19 + MySQL/Redis/RabbitMQ | 81 | 0 | 2026-11-28 | 59 | 2 | Apache-2.0 |
| 14 | [Arches](https://github.com/archesproject/arches) | 文化遗产数据平台 | Django + PostGIS + Elasticsearch | 296 | 173 | 2026-12-01 | 413 | 101 | AGPL-3.0 |

**读表三个信号：**

- **长尾**：4,037★ 里 TripStar 占 65%；去掉它，其余 13 个合计 1,419★，中位数只有 26★。
- **活跃度分层**：近 90 天有提交的只有 TripStar、ich-platform、MuseHub、audioguide、travel-website、Arches 六个；陕西、智旅云图、Museum-AI、ai-tourism 都已停更 4–9 个月。
- **许可风险**：明确可复用的只有 MIT / BSD 三个（湖湘、MuseHub、audioguide）；GPL/AGPL 四个；无许可 6 个；另 1 个 Apache-2.0 因格式被 GitHub 识别为 NOASSERTION（travel-website）；陕西平台另存在 GPL-3.0 与 README 声明冲突。

---

## 3. 能力矩阵

> 判断依据：README + 文件树 + 是否有对应代码/页面/接口。`●` 强，`◐` 部分或仅提及，`○` 未见。

| 项目 | 非遗内容 | 3D/沉浸 | AI 问答 | RAG/KG | 多语言 | 语音/导览 | 地图/POI | 预约/交易 | 工程化 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 陕西非遗平台 | ● | ○ | ● | ● | ○ | ○ | ● | ○ | ◐ |
| ich-platform | ● | ○ | ◐ | ○ | ○ | ○ | ○ | ● | ● |
| 湖湘非遗 | ● | ● | ○ | ○ | ○ | ○ | ◐ | ● | ◐ |
| 彝漆器 | ● | ● | ◐ | ○ | ○ | ○ | ○ | ○ | ○ |
| 遗韵 heritage.skill | ● | ● | ● | ○ | ○ | ○ | ○ | ○ | ◐ |
| Museum-AI | ◐ | ○ | ● | ● | ○ | ○ | ○ | ○ | ◐ |
| MuseHub | ◐ | ● | ○ | ○ | ● | ◐ | ○ | ○ | ● |
| audioguide | ◐ | ○ | ○ | ○ | ● | ● | ○ | ○ | ● |
| TripStar | ○ | ○ | ● | ◐ | ● | ○ | ● | ○ | ● |
| 智旅云图 | ○ | ○ | ● | ● | ○ | ○ | ● | ○ | ◐ |
| ai-tourism | ○ | ○ | ● | ○ | ○ | ○ | ● | ○ | ● |
| WeTravel | ○ | ○ | ○ | ○ | ○ | ◐ | ● | ● | ◐ |
| travel-website | ○ | ○ | ◐ | ○ | ○ | ○ | ● | ○ | ● |
| Arches | ◐ | ○ | ○ | ○ | ◐ | ○ | ● | ○ | ● |

**几个反直觉的点：**

- **最相关的两个项目都不“强”**：陕西平台能力最全但 15★、2 人、无测试；ich-platform 只有 2★，却有 README 记录的 206 个测试和 1,557 / 3,057 条名录数据。**相关度与星标几乎不相关。**
- **三个 AI 文旅智能体都不做非遗**：TripStar、智旅云图、ai-tourism 的 AI/工程明显强于所有非遗项目，但非遗内容为零。大多数非遗项目缺 AI，AI 项目缺文化内容，这是当前开源生态的真实断层。
- **“3D + 角色化 AI + 非遗”做得最完整的是遗韵 heritage.skill**：4★、67 次提交、有线上演示；彝漆器也有 3D + AI 问答，但文档和完成度弱得多。遗韵的知识是蒸馏 JSON，不是可追溯 RAG，且 GPL-3.0——最值得看交互，最不值得直接抄代码。

---

## 4. 分赛道拆解

### 4.1 同题非遗：5 个

#### 1）陕西非遗智能旅游平台（15★，最接近“同题”）

**做法**：Django + DRF 做业务与内容，FastAPI + LangGraph ReAct 做 Agent；MySQL 存业务，Redis 做缓存/会话，Neo4j 做知识图谱，ChromaDB 做向量检索，MinIO 存 PDF；前端是原生 HTML/CSS/JS，管理后台是 Vue 3 + Element Plus。功能覆盖非遗项目库、地图分布、资讯/政策、论坛、创作中心、AI 行程规划、天气推荐、PDF/JSON 导出、多厂商 LLM 切换、MCP 地图/天气/周边搜索。

**强在哪**：14 个样本里，把“非遗内容 + Agent + 旅游规划 + 管理后台”拼得最完整的一个；Agent 的安全检测、上下文构建、三层记忆（Redis/Neo4j/SQLite）、RAG、KG、MCP 工具分层很清楚，适合做架构参考。

**弱在哪**：15★、2 位贡献者、79 次提交，2026-08 后停更；文件树里没有测试目录；部署依赖 MySQL + Redis + Neo4j + MinIO，偏重；README 写“禁止任何形式的使用、修改、分发或商业利用”，仓库却标 GPL-3.0，**许可声明冲突**，按最严格口径不能复用。

**可借鉴**：领域对象划分、Agent 工具分层、多厂商 LLM 适配、PDF 导出、地图/天气工具调用。**只学架构，不抄代码。**

#### 2）ich-platform（2★，业务与数据最诚实）

**做法**：Spring Boot 3 + Java 17 + Vue 3 + Element Plus + MyBatis-Plus，H2 做零配置演示、MySQL 做生产；功能包括非遗项目/传承人/资讯/活动、报名/取消/签到核销、收藏/点赞/评论/举报、传承人认证、管理员审核、推荐位、AI 知识库、问答日志、登录日志。README 明确写：AI 是**关键词 LIKE 加权匹配，不是向量检索/RAG**，无命中会提示“暂未收录”。

**强在哪**：业务闭环最完整；权限、审核、脱敏、并发（乐观锁防超卖）、H2 演示模式都考虑到了；README 记录 **206 个后端测试**；数据来源写得最清楚：种子来自 OpenKG，含 1,557 个项目 / 3,057 位传承人 / 3,054 条关联，但正文字段为空、未逐条核验；还明确标注了 16 张 AI 生成封面（README 说明），不冒充实拍。

**弱在哪**：2★、10 次提交（集中在 2026-10）、1 位贡献者；AI 能力弱；无 LICENSE，README 写“仅用于学习与毕业设计，禁止商业用途”。

**可借鉴**：非遗项目/传承人/活动/报名/核销/审核的领域模型，测试清单，数据来源与“未核验”标注方式。**无许可，不能抄代码。**

#### 3）湖湘传统技艺非遗数字平台（26★，3D/AR 路线）

**做法**：SpringBoot + Vue + MyBatis-Plus + A-Frame，做湖湘传统技艺的 3D/AR 虚拟体验、场景漫游、作品欣赏、模拟操作、线下活动预约、论坛；README 里有完整的产品设计、竞品差异、接口设计和踩坑记录。

**强在哪**：区域非遗 + 3D/AR + 活动运营的组合，和“荆楚非遗 + 3D 展厅 + 线下传习”很接近；MIT 许可，可复用；6 位贡献者、155 次提交，说明有过团队协作。

**弱在哪**：2023-11 后停更，技术栈偏旧；没有 AI；3D 依赖外部模型，README 自述“时间有限，在网上找现成模型”；没有测试说明。

**可借鉴**：A-Frame 轻量 3D/AR 路线、区域非遗内容结构、活动预约、产品设计文档写法。**MIT，可复用但需保留版权声明。**

#### 4）彝漆器数字平台（18★，单品类小程序）

**做法**：uniapp + 微信小程序，做彝族漆器的知识科普、AI 智能问答、3D 模型展示；仓库 151MB，主要是模型/图片资源。

**强在哪**：**“单品类 + 小程序 + AI + 3D”** 的产品形态，和荆楚的汉绣、楚式漆器、编钟单品类做法可以直接类比；小程序端信息架构轻。

**弱在哪**：README 只有 11 行，没有部署、接口、数据说明；15 次提交、1 位贡献者；无 LICENSE、无测试；完成度难以评估。

**可借鉴**：小程序端“科普—问答—3D 展示”的路径；不要依赖其代码质量。

#### 5）遗韵 heritage.skill（4★，3D + 角色化 AI 最接近）

**做法**：React 18 + TypeScript + Vite + Three.js（@react-three/fiber/drei/postprocessing），做 3D 像素风博物馆：6 个非遗项目（皮影、剪纸、苏绣、泥塑、青花瓷、木版年画）、9 位“传承人数字智能体”、NPC 导览、知识闯关、剪纸/卷轴小游戏、学习进度、称号/成就；AI 接智谱 GLM-4-Flash，用动态 System Prompt 构建角色。

**强在哪**：**“3D 场景 + 角色化 AI + 游戏化学习”** 的组合，是 14 个样本里和“AI 讲解 + 沉浸体验”最接近的；有线上演示（快照时 HTTP 200）；67 次提交、2 位贡献者；知识点/误区/禁忌/FAQ 的组织方式值得借鉴。

**弱在哪**：4★、2026-05 后停更；知识是蒸馏后的 JSON，不是可追溯 RAG；仅中文；没有测试说明；GPL-3.0，闭源产品不能直接复制代码。

**可借鉴**：传承人角色 Prompt、知识点追踪、问答引导微练习、游戏化；**GPL-3.0，只学交互与内容组织。**

---

### 4.2 博物馆知识库与沉浸式导览：3 个

#### 6）Museum-AI（25★，知识库最“厚”）

**做法**：FastAPI + LangGraph + LangChain，向量库 ChromaDB/FAISS，图数据库 Neo4j + LightRAG，图像嵌入用 CN-CLIP，支持 PDF/图片/文本/CSV/JSON；前端 Vue 3 + Ant Design Vue + ECharts/G6/Sigma；JWT、登录限流、API 权限；多种检索模式（mix/local/global/hybrid/naive）。

**强在哪**：14 个样本里少数把“文本 + 图像 + 知识图谱”都做进知识库的；适合文物/非遗资料的复杂检索；对博物馆工作者的知识管理场景考虑较细。

**弱在哪**：25★、28 次提交、2026-03 后停更；**README 标 MIT，但仓库没有 LICENSE 文件**，GitHub 未识别，默认版权不可复用；偏工具型，没有游客端体验；测试是脚本级，不是完整测试体系。

**可借鉴**：混合检索、CN-CLIP 图像嵌入、Neo4j/LightRAG 图谱 schema、检索模式切换。**许可不明，只学架构。**

#### 7）MuseHub（7★，3D 展厅完成度高）

**做法**：React + Three.js + Vite + Express；WebGL 第一人称漫游、鼠标环顾、移动端虚拟摇杆；文物鉴赏支持四视角切换、金色热点讲解、补光；内置自动导览路线，中英双语字幕/配音槽位；内容即文件（`content/` 下 JSON + 可选 GLB），改完刷新即上线。

**强在哪**：**内容运营方式最简单**——“放一个 JSON 就能上线新文物”，非常适合非遗项目快速扩展；双语展板、导览路线、视角预设都是可直接借鉴的交互；101 次提交（近 90 天）、MIT、有线上演示（HTTP 200）。

**弱在哪**：7★、单人维护、2026-09 才创建；没有 AI；内容规模小；Three.js 场景的真实文物模型/贴图质量取决于素材。

**可借鉴**：content-as-files、导览路线/视角预设、双语展板、移动端摇杆。**MIT，可复用。**

#### 8）SmartCompanion audioguide（49★，最接近可交付的语音导览）

**做法**：Stencil + Ionic 的 PWA，站点式音频播放、离线 Service Worker、内置 i18n、颜色/内容/品牌可定制、亮暗色、CI、文档站；BSD-2-Clause；release v2026.3.0（2026-11-24）；有示例站（HTTP 200）。

**强在哪**：不是 Demo，是**可交付给博物馆/文化机构的产品级脚手架**；离线、多语、PWA 安装、部署文档都完整；许可宽松。

**弱在哪**：没有 AI、3D、地图；49★、2 位贡献者；音频内容仍需机构自己生产。

**可借鉴**：音频站点数据结构、离线缓存策略、PWA 安装、机构定制化。**BSD-2，可复用。**

---

### 4.3 AI 文旅智能体：3 个

#### 9）TripStar 旅途星辰（2,618★，社区信号最强）

**做法**：Vue 3 + FastAPI + HelloAgents 多智能体；景点/天气/酒店/规划 Agent 并发+串行聚合；WebSocket 异步任务；Google Maps / 高德双引擎与降级；预算面板、知识图谱可视化、多城市、用户偏好记忆；中/英/日三语；GPL-2.0；154 次提交、9 位贡献者、近 90 天 27 次提交。

**强在哪**：14 个样本里社区信号最强的 AI 文旅项目；异步任务 + WebSocket + 地图 + 预算 + 多城市的产品完成度高；有测试；README 把架构、时序、失败降级写得很清楚。

**弱在哪**：**非遗内容为零**；景点数据依赖小红书抓取（ToS、反爬、个人信息合规风险）；GPL-2.0，闭源产品不能直接复制；LLM 输出 JSON 靠多层修复，鲁棒性成本高。

**可借鉴**：多智能体编排、异步任务 + WebSocket、地图双引擎降级、偏好记忆。**不要抄抓取逻辑和 GPL 代码。**

#### 10）智旅云图（377★，RAG 评测最认真）

**做法**：FastAPI + LangChain + ChromaDB + Redis + SQLite + Vue 3 + 高德地图；6 个城市本地攻略 RAG，动态城市用高德 POI 候选；Cross-encoder Rerank、Query Rewrite、Redis 缓存、token 统计、PDF/Markdown 导出、Docker Compose。

**强在哪**：14 个样本里 RAG 工程与评测最认真。README 自述：Top1 命中率 86.7%→93.3%，MRR 0.922→0.967，Rerank 后平均延迟 728ms→425ms；明确写“门票/酒店价格/营业状态没有实时核验”；动态 Planner 只输出候选 POI ID，服务层校验后回填真实名称/地址/坐标，模型越界就降级——这是**降低幻觉的正确做法**。

**弱在哪**：377★ 但只有 1 位贡献者、31 次提交，2026-07 后停更；无 LICENSE；只支持单城市规划；知识库只有 6 城。

**可借鉴**：RAG 评测指标、POI grounding、失败降级、缓存分层、Token 统计。**无许可，重写实现。**

#### 11）ai-tourism（136★，Java 企业栈参考）

**做法**：Spring Boot + LangChain4j + MySQL + MyBatis + Sa-Token + Redis + Caffeine + MCP + SSE + Vue；多轮记忆、工具热插拔、统一 ToolManager、结构化路线 JSON、Prometheus/Grafana 监控。README 说明主仓已停止维护，拆成前端/后端/Agent 三个仓库；原线上站 `aitrip.chat` 在快照时 DNS 不可达。

**强在哪**：Java 企业栈 + LangChain4j + MCP 的完整参考；SSE 流式、会话记忆、权限、监控、缓存防抖都有；有真实产品迭代痕迹。

**弱在哪**：主仓停更、无 LICENSE；线上站不可达；非遗为零；88 次提交、1 位贡献者。

**可借鉴**：Java 侧 AI 集成、SSE、会话记忆、工具注册、Prometheus 指标。**不要依赖已停更的代码。**

---

### 4.4 业务闭环与工程底座：3 个

#### 12）WeTravel（383★，景区功能清单最全）

**做法**：微信小程序 + 腾讯云开发（云函数/数据库/存储/定时器）；景区介绍、攻略、门票预约、停车预约、景区导览、活动报名、后台管理、预约名单导出/打印、签到核销/二维码。

**强在哪**：景区“吃住游购娱”的功能清单最全，适合做需求对照；云开发低成本、无需服务器/域名，适合快速验证。

**弱在哪**：383★、69 fork，但只有 10 次提交、3 位贡献者，2024-12 后停更；无 LICENSE、无测试；README 里“没有被黑客攻击的风险/不会 DDOS”属于厂商话术，不应作为安全论证照搬。

**可借鉴**：预约/核销/名单导出/后台字段设计。**无许可，不能抄代码。**

#### 13）travel-website（81★，工程化最强）

**做法**：Spring Cloud Gateway + Spring Boot 3.3.5 + React 19 + MySQL + Redis + RabbitMQ + Nacos + Prometheus/Grafana + 高德；JWT、HTTP 幂等、并发一致性、JMeter 压测、全链路 traceId、网关限流、优雅停机、CI/CD。

**强在哪**：14 个样本里工程化最强；README 把“已验证能力 / 外部条件能力 / 未实现能力”分开写，并记录 320 个后端测试、100 并发幂等、真实高德外呼、RabbitMQ 故障恢复等验收快照；近 90 天 59 次提交、v1.0.0；许可为 Apache-2.0（LICENSE 文件确认，GitHub 因格式识别为 NOASSERTION）。

**弱在哪**：通用智慧旅游，没有非遗和深度 AI；81★、2 位贡献者；微服务对当前原型偏重。

**可借鉴**：测试与验收证据、幂等、网关限流、traceId、Prometheus/Grafana、CI/CD。**可作为后端工程基线。**

#### 14）Arches（296★，机构级遗产数据平台）

**做法**：Python/Django 6.1 + PostgreSQL/PostGIS + Elasticsearch + Celery；文化遗产地理空间编目、管理、可视化；30,173 次提交、101 位贡献者、近 90 天 413 次提交、v8.1.6、AGPL-3.0。

**强在哪**：14 个样本里最接近“机构级”的文化遗产数据平台；数据模型、权限、地理空间、版本发布、社区治理都成熟；适合参考“遗产数据应该如何建模”。

**弱在哪**：重、学习曲线陡；不是游客端/AI 产品；AGPL-3.0 对闭源网络服务有约束；直接引入会显著增加部署复杂度。

**可借鉴**：遗产数据模型、来源/权限/地理空间思路。**不要把它当轻量后端。**

---

## 5. 与我方平台对照

### 5.1 我方真实家底（本地代码核验）

- **内容**：3 件数字研究样本——青瓷莲瓣纹尊、楚韵编钟、楚漆云纹耳杯；代码里明确写“数字复原/数字演绎，不是具体馆藏文物”。这是正确的标注，应保持。
- **体验**：5 语（中/英/日/韩/德）+ Web Speech；Three.js 程序化 3D（非扫描/摄影测量）；UE Pixel Streaming 预留（后端探测 + 测试，未验证真实 UE 实例）；明信片、影像复原、悬浮精灵。
- **内容生产**：Word / Excel / PDF / 网页 / MP4 入库；ASR/字幕、视频章节切分、资料富化；这是 14 个样本里少见的组合。
- **AI**：本地 bigram 检索 + 可选 OpenAI 兼容 LLM；**没有向量库、没有知识图谱、没有 RAG 评测**；`/api/ask` 声称带引用，但引用质量未评测。
- **工程**：FastAPI + SQLite；3 组 pytest（契约 / UE / 视频）；TypeScript 构建；**没有账号、社区、地图 POI、预约交易、完整运营后台**；代码约 4.1k 行（前端+后端+测试），是可演示原型。

### 5.2 能力差距矩阵

| 能力 | 我方现状 | 最佳参照 | 差距判断 | 优先级 |
|---|---|---|---|---|
| 官方名录/传承人数据 | 3 件样本，无全量名录 | ich-platform（1,557/3,057，但字段空） | 高：没有“可检索的非遗数据库” | P0 |
| 来源/批次/保护单位/核验日期 | 无结构化字段 | ich-platform、Arches | 高：可信度基础 | P0 |
| 向量 RAG / 混合检索 | bigram 关键词 | Museum-AI、陕西平台、智旅云图 | 高：召回与语义能力不足 | P0 |
| 引用与拒答 | ◐ 有引用字段，未评测 | 智旅云图、ich-platform | 中：需 citation accuracy / 拒答评测 | P0 |
| RAG 评测 | 无 | 智旅云图 | 高：无法证明“答得准” | P0 |
| 3D 展厅 | ● 3 件程序化模型 | MuseHub、湖湘、遗韵 | 中：缺真实模型、移动端性能 | P1 |
| 多语言 | ● 5 语 | TripStar（3）、MuseHub（2） | 领先，但缺术语表与译文评测 | P1 |
| 语音导览/离线 | ◐ Web Speech | audioguide | 高：缺音频资产、离线、PWA | P1 |
| 资料入库/视频章节 | ● | 样本中少见 | 优势：应保持并产品化 | 保持 |
| 地图/POI/路线 | 无 | TripStar、智旅云图、ai-tourism | 高：无法把“看”接到“去” | P0/P1 |
| 行程规划 | 无 | TripStar、智旅云图 | 中：不是当前核心 | P2 |
| 预约/票务/活动 | 无 | WeTravel、ich-platform | 高（若要交易闭环） | P2 |
| 账号/收藏/社区 | 无 | ich-platform、陕西平台 | 中：影响留存与运营 | P1 |
| 后台/审核/分析 | ◐ 资料管理 API | ich-platform、陕西平台 | 中：缺审核流与运营看板 | P1 |
| 测试/可观测/部署 | ◐ 3 组 pytest | travel-website、ich-platform | 中：缺 CI、监控、压测 | P1 |
| 数据治理/许可 | ◐ 本地知识库 | Arches、ich-platform | 高：数据来源与授权未成体系 | P0 |

### 5.3 定位建议：一横一纵，不做“全能 OTA”

- **纵**：荆楚非遗深度——国家级/省级名录、传承人、工艺步骤、器物、地点、来源、授权。
- **横**：五语 + 语音 + 3D + 视频的沉浸讲解。
- **连接**：地图 POI 把“看”接到“去”（博物馆、传习所、景区），交易用合作方链接，不自建票务。
- **一句话定位**：**“一个可被博物馆、文化馆、景区嵌入的荆楚非遗 AI 讲解与知识底座，不是另一个旅游攻略站。”**

### 5.4 12 周路线图

| 阶段 | 目标 | 关键交付 | 验收指标 |
|---|---|---|---|
| P0（1–4 周） | 可信数据 + 可评测 RAG + 地图连接 | 100 条荆楚非遗结构化数据（名称/类别/级别/批次/编号/地区/保护单位/传承人/简介/工艺/来源 URL/核验日期/许可）；10 件器物深度内容；embedding + hybrid + rerank + 引用 + 拒答；30 个 POI（传习所/博物馆/景区） | 字段完整率 ≥90%；Recall@5 ≥85%；引用准确率 ≥90%；无答案拒答 ≥90%；p95 <3s |
| P1（5–8 周） | 留存与运营 | 账号/收藏/足迹；管理后台（上传—审核—发布）；音频资产 + 离线缓存；五语术语表；基础埋点 | 后台可完成完整发布流；音频首包 <1s；离线可用；五语术语一致率 ≥95% |
| P2（9–12 周） | 场景扩展 | 单城市 POI-grounded 行程智能体；数字人/UE 试验；合作方预订链接与转化埋点 | 行程 POI 100% 来自候选池；无虚构价格/营业时间；合作转化可追踪 |

### 5.5 复用与许可清单

| 项目 | 可复用 | License | 用法 |
|---|---|---|---|
| MuseHub | 3D 交互、content-as-files、双语导览 | MIT | 可直接参考/复用，保留版权 |
| audioguide | PWA、离线音频、i18n | BSD-2 | 可复用 |
| 湖湘非遗 | A-Frame 3D/AR、活动预约 | MIT | 可复用 |
| travel-website | 测试/幂等/监控/CI | Apache-2.0 | 可复用工程模式 |
| ich-platform | 领域模型、报名/核销、测试清单 | 无 | 只学思路，不抄代码 |
| 陕西平台 | Agent/RAG/KG 分层、MCP 工具 | GPL-3.0（README 冲突） | 只学架构，不抄代码 |
| Museum-AI | 混合检索、图像嵌入、图谱 schema | 无（README 标 MIT） | 只学架构 |
| 智旅云图 | RAG 评测、POI grounding | 无 | 重写实现 |
| TripStar | 多智能体、WebSocket、地图降级 | GPL-2.0 | 只学架构 |
| Arches | 遗产数据模型、地理空间 | AGPL-3.0 | 独立服务/只学模型 |
| 遗韵 heritage.skill | 角色化 AI、游戏化 | GPL-3.0 | 只学交互 |
| WeTravel | 预约/核销字段设计 | 无 | 只学需求 |

### 5.6 不要做什么

- **不要正面做通用行程规划**：TripStar 2,618★ 已经占据心智，且行程规划需要实时 POI/价格/库存，维护成本远高于内容平台。
- **不要爬小红书/OTA 数据**：TripStar、Tour-AI 都这么做；ToS、反爬、个人信息合规风险高，不适合作为公共平台的数据底座。
- **不要自研/微调大模型**：TaoCha 的“3,000 组标注、准确率 +40%”在仓库里没有训练数据/脚本，无法核验；对当前阶段，RAG + 商用 API 的性价比更高。
- **不要先上微服务/数字人/UE**：当前只有约 4.1k 行原型，先把数据、检索、引用、评测打牢；UE/数字人作为 P2 试验。
- **不要把 AI 生成图/程序化模型说成馆藏实物**：ich-platform 明确标注 16 张 AI 封面；我方已标注“数字研究样本”，继续保持，并在详情页加“来源/授权/制作方式”。

---

## 6. 数据真实性核查

### 6.1 星标陷阱

- 14 个样本合计 **4,037★**，TripStar 一家 **2,618★（64.8%）**；中位数 **37.5★**。
- 最高星不等于最相关：2,618★ 的 TripStar 非遗内容为 **0**；2★ 的 ich-platform 反而有 **1,557 个项目 / 3,057 位传承人**的名录数据和 **README 记录的 206 个测试**。
- 搜索噪声：867 个去重结果里混入大量书籍、政治、操作系统、游戏仓库；中文“非遗”会模糊匹配到无关内容，不能按搜索结果直接下结论。

### 6.2 空壳/错标样本（不进入主对标）

| 仓库 | ★ | 核验到的事实 | 判断 |
|---|---:|---|---|
| [666bears/IntangibleCultural](https://github.com/666bears/IntangibleCultural) | 55 | 仓库只有 **1 个 README.md（4KB）**，无代码；README 以“源码+数据库+论文+PPT”为卖点 | 不能当开源参考 |
| [mumuyanjian-ui/caregiver](https://github.com/mumuyanjian-ui/caregiver) | 184 | **无 README**；文件树仍是医院/科室/流程数据（`hospitals.js / departments.js / processes.js`），提交信息显示从 `aiCareAssistant`、`AI游潮汕` 改名而来 | 主题与描述不一致，排除 |
| [TaoCha109/feiyiAi](https://github.com/TaoCha109/feiyiAi) | 36 | 10 个文件、4 次提交；README 称 3,000 组标注、准确率 +40%、2,000+ 数据，但仓库只有 Flask 模板，**没有训练数据/脚本** | 声称无法核验 |
| [SpringLeee/chu-intangible-heritage](https://github.com/SpringLeee/chu-intangible-heritage) | 0 | 仓库 **0KB**，无提交 | 空仓库 |
| [daidaiyu-max/zhihui-hanxiu](https://github.com/daidaiyu-max/zhihui-hanxiu) | 0 | 8KB，汉绣网页 MVP | 早期原型，仅作本地线索 |

> 这五个样本说明：**“搜到”不等于“可比”。** 其中前三个从主对标中排除；后两个只作荆楚本地线索。尤其是 55★ 和 184★ 两个高星样本，一个只有 README，一个主题错位；如果只看星标做竞品分析，会得出完全错误的结论。

### 6.3 License 冲突与风险

- **陕西平台**：GitHub 标 GPL-3.0，README 写“禁止任何形式的使用、修改、分发或商业利用”——冲突，按最严格口径不可复用。
- **Museum-AI**：README badge 标 MIT，仓库**没有 LICENSE 文件**，GitHub 未识别——默认版权，不可复用。
- **travel-website**：README 标 Apache-2.0，LICENSE 文件确认是 Apache-2.0，但 GitHub 因格式识别为 NOASSERTION——可用，需保留声明。
- **遗韵 heritage.skill**：LICENSE 文件确认 GPL-3.0。
- **无 LICENSE**：ich-platform、彝漆器、智旅云图、ai-tourism、WeTravel（Museum-AI 见上）——默认保留所有权利，不能复制代码。

**统计**：14 个样本中，明确宽松（MIT/BSD）**3 个**；GPL/AGPL **4 个**；无许可 **6 个**；Apache-2.0 **1 个**（LICENSE 文件确认，GitHub 识别为 NOASSERTION）。其中陕西平台的 GPL-3.0 与 README “禁止使用”声明冲突，按最严格口径不可复用。如果要把别人的代码用于商业产品，先看 LICENSE，不要看 README 的徽章。

### 6.4 README 声称 vs 可核验

- 本报告只把 **stars / forks / commits / contributors / release / LICENSE**、代码与文件树是否存在当事实；功能列表和性能数字均为“作者自述”。
- 智旅云图的 RAG 指标、ai-tourism 的“5.20s→399μs”、TaoCha 的“准确率 +40%”，均未独立复现。
- 我方平台也一样：3D/五语/资料入库/视频章节是代码可核验；文化准确性和译文质量仍需专家审校；“数字研究样本”不是馆藏实物。

---

## 7. 附录

### A. 观察名单（12 个，早期/垂直，不作为主对标）

| 项目 | ★ | 最近提交 | 观察点 |
|---|---:|---|---|
| [liwei0513/tour-avatar](https://github.com/liwei0513/tour-avatar) | 9 | 2026-04-30 | 离线 AI 导览 Android + Kotlin + Three.js，MIT |
| [front-yue/scenic-digital](https://github.com/front-yue/scenic-digital) | 8 | 2026-08-25 | 景区数字人 + 大屏 + MCP 地图导航，MIT |
| [shisan-sanshi/czfy-multi-agent](https://github.com/shisan-sanshi/czfy-multi-agent) | 4 | 2026-08-17 | 潮州非遗 RAG + MCP 多智能体客服 |
| [xjtatnku/Naikai-WJYD-project](https://github.com/xjtatnku/Naikai-WJYD-project) | 4 | 2026-03-09 | 天津非遗数字人交互平台，MIT |
| [HayesX/heritage-digital-platform](https://github.com/HayesX/heritage-digital-platform) | 2 | 2026-07-14 | AI 教程 / 文创生成 / 知识闯关 / 体验地图，竞赛作品 |
| [Every424/HeritAI](https://github.com/Every424/HeritAI) | 2 | 2026-05-20 | LLM 多模态 + RAG 的非遗平台，早期 |
| [yulili-ai/chengyi-3](https://github.com/yulili-ai/chengyi-3) | 2 | 2026-11-07 | “承艺”非遗 AI 共创体验 |
| [ZFxcZ/AI-powered-Intangible-Cultural-Heritage](https://github.com/ZFxcZ/AI-powered-Intangible-Cultural-Heritage) | 2 | 2026-06-18 | 基于 DeepSeek 的非遗应用，仓库 536MB |
| [ZQWD023/henan-ich-co-creation-platform](https://github.com/ZQWD023/henan-ich-co-creation-platform) | 1 | 2026-11-18 | 河南非遗 RAG + 5 工具 Agent/MCP |
| [jiaxin-max/Gansu-Culture](https://github.com/jiaxin-max/Gansu-Culture) | 1 | 2026-10-10 | 甘肃文旅/非遗/美食/文创电商，区域同类 |
| [daidaiyu-max/zhihui-hanxiu](https://github.com/daidaiyu-max/zhihui-hanxiu) | 0 | 2026-10-18 | 汉绣网页 MVP，荆楚本地线索 |
| [SpringLeee/chu-intangible-heritage](https://github.com/SpringLeee/chu-intangible-heritage) | 0 | — | “荆楚非遗数智”，空仓库 |

### B. 荆楚/湖北专项检索结论

- “荆楚”“楚文化”“湖北 非遗”“汉绣”“编钟”“漆器 非遗”等关键词下，**没有发现具备可运行代码、文档和社区信号的荆楚非遗 AI 文旅平台**。
- 能检索到的本地线索只有 0★ 的汉绣 MVP（8KB）和 0KB 的“荆楚非遗数智”空仓库；楚文化搜索被大量无关内容污染。
- 结论：**这既是空白，也是机会**；但空白意味着没有现成的本地内容可抄，必须自己建“官方名录 + 传承人 + 工艺 + 地点 + 来源”的数据底座。

### C. 数据文件与复现

- 完整 29 个仓库的指标表：[data_repos.csv](data_repos.csv)（字段：tier / name / full_name / stars / forks / open_issues / created / last_commit / license / language / size_kb / commits / commits_90d / contributors / release / demo / homepage / description / note）。
- 原始数据：`raw/search_*.json`（29 组搜索结果）、`raw/repos/*.json`（仓库元数据）、`raw/readme/*.md`（README）、`raw/metrics/`（提交/贡献者/发布）。本仓库只随附汇总表 `data_repos.csv`，原始文件保存在调研工作区。
- 复现：用 GitHub REST API 重新拉取时，star/commit 会与快照不同；建议在引用时保留 `2026-12-02` 日期。

### D. 主要参考链接

**对标项目**

- [Elaine-one/shaanxi-heritage-ai-platform](https://github.com/Elaine-one/shaanxi-heritage-ai-platform)
- [starry0616/ich-platform](https://github.com/starry0616/ich-platform)
- [JasonRainbow/culture_heritage](https://github.com/JasonRainbow/culture_heritage)
- [zyd123-cmd/Zhiyun-Yi-Lacquer](https://github.com/zyd123-cmd/Zhiyun-Yi-Lacquer)
- [Rhi637/heritage.skill](https://github.com/Rhi637/heritage.skill)
- [Tswoen/Museum-AI](https://github.com/Tswoen/Museum-AI)
- [xiangsir4088/muse-hub](https://github.com/xiangsir4088/muse-hub)
- [smartcompanion-app/audioguide-app](https://github.com/smartcompanion-app/audioguide-app)
- [1sdv/TripStar](https://github.com/1sdv/TripStar)
- [tutu-zzz/zhilv-yuntu](https://github.com/tutu-zzz/zhilv-yuntu)
- [1937983507/ai-tourism](https://github.com/1937983507/ai-tourism)
- [nanbouking/WeTravel](https://github.com/nanbouking/WeTravel)
- [888newstep/travel-website](https://github.com/888newstep/travel-website)
- [archesproject/arches](https://github.com/archesproject/arches)

**数据源**

- [中国非物质文化遗产网](https://www.ihchina.cn/)：国家级名录、传承人、政策文件的优先核验来源。
- [OpenKG 中国非物质文化遗产知识图谱](http://data.openkg.cn/dataset/china-intangible-cultural-heritage-kg)：ich-platform 使用的种子数据来源；字段有空缺，需回查官方名录。
- [高德开放平台](https://lbs.amap.com/)：POI / 地理编码 / 路线；商用前确认配额与授权。

---

### 最后三句话

1. **不要被星标吓住**：2,618★ 的 TripStar 不做非遗，2★ 的 ich-platform 反而把非遗业务和数据讲清楚了。
2. **我方的差异化不在“再造一个行程规划”**，而在荆楚垂直内容、五语、3D/视频、资料入库的组合；短板是数据可信度、RAG 评测和地图连接。
3. **先做“可信”，再做“智能”**：官方名录 + 来源字段 + 引用 + 拒答 + 评测，比多接一个 Agent 更能决定这个平台能不能被博物馆/文化馆真正采用。
