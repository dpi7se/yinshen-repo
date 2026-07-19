# 隐神软仓 (Yinshen Software Repository) 设计文档

- **创建日期**: 2026-07-19
- **状态**: 待审阅
- **作者**: 协作设计（用户 + 助手）

## 1. 项目概述

**隐神软仓** 是一个开源自托管文件分发商店，专为软件安装包分发设计，完全运行在 NAS Docker 上。

### 核心目标

1. **分类管理**：按平台（Windows / macOS / iOS (ipa) / Android (apk) / Linux）自动分层归类
2. **卡片展示**：类应用商店界面，支持上传安装包后填写图标、版本、简介、系统标签
3. **下载权限**：访客无需登录即可下载；管理员后台批量上传、管理文件
4. **分享控制**：下载链接可设密码、有效期、最大下载次数
5. **存储自由**：直接映射 NAS 本地硬盘存放安装包，不占用容器空间

### 非目标 (YAGNI)

- 不做包内元数据自动提取（版本/包名/图标完全手动填写）
- 不做软件评论、评分、用户社区功能
- 不做 P2P 分发、CDN 加速
- 不做自动更新检查、客户端代理
- 不做用户注册功能（仅管理员体系）

## 2. 整体架构

### 2.1 架构图

```
┌─────────────────────────────────────────┐
│  NAS Docker Container (单体)             │
│  ┌───────────────────────────────────┐  │
│  │  FastAPI 应用                      │  │
│  │  ├─ Jinja2 模板渲染 (前台+后台)    │  │
│  │  ├─ HTMX + Alpine.js 交互         │  │
│  │  ├─ SQLAlchemy ORM                │  │
│  │  └─ 分享链接 + 下载中转服务       │  │
│  └────────────────┬──────────────────┘  │
│                   │                      │
│  ┌────────────────▼──────────────────┐  │
│  │  SQLite 数据库 (/data/db/app.db)  │  │
│  └───────────────────────────────────┘  │
│                                          │
│  ┌───────────────────────────────────┐  │
│  │  文件存储卷 (映射 NAS 本地硬盘)    │  │
│  │  /data/files/{platform}/...       │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

### 2.2 技术栈

| 层级 | 技术选型 | 说明 |
|---|---|---|
| 后端框架 | Python 3.11 + FastAPI | 异步支持、自带 OpenAPI 文档 |
| ORM | SQLAlchemy 2.0 | 现代 ORM，支持异步 |
| 数据库 | SQLite (WAL 模式) | 轻量、无独立服务进程 |
| 前端渲染 | Jinja2 模板 | 服务端渲染 |
| 前端交互 | HTMX + Alpine.js | 局部刷新、轻交互，无 Node 构建 |
| 样式 | Tailwind CSS (CDN 或预编译) | 实用类优先 |
| 认证 | JWT Cookie | HttpOnly + SameSite |
| 部署 | Docker Compose 单服务 | 仅暴露一个端口 |
| ASGI 服务器 | Uvicorn | 生产就绪 |

### 2.3 端口与卷映射

- **端口**: `8421:8000`（可改）
- **数据卷**:
  - `./data/db:/data/db` — 数据库
  - `./data/files:/data/files` — 安装包（映射 NAS 本地硬盘）
  - `./data/icons:/data/icons` — 软件图标
  - `./data/config:/data/config` — 配置（如 JWT 密钥）

## 3. 数据模型

### 3.1 实体关系

```
User (管理员)
  ├─ 1:N ─ Software (软件)
  │         ├─ N:1 ─ Category (分类，可选)
  │         └─ 1:N ─ Version (版本)
  │                   ├─ 1:N ─ PackageFile (多平台文件)
  │                   │         └─ N:1 ─ Platform (windows/macos/ios/android/linux)
  │                   └─ 1:N ─ ShareLink (分享链接)
  │
  └─ 角色: super_admin | uploader
