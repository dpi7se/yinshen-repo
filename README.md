# 隐神软仓 (Yinshen Software Repository)

> 开源自托管软件安装包分发商店，专为软件安装包分发设计，完全运行在 NAS Docker 上。

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11+-green.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)

## ✨ 功能特性

### 📦 分类管理
- 自动按平台分层归类：**Windows / macOS / iOS (ipa) / Android (apk) / Linux**
- 每个平台独立的扩展名白名单（exe/msi/zip、dmg/pkg、ipa、apk/xapk、AppImage/deb/rpm/tar.gz 等）
- 上传时自动归位到对应平台目录

### 🎴 卡片展示（类应用商店）
- 软件卡片网格视图
- 支持上传软件图标（png/jpg/jpeg/webp/svg/gif）
- 显示软件名、版本、简介、平台标签
- 平台/分类筛选 + 关键词搜索

### 🌐 下载权限
- **访客无需登录即可下载**
- 双角色管理后台：`super_admin`（全权限）+ `uploader`（仅操作自有软件）
- 后台批量上传、版本管理、文件管理

### 🔗 分享控制（网盘式下载）
- 每个文件上传后自动生成公开分享链接
- 可创建受限链接：**密码验证码 + 有效期 + 最大下载次数**
- 三态下载流程：验证码输入页 → 准备就绪页 → 流式下载

### 💾 存储自由
- 直接映射 NAS 本地硬盘存放安装包，**不占用容器空间**
- SQLite (WAL 模式) 轻量数据库，无独立服务进程
- 4 个独立卷：数据库 / 安装包 / 图标 / 配置

### 🛡️ 安全与审计
- JWT Cookie 认证（HttpOnly + SameSite）
- bcrypt 密码哈希
- IP 登录防爆破（5 次失败锁 15 分钟）
- itsdangerous 签名 Cookie 防伪造
- 完整下载审计日志（IP / UA / 成功失败）
- 非 root 容器用户运行

## 🧱 技术栈

| 层级 | 技术 | 说明 |
|---|---|---|
| 后端框架 | Python 3.11 + FastAPI | 异步支持、自带 OpenAPI 文档 |
| ORM | SQLAlchemy 2.0 (async) | 现代 ORM，typed Mapped |
| 数据库 | SQLite (WAL 模式) + aiosqlite | 轻量、无独立服务进程 |
| 前端渲染 | Jinja2 模板 | 服务端渲染 |
| 前端交互 | HTMX + Alpine.js | 局部刷新、轻交互，无 Node 构建 |
| 样式 | Tailwind CSS (CDN) | 实用类优先 |
| 认证 | JWT Cookie + itsdangerous | HttpOnly + SameSite |
| 部署 | Docker Compose 单服务 | 仅暴露一个端口 |
| ASGI 服务器 | Uvicorn | 生产就绪 |
| Token 生成 | nanoid (21 字符) | URL 安全 |
| 密码哈希 | passlib + bcrypt | 行业标准 |

## 🚀 快速开始

### 方式一：Docker Compose 部署（推荐）

**前置条件**：已安装 Docker 和 Docker Compose

```bash
# 1. 克隆仓库
git clone https://github.com/dpi7se/yinshen-repo.git
cd yinshen-repo

# 2. （可选）配置环境变量
cp .env.example .env
# 编辑 .env 修改默认管理员账号密码

# 3. 构建并启动
docker compose up -d --build

# 4. 访问
# 商店首页：http://localhost:8421
# 管理后台：http://localhost:8421/admin/login
```

**默认管理员账号**：
- 用户名：`admin`
- 密码：`changeme123`
- ⚠️ **首次登录后请立即修改密码**

### 方式二：本地开发运行

**前置条件**：Python 3.11+

