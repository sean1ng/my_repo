# 💧 智能排水设计助手

AI-Powered Drainage Design Assistant

## 项目简介

面向设计院给排水工程师和市政管理部门的全流程AI辅助排水设计工具。

### 核心功能

| 功能 | 说明 | 状态 |
|------|------|------|
| 📚 规范智能检索 | RAG驱动的规范问答，支持GB/CJJ/CECS等标准 | MVP |
| 🧮 设计计算 | 雨水量计算、管道水力计算、SWMM模拟 | Phase 2 |
| 🤖 AI设计对话 | 多Agent协作：规范查询→参数推荐→方案比选 | MVP |
| 📐 CAD出图 | 管道平面布置图+纵断面图DXF/DWG | Phase 3 |
| 🔍 图纸审核 | AI审核图纸是否符合规范要求 | Phase 3 |

### 技术栈

- **后端**: Python / FastAPI / SQLAlchemy / pgvector / Celery
- **前端**: React 18 / TypeScript / Ant Design 5 / Vite
- **AI**: Claude API + 本地 Embedding (bge-large-zh)
- **CAD**: ezdxf + ODA File Converter
- **SWMM**: pyswmm (EPA SWMM Python封装)
- **数据库**: PostgreSQL 16 + pgvector + zhparser
- **存储**: MinIO (S3兼容)
- **部署**: Docker Compose

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 20+
- Docker & Docker Compose

### 1. 克隆并配置

```bash
git clone <repo-url>
cd drainage-design-assistant

# 复制环境变量
cp .env.example .env
# 编辑 .env，填入 ANTHROPIC_API_KEY 等必要配置
```

### 2. 启动全部服务

```bash
docker-compose up -d
```

服务列表：
- API 文档: http://localhost:8000/api/docs
- 前端: http://localhost
- MinIO 控制台: http://localhost:9001

### 3. 本地开发

```bash
# 后端
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# 前端
cd frontend
npm install
npm run dev
```

### 4. 数据库迁移

```bash
cd backend
alembic upgrade head
```

## 项目结构

```
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── core/             # 配置、数据库、安全、Celery
│   │   ├── models/           # ORM 模型 (User, Standard, Project...)
│   │   ├── schemas/          # Pydantic 请求/响应模型
│   │   ├── routes/           # API 路由 (auth, spec, design, drawing, ai)
│   │   ├── services/         # 业务逻辑 (RAG, AI, Drawing, SWMM)
│   │   └── utils/            # 工具函数
│   ├── alembic/              # 数据库迁移
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                 # React 前端
│   ├── src/
│   │   ├── components/       # 通用组件
│   │   ├── pages/            # 页面 (Login, Dashboard, Standards, AIChat...)
│   │   ├── services/         # API 客户端
│   │   └── store/            # Zustand 状态管理
│   └── package.json
├── data/                     # 规范和模型数据
├── nginx/                    # Nginx 配置
├── docker-compose.yml
└── .env.example
```

## API 概览

| 路径 | 说明 |
|------|------|
| `POST /api/auth/register` | 用户注册 |
| `POST /api/auth/login` | 登录获取JWT |
| `GET /api/specs/` | 规范列表 |
| `POST /api/specs/search` | RAG规范检索 |
| `POST /api/specs/upload` | 上传规范文档 |
| `POST /api/design/stormwater` | 雨水量计算 |
| `POST /api/design/sewer-capacity` | 管道水力计算 |
| `POST /api/drawing/plan-view` | 生成平面布置图DXF |
| `POST /api/drawing/profile-view` | 生成纵断面图DXF |
| `POST /api/ai/chat` | AI对话 (非流式) |
| `POST /api/ai/chat/stream` | AI对话 (SSE流式) |

## 路线图

- [x] **Phase 1 MVP** — 项目骨架、规范RAG问答、AI对话、基础前端
- [ ] **Phase 2 增强** — SWMM集成、完整设计计算、项目空间、AI参数推荐
- [ ] **Phase 3 完善** — CAD全功能出图、图纸审核、方案比选、性能优化