```

### 3.2 表结构

#### users — 管理员账号

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | 自增主键 |
| username | TEXT UNIQUE | 登录名 |
| password_hash | TEXT | bcrypt 哈希 |
| role | TEXT | `super_admin` 或 `uploader` |
| created_at | DATETIME | 创建时间 |
| last_login_at | DATETIME | 最近登录时间 |

#### categories — 软件分类（可选）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | 自增主键 |
| name | TEXT | 显示名 |
| slug | TEXT UNIQUE | URL 标识 |
| sort_order | INTEGER | 排序权重 |
| icon | TEXT | 图标类名（可选） |

#### softwares — 软件顶层实体

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | 自增主键 |
| name | TEXT | 软件名 |
| slug | TEXT UNIQUE | URL 标识 |
| summary | TEXT | 一句话简介 |
| description | TEXT | 详细说明 (Markdown) |
| category_id | INTEGER FK (nullable) | 分类 |
| icon_path | TEXT | 相对路径 |
| is_published | BOOLEAN | 商店可见性 |
| created_by | INTEGER FK | 创建者 user_id |
| created_at | DATETIME | |
| updated_at | DATETIME | |

#### versions — 软件版本

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | |
| software_id | INTEGER FK | 所属软件 |
| version_string | TEXT | 如 "121.0" |
| release_notes | TEXT | 发布说明 (Markdown) |
| is_published | BOOLEAN | 是否可见 |
| created_at | DATETIME | |

#### platforms — 平台字典（固定 5 条）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | |
| code | TEXT | windows/macos/ios/android/linux |
| name | TEXT | 显示名 |
| icon | TEXT | 平台图标 |
| allowed_extensions | JSON | 如 ["exe","msi"] |

**平台扩展名白名单（启动时初始化）：**

| code | name | allowed_extensions |
|---|---|---|
| windows | Windows | `["exe","msi","zip"]` |
| macos | macOS | `["dmg","pkg","zip"]` |
| ios | iOS | `["ipa"]` |
| android | Android | `["apk","apks","xapk"]` |
| linux | Linux | `["AppImage","deb","rpm","tar.gz","sh"]` |

#### package_files — 具体安装包文件

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | |
| version_id | INTEGER FK | 所属版本 |
| platform_id | INTEGER FK | 平台 |
| original_filename | TEXT | 原始文件名 |
| stored_filename | TEXT | UUID 前缀防冲突的存储名 |
| file_size | BIGINT | 字节数 |
| file_hash | TEXT | sha256 |
| arch | TEXT (nullable) | x64/arm64 等 |
| system_tags | JSON | 如 ["Win10+","x64"] |
| download_count | INTEGER | 总下载次数 |
| created_at | DATETIME | |

#### share_links — 分享链接（核心）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | |
| token | TEXT UNIQUE | nanoid（21 字符） |
| package_file_id | INTEGER FK (nullable) | 指向具体文件 |
| version_id | INTEGER FK (nullable) | 指向整版本（二选一） |
| password_hash | TEXT (nullable) | bcrypt，无密码为 NULL |
| expires_at | DATETIME (nullable) | 过期时间，NULL 为永久 |
| max_downloads | INTEGER (nullable) | 最大次数，NULL 为无限 |
| download_count | INTEGER | 已下载次数 |
| created_by | INTEGER FK | 创建者 |
| created_at | DATETIME | |

#### download_logs — 下载审计日志

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | |
| share_link_id | INTEGER FK | |
| package_file_id | INTEGER FK | |
| ip | TEXT | |
| user_agent | TEXT | |
| success | BOOLEAN | |
| created_at | DATETIME | |

### 3.3 关键设计点

1. **三层模型映射存储**：上传文件时，根据 `package_files.platform_id` 自动决定存入 `/data/files/windows/` 或其他分区，文件名格式 `{uuid}_{original_filename}`。

2. **统一分享链接机制**：
   - 每个文件/版本默认生成一条**公开链接**（无密码、永久、无限次），用于公共商店的"下载"按钮
   - 管理员可额外创建**受限链接**（设密码、有效期、最大次数），用于定向分享
   - 访客访问 `/s/{token}` 时：
     - 若有密码 → 显示验证码输入页
     - 若过期或超限 → 显示失效提示
     - 通过验证 → 后端流式转发文件 + `download_count` +1

3. **平台扩展名校验**：上传时按平台允许的扩展名校验，防止误传（如 iOS 分区拒绝 .exe）。

4. **图标存储**：软件图标存 `/data/icons/{software_id}/{uuid}.{ext}`，数据库存相对路径。

5. **下载计数**：`share_links.download_count` 记录分享链接维度；`package_files.download_count` 记录文件总下载次数。

6. **分享链接指向约束**：`share_links.package_file_id` 和 `version_id` 为二选一关系（XOR）。在应用层（`share_link_service`）强制校验：创建时必须且只能填一个。整版本分享链接在下载时由后端从 `version.package_files` 中按访客选择的平台返回文件。SQLite 不强制 CHECK 约束，由应用层保证数据一致性。

## 4. 页面与交互流程

### 4.1 前台（公开商店，访客无需登录）

| 路由 | 页面 | 说明 |
|---|---|---|
| `/` | 首页 | 顶部分类导航条 + 软件卡片网格；默认显示全部已发布软件；支持按平台筛选 Tab |
| `/category/{slug}` | 分类页 | 按分类筛选的软件卡片网格 |
| `/platform/{code}` | 平台页 | 按 windows/macos/ios/android/linux 筛选 |
| `/p/{slug}` | 软件详情页 | 软件图标 + 简介 + 详细描述 + 版本列表；每个版本展示多平台文件下载按钮（注：用 `/p/` 前缀避免与分享链接 `/s/` 冲突） |
| `/s/{share_token}` | 分享链接页 | 验证码输入（若有密码）/ 失效提示 / 直接下载 |
| `/search?q=` | 搜索页 | 按软件名、简介模糊搜索 |
| `/healthz` | 健康检查 | 返回 `{"status":"ok"}`，供 Docker healthcheck 使用 |

### 4.2 软件卡片元素

图标、名称、一句话简介、平台标签（小图标展示支持的系统）、最新版本号、"详情"按钮

### 4.3 软件详情页布局

```
┌─────────────────────────────────────┐
│  [图标]  软件名  v121.0              │
│          一句话简介                   │
│          [Windows] [macOS] [Linux]   │
├─────────────────────────────────────┤
│  详细描述 (Markdown 渲染)             │
├─────────────────────────────────────┤
│  版本历史                             │
│  ▼ v121.0 (2026-07-15)               │
│    [Windows x64] [macOS arm64]       │
│    发布说明...                        │
│  ▼ v120.0 (2026-07-01)               │
│    [Windows x64] [macOS]             │
└─────────────────────────────────────┘
```

### 4.4 分享链接流程

```
访客访问 /s/{token}
   │
   ├─ 链接已过期或超下载次数？─是→ 显示"链接已失效"页
   │
   ├─ 链接有密码？─是→ 显示验证码输入页
   │           │
   │           └─ 验证通过 → 流式下载
   │
   └─ 公开链接 → 流式下载（显示下载准备中动画）
