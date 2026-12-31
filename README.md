# 项目部知识沉淀与模板管理 Web 应用 MVP

当前版本：`v0.1.0`

本项目是基于《项目部知识沉淀与模板管理 Web 应用需求描述》实现的首版 MVP，用于项目部内部资料、项目经验、标准模板和成果物的沉淀与复用。

## 中文说明

### 已实现范围

- 登录与角色区分：管理员、部门成员。
- 首页：最近更新、我的收藏、热门浏览、热门下载、快捷入口。
- 资料库：上传、编辑、删除、筛选、详情、下载、版本、评论、收藏、浏览/下载统计。
- 项目库：创建、编辑、删除、筛选、项目资料包、评论、收藏、浏览统计。
- 模板库：上传、编辑、删除、筛选、详情、下载、版本、评论、收藏、浏览/下载统计。
- 我的收藏、我的上传。
- 后台管理：用户管理、行业标签、阶段/场景、资料类型、模板分类、项目资料角色、操作日志。
- 本地 SQLite 数据库与本机文件目录存储。
- Docker / Docker Compose 部署。

### 本地运行

本地运行不需要安装额外依赖，使用 Python 标准库即可。

```bash
python3 app/server.py
```

访问地址：

```text
http://127.0.0.1:8000
```

默认账号：

- 管理员：`admin` / `admin123`

### Docker 部署

前提：本机或服务器已安装 Docker Desktop / Docker Engine，并能正常执行 `docker compose`。

1. 克隆项目：

```bash
git clone https://github.com/resolution1991/project-knowledge.git
cd project-knowledge
```

2. 构建并启动服务：

```bash
docker compose up --build -d
```

3. 查看容器状态：

```bash
docker compose ps
```

4. 访问服务：

```text
http://127.0.0.1:8000
```

如果在局域网内访问，请将 `127.0.0.1` 替换为部署机器的局域网 IP：

```text
http://部署机器IP:8000
```

5. 停止服务：

```bash
docker compose down
```

### 数据位置与备份

Docker Compose 已将容器内 `/app/data` 映射到项目目录下的 `./data`：

- 数据库：`data/app.db`
- 上传文件：`data/uploads/`

这两个位置是 MVP 阶段最重要的备份对象。迁移到另一台机器时，保留代码仓库并复制 `data/` 目录即可带走业务数据和上传文件。

### 版本升级

当前 Docker 配置偏向稳定部署，不是热更新模式。代码更新后建议按以下方式升级：

```bash
git pull
docker compose up --build -d
```

`data/` 目录通过本机卷挂载保留，正常升级不会删除数据库和上传文件。升级前建议先备份 `data/`。

### 当前边界

MVP 暂不做全文检索、在线编辑、复杂在线预览、审核流程、评分推荐、移动端适配和商务用户开放。文件上传大小和类型未做严格限制，正式推广前建议补充上传限制、回收站、备份恢复、权限细分和部署安全配置。

## English

Current version: `v0.1.0`

This project is the first MVP implementation of the Project Department Knowledge and Template Management Web Application. It is designed for internal use by a project department to collect, manage, and reuse project materials, project experience, standard templates, and deliverables.

### Implemented Scope

- Login and role distinction: administrator and department member.
- Home page: latest updates, my favorites, popular views, popular downloads, and quick actions.
- Material library: upload, edit, delete, filter, detail view, download, versioning, comments, favorites, view/download statistics.
- Project library: create, edit, delete, filter, project material package, comments, favorites, view statistics.
- Template library: upload, edit, delete, filter, detail view, download, versioning, comments, favorites, view/download statistics.
- My favorites and my uploads.
- Basic admin panel: users, industry tags, phases/scenarios, material types, template categories, project material roles, and operation logs.
- Local SQLite database and local file storage.
- Docker / Docker Compose deployment.

### Run Locally

The local version only uses the Python standard library.

```bash
python3 app/server.py
```

Open:

```text
http://127.0.0.1:8000
```

Default accounts:

- Administrator: `admin` / `admin123`

### Deploy With Docker

Prerequisite: Docker Desktop or Docker Engine is installed and `docker compose` works on the target machine.

1. Clone the repository:

```bash
git clone https://github.com/resolution1991/project-knowledge.git
cd project-knowledge
```

2. Build and start the service:

```bash
docker compose up --build -d
```

3. Check container status:

```bash
docker compose ps
```

4. Open the application:

```text
http://127.0.0.1:8000
```

For LAN access, replace `127.0.0.1` with the LAN IP address of the deployment machine:

```text
http://DEPLOYMENT_MACHINE_IP:8000
```

5. Stop the service:

```bash
docker compose down
```

### Data Storage and Backup

Docker Compose maps `/app/data` inside the container to `./data` in the project directory:

- Database: `data/app.db`
- Uploaded files: `data/uploads/`

These two locations are the primary backup targets for the MVP. To migrate to another machine, keep the repository and copy the `data/` directory.

### Upgrade

The current Docker setup is for stable deployment, not hot reload. After code updates, use:

```bash
git pull
docker compose up --build -d
```

The `data/` directory is mounted as a host volume, so the database and uploaded files are preserved during normal upgrades. Backing up `data/` before an upgrade is recommended.

### Current Limitations

The MVP does not include full-text search, online editing, advanced online preview, approval workflow, scoring/recommendation, mobile adaptation, or business-user access. File upload size and file type restrictions are not yet strict. Before wider production use, upload restrictions, recycle bin, backup/restore, finer permission controls, and deployment security settings should be added.

## 许可证

本项目中由维护者享有版权的原创内容采用 [MIT + NO CLAUDE（MITNC-1.0）](LICENSE) 许可。维护者不授权 Anthropic 及协议第 2 条定义的其他排除方抓取、训练或以其他方式使用这些内容。第三方代码、字体、数据及其他材料沿用各自的许可。