```bash
# 1. 克隆仓库
git clone https://github.com/dpi7se/yinshen-repo.git
cd yinshen-repo

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或：.\venv\Scripts\activate  # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 设置数据目录（默认 /data，本地开发可改）
# Linux/macOS
export DATA_DIR=./data
# Windows PowerShell
$env:DATA_DIR = ".\data"

# 5. 启动
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

访问 http://localhost:8000

## 📁 项目结构

```
yinshen-repo/
├── app/                              # 应用主目录
│   ├── main.py                       # FastAPI 应用入口
│   ├── config.py                     # 环境变量配置
│   ├── database.py                   # 数据库引擎与会话管理
│   ├── dependencies.py               # FastAPI 公共依赖
│   ├── security.py                   # 密码哈希、JWT、Cookie 签名
│   │
│   ├── models/                       # ORM 模型（8 个）
│   │   ├── user.py                   # 管理员账号
│   │   ├── category.py               # 软件分类
│   │   ├── software.py               # 软件顶层实体
│   │   ├── version.py                # 软件版本
│   │   ├── platform.py               # 平台字典（含 5 平台种子）
│   │   ├── package_file.py           # 安装包文件
│   │   ├── share_link.py             # 分享链接
│   │   └── download_log.py           # 下载审计日志
│   │
│   ├── routers/                      # 路由模块（8 个）
│   │   ├── public.py                 # 商店前台：首页/详情/搜索
│   │   ├── share.py                  # 分享链接下载流程
│   │   ├── admin_auth.py             # 后台登录/登出
│   │   ├── admin_dashboard.py        # 仪表盘统计
│   │   ├── admin_softwares.py        # 软件 CRUD + 版本 + 文件上传
│   │   ├── admin_share_links.py      # 分享链接管理
│   │   ├── admin_users.py            # 用户管理（仅超管）
│   │   └── admin_logs.py             # 下载日志查看
│   │
│   ├── services/                     # 业务服务（5 个）
│   │   ├── bootstrap_service.py      # 首次启动引导
│   │   ├── upload_service.py         # 文件上传（分块+sha256）
│   │   ├── download_service.py       # 流式下载 + 计数
│   │   ├── share_link_service.py     # 链接生成与校验
│   │   └── login_rate_limiter.py     # 登录防爆破
│   │
│   ├── utils/                        # 工具函数
│   │   ├── platform.py               # 扩展名校验、路径计算
│   │   └── storage.py                # UUID 文件名、图标路径
│   │
│   ├── templates/                    # Jinja2 模板
│   │   ├── base.html                 # 前台基础模板
│   │   ├── public/                   # 公共页面（6 个）
│   │   └── admin/                    # 后台页面（8 个）
│   │
│   └── static/                       # 静态资源
│
├── docs/
│   └── superpowers/
│       └── specs/
│           └── 2026-07-19-yinshen-repo-design.md   # 设计文档
│
├── Dockerfile                        # 多阶段构建，非 root 用户
├── docker-compose.yml                # 单服务编排
├── requirements.txt                  # Python 依赖
├── .env.example                      # 环境变量示例
├── .gitignore
└── .dockerignore
```

## ⚙️ 配置说明

所有配置通过环境变量注入，见 [.env.example](.env.example)：

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `DATA_DIR` | `/data` | 数据根目录（容器内） |
| `SECRET_KEY` | 自动生成并持久化 | JWT/Cookie 签名密钥 |
| `ADMIN_BOOTSTRAP_USERNAME` | `admin` | 首次启动创建的超管用户名 |
| `ADMIN_BOOTSTRAP_PASSWORD` | `changeme123` | 首次启动创建的超管密码 |
| `MAX_UPLOAD_SIZE_MB` | `2048` | 单文件最大上传大小（MB） |
| `DOWNLOAD_CHUNK_SIZE` | `65536` | 下载流式分块大小（字节） |

### 数据卷映射（docker-compose.yml）

```yaml
volumes:
  - ./data/db:/data/db           # SQLite 数据库
  - ./data/files:/data/files     # 安装包存储（映射 NAS 本地硬盘）
  - ./data/icons:/data/icons     # 软件图标
  - ./data/config:/data/config   # 配置（含 SECRET_KEY 持久化）