```

### 4.5 后台（管理员登录后）

| 路由 | 页面 | 权限 |
|---|---|---|
| `/admin/login` | 登录页 | 公开 |
| `/admin` | 仪表盘 | 已登录 |
| `/admin/softwares` | 软件列表 | 已登录 |
| `/admin/softwares/new` | 新建软件 | uploader+ |
| `/admin/softwares/{id}/edit` | 编辑软件 | uploader+ |
| `/admin/softwares/{id}/versions` | 版本管理 | uploader+ |
| `/admin/softwares/{id}/versions/new` | 新建版本+上传文件 | uploader+ |
| `/admin/share-links` | 分享链接管理 | uploader+（仅看自己）；super_admin 看全部 |
| `/admin/users` | 用户管理 | super_admin only |
| `/admin/logs` | 下载日志 | super_admin only |

### 4.6 后台上传流程（HTMX 异步上传）

```
新建软件 → 填基本信息+图标 → 保存
   │
   └─ 进入软件详情 → 新建版本 → 填版本号+发布说明
           │
           └─ 选择平台 → 拖拽上传安装包
                  │（HTMX 上传进度条）
                  └─ 后端校验扩展名+大小 → 自动归位到平台分区
                         │
                         └─ 填系统标签+架构 → 保存
                                 │
                                 └─ 自动生成公开分享链接 → 商店可见
