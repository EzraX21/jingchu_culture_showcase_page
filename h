[33mcommit d87db12389390f85d4f10aff0ff44f8dd31178ef[m[33m ([m[1;36mHEAD[m[33m -> [m[1;32mfeature/knowledge-base-ui[m[33m)[m
Author: NoahA21c <2062317933@qq.com>
Date:   Mon Nov 30 20:36:32 2026 +0800

    feat(app): 新增知识库导航并接入健康检查轮询

[33mcommit 81d1d64d6292768485d835d5f3ca7da128ad5b32[m[33m ([m[1;31morigin/main[m[33m, [m[1;31morigin/HEAD[m[33m, [m[1;32mmain[m[33m)[m
Author: ezrax21 <xjr119911@gmail.com>
Date:   Sat Nov 28 19:09:52 2026 +0800

    后端：接入虚幻引擎渲染（Pixel Streaming），供前端切换 3D 展示
    
    UE 通过 Pixel Streaming 以服务形式运行，将 3D 场景渲染为流推送到浏览器。
    后端负责读取流服务配置、探测存活，并向前端提供接入信息：
    
    - 新增 backend/unreal.py：配置读取、服务探测（probe_ue）、流信息（stream_info）
    - 新增 GET /api/unreal/stream：前端据此把 3D 展示切换为 UE 渲染；
      renderMode 为 unreal/fallback，未配置或不可达时回退原有渲染
    - 新增 GET /api/unreal/status：接入状态与服务可达性
    - /api/health 增加 ue 字段（纯增量，前端忽略未知字段，契约不变）
    - 配置项 UE_STREAM_URL / UE_STREAM_NAME / UE_APP_PATH / UE_API_KEY / UE_TIMEOUT_MS
    - 新增 test_unreal.py：用本地 HTTP 服务模拟 UE，覆盖可达/不可达分支与端点契约
    
    测试：35 项全通过（契约 12 + 视频 11 + UE 12）

[33mcommit 6f2f32938bab93476143829bcc302945ceaa68c8[m
Author: ezrax21 <xjr119911@gmail.com>
Date:   Sat Nov 28 13:10:33 2026 +0800

    后端：修复两处接口契约错位，补齐契约与视频处理测试
    
    契约修复（对齐前端 src/api.ts 声明，向后兼容，仅补缺失字段）：
    - POST /api/materials/{id}/enrich 响应补 status（前端声明 {id,status}）
    - DELETE /api/materials/{id} 响应补 ok（前端声明 {ok}）
    
    测试（23 项，隔离运行、跑完不残留数据）：
    - test_contract.py：钉死全部 11 个前端调用端点的响应结构
    - test_video_pipeline.py：字幕解析/分块/分章等纯函数，
      并用内置 ffmpeg 生成带字幕 MP4 跑通 process_video 全链路
    - requirements-dev.txt：测试依赖
    - .gitignore 补充 .pytest_cache/

[33mcommit 307f12b9439eb8327f5ed2b8cf8cc49e7b8e948c[m
Author: ezrax21 <xjr119911@gmail.com>
Date:   Thu Nov 26 20:27:28 2026 +0800

    荆楚非遗 AI 文化旅游平台：前端展示 + FastAPI 知识库后端
    
    前端：React 19 + TS + Vite，Three.js 程序化 3D 展厅、五语讲解、
    研究档案、明信片工坊等交互；后端：FastAPI 资料入库（Word/Excel/PDF/
    网页/MP4）、自动富化、带引用的检索问答、视频章节切分。
    
    - 数据统一存放于根目录 data/（SQLite，运行时自动创建）
    - 依赖与构建产物（node_modules/dist）及 .env 不再入库