```

将 `./data/files` 改为 NAS 本地硬盘的绝对路径即可不占用容器空间。

## 📖 使用指南

### 管理员快速上手

1. **登录后台**：访问 `/admin/login`，使用环境变量配置的账号登录
2. **创建软件**：软件管理 → 新建软件 → 填写名称/简介/描述 → 保存
3. **上传图标**：编辑软件页面上传 PNG/JPG 等图标
4. **创建版本**：进入版本管理 → 填写版本号 + 发布说明
5. **上传文件**：在版本下选择平台 → 上传对应安装包（自动生成公开分享链接）
6. **发布软件**：勾选"发布到商店"使访客可见

### 访客下载流程

1. 访问商店首页 `/`，浏览软件卡片
2. 点击软件卡片进入详情页 `/p/{slug}`
3. 在版本历史中点击对应平台的"下载"按钮
4. 跳转到分享链接页 `/s/{token}`
   - **公开链接**：直接显示下载准备页 → 点击"立即下载"
   - **受限链接**：输入验证码 → 显示下载准备页 → 点击"立即下载"

### 创建受限分享链接

后台 → 分享链接 → 创建分享链接：
- **分享对象**：单个文件 / 整个版本
- **验证码**：留空则无密码
- **有效期**：天数（留空 = 永久）
- **最大下载次数**：留空 = 无限
- **备注**：如"发给张三"

## 🏗️ 数据模型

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

**核心约束**：
- ShareLink 的 `package_file_id` 与 `version_id` 二选一（应用层 XOR 校验）
- Software → Version → PackageFile 三层级联删除
- 文件存储路径：`/data/files/{platform_code}/{uuid}.{ext}`

## 🐳 部署到 NAS

### 群晖 Synology

1. **安装 Container Manager**（套件中心）
2. **上传项目文件**到 NAS 任意目录，如 `/volume1/docker/yinshen-repo/`
3. **修改 docker-compose.yml** 中的卷映射：
   ```yaml
   volumes:
     - /volume1/docker/yinshen-repo/data/db:/data/db
     - /volume1/shared_software:/data/files    # NAS 共享文件夹
     - /volume1/docker/yinshen-repo/data/icons:/data/icons
     - /volume1/docker/yinshen-repo/data/config:/data/config
   ```
4. **通过 Container Manager 启动**：项目 → 新建 → 选择 docker-compose.yml
5. **端口映射**：8421 → 容器 8000

### 威联通 QNAP

1. **安装 Container Station**
2. **上传项目文件**到 `/share/Container/yinshen-repo/`
3. **通过 Container Station 的 YAML 部署**功能上传 docker-compose.yml
4. **存储映射**到 NAS 共享目录

### 通用 Linux NAS

```bash
# 直接 docker compose
cd /path/to/yinshen-repo
docker compose up -d --build
docker compose logs -f   # 查看日志
```

## 🔒 安全建议

### 生产环境务必执行

1. **修改默认管理员密码**：登录后台后立即修改
2. **设置强 SECRET_KEY**：通过环境变量注入随机字符串
   ```bash
   openssl rand -hex 32
   ```
3. **启用 HTTPS**：在反向代理（Nginx/Caddy）上配置 SSL
4. **修改 Cookie secure 配置**：将 [dependencies.py](app/dependencies.py) 中的 `secure=False` 改为 `True`
5. **限制端口暴露**：仅暴露 8421，不直接暴露 8000
6. **定期备份数据库**：`/data/db/app.db`

### 反向代理示例（Nginx）

```nginx
server {
    listen 443 ssl http2;
    server_name repo.your-domain.com;

    ssl_certificate     /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    client_max_body_size 2048M;  # 与 MAX_UPLOAD_SIZE_MB 一致

    location / {
        proxy_pass http://127.0.0.1:8421;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🛠️ 开发说明

### 数据库迁移

项目使用 `Base.metadata.create_all` 自动建表，首次启动时自动创建所有表。

如需修改 schema：
1. 修改 [app/models/](app/models/) 下的模型
2. 删除 `/data/db/app.db`（开发环境）
3. 重启应用自动重建

### 平台扩展名白名单

修改 [app/models/platform.py](app/models/platform.py) 中的 `PLATFORM_SEED`：
```python
PLATFORM_SEED = [
    {"code": "windows", "name": "Windows", "icon": "windows",
     "allowed_extensions": ["exe", "msi", "zip"]},
    # ... 添加或修改
]
```

⚠️ 修改后需删除数据库重新初始化（或手动 UPDATE platforms 表）。

### 添加新分类

目前分类管理未做后台界面，可直接通过 SQL 添加：
```sql
INSERT INTO categories (name, slug, sort_order, icon)
VALUES ('开发工具', 'dev-tools', 1, 'code');
```

## 📊 API 端点

访问 `/docs` 查看 FastAPI 自动生成的 OpenAPI 文档。

主要端点：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 商店首页（支持 ?platform=&category= 筛选） |
| GET | `/p/{slug}` | 软件详情页 |
| GET | `/search?q=` | 搜索 |
| GET | `/s/{token}` | 分享链接页 |
| POST | `/s/{token}/verify` | 提交验证码 |
| GET | `/s/{token}/download` | 流式下载 |
| GET | `/healthz` | 健康检查 |
| GET | `/admin/login` | 后台登录页 |
| POST | `/admin/login` | 登录提交 |
| GET | `/admin` | 仪表盘 |
| GET | `/admin/softwares` | 软件管理 |
| POST | `/admin/softwares` | 创建软件 |
| POST | `/admin/softwares/{id}/icon` | 上传图标 |
| GET | `/admin/softwares/{id}/versions` | 版本管理 |
| POST | `/admin/versions/{id}/files` | 上传文件 |
| GET | `/admin/share-links` | 分享链接管理 |
| GET | `/admin/users` | 用户管理（仅超管） |
| GET | `/admin/logs` | 下载日志（仅超管） |

## 📝 更新日志

### v0.1.0 (2026-07-19)

- 🎉 首次发布
- 完整的软件分发商店功能
- 5 平台支持（Windows/macOS/iOS/Android/Linux）
- 卡片式应用商店前台
- 多管理员后台（super_admin + uploader）
- 网盘式分享链接（密码/有效期/下载次数）
- Docker 一键部署

## 📄 开源协议

本项目采用 [MIT License](LICENSE) 开源协议。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request。

## 📞 相关链接

- **仓库地址**：https://github.com/dpi7se/yinshen-repo
- **问题反馈**：https://github.com/dpi7se/yinshen-repo/issues
- **设计文档**：[docs/superpowers/specs/2026-07-19-yinshen-repo-design.md](docs/superpowers/specs/2026-07-19-yinshen-repo-design.md)

---

<div align="center">
  <sub>Built with ❤️ by 隐神软仓</sub>
</div>