```

### 4.7 后台批量上传

- 版本管理页支持多文件并行上传（每个文件选择平台后入队）
- 上传队列展示进度、成功/失败状态
- 失败可重试

### 4.8 权限校验点

- 上传者只能编辑/删除自己创建的软件和分享链接
- 超级管理员可管理所有内容 + 用户管理 + 查看全部日志
- 路由级 + 数据级双重校验（防止上传者通过 URL 访问他人资源）

## 5. 后端模块与 API 设计

### 5.1 项目结构

```
app/
├── main.py                    # FastAPI 应用入口
├── config.py                  # 配置（环境变量加载）
├── database.py                # SQLAlchemy 引擎 + 会话
├── dependencies.py            # 公共依赖（当前用户、权限校验、DB 会话）
├── security.py                # 密码哈希、JWT、Cookie 处理
├── models/                    # SQLAlchemy ORM 模型
│   ├── __init__.py
│   ├── user.py
│   ├── category.py
│   ├── software.py
│   ├── version.py
│   ├── platform.py
│   ├── package_file.py
│   ├── share_link.py
│   └── download_log.py
├── schemas/                   # Pydantic 模型（API 入参出参）
│   └── ...
├── routers/                   # 路由分层
│   ├── public.py              # 前台页面（HTML）
│   ├── share.py               # 分享链接下载流程
│   ├── admin_auth.py          # 后台登录/登出
│   ├── admin_dashboard.py     # 仪表盘
│   ├── admin_softwares.py     # 软件管理（含版本、文件）
│   ├── admin_share_links.py   # 分享链接管理
│   ├── admin_users.py         # 用户管理
│   ├── admin_logs.py          # 下载日志
│   └── api_files.py           # 文件上传/下载 API（HTMX 调用）
├── services/                  # 业务逻辑层
│   ├── upload_service.py      # 上传、文件归位、哈希计算
│   ├── download_service.py    # 分享链接校验、流式下载、计数
│   ├── share_link_service.py  # 生成 token、密码校验、过期判定
│   └── stats_service.py       # 仪表盘统计
├── templates/                 # Jinja2 模板
│   ├── base.html
│   ├── public/                # 前台页面
│   └── admin/                 # 后台页面
├── static/                    # 静态资源（CSS/JS/图标）
└── utils/
    ├── platform.py            # 平台扩展名校验
    └── storage.py             # 文件路径、UUID 文件名
```

### 5.2 API 端点

| 方法 | 路径 | 说明 | 权限 |
|---|---|---|---|
| POST | `/admin/login` | 登录，写 Cookie | 公开 |
| POST | `/admin/logout` | 登出 | 已登录 |
| GET | `/admin/api/softwares` | 软件列表（HTMX 局部刷新） | uploader+ |
| POST | `/admin/api/softwares` | 新建软件 | uploader+ |
| PUT | `/admin/api/softwares/{id}` | 编辑软件 | uploader+（自己） |
| DELETE | `/admin/api/softwares/{id}` | 删除软件（级联删文件） | uploader+（自己）/ super_admin |
| POST | `/admin/api/softwares/{id}/versions` | 新建版本 | uploader+（自己） |
| POST | `/admin/api/versions/{id}/files` | 上传文件（multipart，HTMX） | uploader+（自己） |
| DELETE | `/admin/api/files/{id}` | 删除文件 | uploader+（自己） |
| POST | `/admin/api/share-links` | 创建分享链接 | uploader+ |
| GET | `/admin/api/share-links` | 分享链接列表 | uploader+（自己）/ super_admin |
| DELETE | `/admin/api/share-links/{id}` | 删除分享链接 | uploader+（自己）/ super_admin |
| GET | `/admin/api/users` | 用户列表 | super_admin |
| POST | `/admin/api/users` | 创建用户 | super_admin |
| PUT | `/admin/api/users/{id}` | 编辑用户/改密码 | super_admin |

### 5.3 公开下载流程 API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/s/{token}` | 分享链接页（HTMX 渲染，根据状态显示不同视图） |
| POST | `/s/{token}/verify` | 提交验证码（HTMX 局部刷新） |
| GET | `/s/{token}/download` | 流式下载文件（带计数+过期校验） |

### 5.4 流式下载实现要点

```python
# services/download_service.py 核心逻辑
async def stream_download(token: str, ...):
    link = get_share_link(token)
    # 1. 校验：未过期、未超次数、密码已验证（Cookie 标记）
    # 2. 校验文件存在
    # 3. 计数 +1（事务内更新 download_count + 写 download_logs）
    # 4. StreamingResponse 分块读取文件
    file_path = storage.file_path(platform_code, stored_filename)
    return StreamingResponse(
        file_iterator(file_path, chunk_size=64*1024),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{original_filename}"',
            "Content-Length": str(file_size),
        }
    )
```

### 5.5 密码验证机制（Cookie）

- 访客提交验证码 → 后端校验密码 → 写入短期 Cookie `verified_{token_id}=signed_value`（有效期 1 小时）
- 下载时校验 Cookie 签名，避免每次下载都要重输密码

### 5.6 配置项（环境变量）

| 变量 | 默认 | 说明 |
|---|---|---|
| `SECRET_KEY` | 启动时生成 | JWT/Cookie 签名密钥（生产应固定） |
| `ADMIN_BOOTSTRAP_USERNAME` | `admin` | 首次启动创建的超级管理员账号 |
| `ADMIN_BOOTSTRAP_PASSWORD` | `changeme` | 首次启动密码（启动后强制改） |
| `MAX_UPLOAD_SIZE_MB` | `2048` | 单文件最大上传大小 |
| `DOWNLOAD_CHUNK_SIZE` | `65536` | 流式下载分块 |
| `DATA_DIR` | `/data` | 数据根目录 |

### 5.7 首次启动引导

- 检测数据库无用户 → 用 `ADMIN_BOOTSTRAP_*` 创建一个 super_admin
- 强制首次登录后修改密码

## 6. 部署、错误处理与测试

### 6.1 Dockerfile（多阶段构建）

```dockerfile
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

FROM python:3.11-slim AS runtime
COPY --from=builder /root/.local /root/.local
WORKDIR /app
COPY app/ ./app/
ENV PATH=/root/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
VOLUME ["/data"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 6.2 docker-compose.yml

```yaml
version: "3.8"
services:
  yinshen-repo:
    build: .
    image: yinshen-repo:latest
    container_name: yinshen-repo
    restart: unless-stopped
    ports:
      - "8421:8000"
    volumes:
      - ./data/db:/data/db
      - /volume1/software_repo/files:/data/files
      - ./data/icons:/data/icons
      - ./data/config:/data/config
    environment:
      - SECRET_KEY=${SECRET_KEY:-please-change-me-in-production}
      - ADMIN_BOOTSTRAP_USERNAME=admin
      - ADMIN_BOOTSTRAP_PASSWORD=changeme123
      - MAX_UPLOAD_SIZE_MB=2048
      - DATA_DIR=/data
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/healthz')"]
      interval: 30s
      timeout: 5s
      retries: 3
```

### 6.3 关键设计点

1. **存储隔离**：容器只存数据库和图标，安装包直接落在 NAS 本地硬盘上，不进容器层
2. **单容器部署**：无需 nginx/redis 等附加组件，NAS Docker 上最轻量
3. **数据可迁移**：所有状态在 `/data` 下，备份迁移只需复制该目录

### 6.4 错误处理策略

| 场景 | 处理方式 |
|---|---|
| 上传文件超过大小限制 | HTMX 返回错误片段，前端展示"文件过大，上限 2GB" |
| 平台扩展名不匹配 | 拒绝上传，提示"iOS 分区不接受 .exe 文件" |
| 分享链接已过期/超次数 | 渲染"链接已失效"页，提供联系管理员入口 |
| 密码错误 | 返回错误片段，前端抖动验证码输入框 |
| 文件已被删除但仍存在分享链接 | 下载页显示"资源不可用"，标记 link 状态 |
| 磁盘写入失败 | 上传事务回滚，返回 500 + 详细错误日志 |
| SQLite 并发冲突 | 启用 WAL 模式 + 写操作重试 3 次 |
| 大文件流式下载中断 | 不回滚 download_count（已开始下载视为成功） |

### 6.5 安全要点

- 上传文件名严格白名单校验，防止路径穿越
- 存储文件名用 UUID 前缀，原文件名只在 `Content-Disposition` 中回显
- 分享链接 token 用 nanoid（21 字符，URL 安全）
- 管理员密码 bcrypt 哈希
- JWT Cookie 设置 `HttpOnly` + `SameSite=Lax` + `Secure`（生产）
- 防爆破：登录失败 5 次锁定 IP 15 分钟
- 文件哈希 sha256 校验，防止重复上传（可选去重）

### 6.6 测试方案

| 层级 | 范围 | 工具 |
|---|---|---|
| 单元测试 | services 层业务逻辑（上传校验、分享链接生成、密码校验、过期判定） | pytest |
| 集成测试 | API 端到端流程（登录 → 新建软件 → 上传文件 → 生成链接 → 下载） | pytest + httpx (AsyncClient) |
| 模板测试 | 关键页面渲染（首页、详情页、分享链接页各状态） | pytest + Jinja2 render |
| 前端交互 | HTMX 上传、表单校验、下载流程 | 手动验证（项目轻量，不引入 Playwright） |

### 6.7 测试覆盖关键路径

1. 完整上传到下载链路（含多平台、多版本）
2. 分享链接 4 种状态（公开/有密码/已过期/已超次数）
3. 权限边界（uploader 访问他人资源应 403）
4. 首次启动引导流程
5. 文件存储路径正确性（按平台分区）

### 6.8 测试目录结构

```
tests/
├── conftest.py            # pytest fixtures（测试 DB、客户端、登录态）
├── unit/
│   ├── test_upload_service.py
│   ├── test_share_link_service.py
│   └── test_download_service.py
├── integration/
│   ├── test_auth_flow.py
│   ├── test_software_crud.py
│   ├── test_upload_download_flow.py
│   └── test_share_link_states.py
└── fixtures/
    └── sample_files/      # 测试用的小型安装包占位文件
```

### 6.9 核心依赖（requirements.txt）

```
fastapi==0.115.*
uvicorn[standard]==0.32.*
sqlalchemy==2.0.*
pydantic==2.*
python-multipart==0.0.*
jinja2==3.1.*
itsdangerous==2.2.*       # Cookie 签名
passlib[bcrypt]==1.7.*    # 密码哈希
python-jose[cryptography]==3.3.*  # JWT
nanoid==2.*               # 分享 token
python-slugify==8.*       # 软件名 slug
pytest==8.*               # 测试
httpx==0.27.*             # 测试客户端
aiosqlite==0.20.*         # SQLite 异步支持
```

## 7. 实施阶段建议

考虑到项目规模，建议分阶段实施：

1. **阶段 1 - 基础框架**：项目骨架、配置、数据库、首次启动引导、登录/登出
2. **阶段 2 - 软件管理**：软件 CRUD、版本管理、文件上传（含平台分区）
3. **阶段 3 - 商店前台**：首页、详情页、分类/平台筛选、搜索
4. **阶段 4 - 分享链接**：链接生成、密码/有效期/次数、流式下载、计数
5. **阶段 5 - 后台完善**：分享链接管理、用户管理、下载日志、仪表盘
6. **阶段 6 - 部署打磨**：Dockerfile、docker-compose、健康检查、错误页打磨

每阶段完成后可独立验证。
