#!/usr/bin/env python3
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import shutil
import sqlite3
import urllib.parse
import uuid
import warnings
from datetime import datetime
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    import cgi


BASE_DIR = Path(__file__).resolve().parents[1]
PUBLIC_DIR = BASE_DIR / "public"
DATA_DIR = Path(os.environ.get("APP_DATA_DIR", BASE_DIR / "data")).resolve()
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "app.db"
SESSION_COOKIE = "mvp_session"
DEFAULT_USER_PASSWORD = "changeme123"
SESSIONS = {}


def now():
    return datetime.now().isoformat(timespec="seconds")


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def row_to_dict(row):
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120000)
    return f"{salt}:{digest.hex()}"


def verify_password(password, stored):
    if not stored or ":" not in stored:
        return False
    salt, expected = stored.split(":", 1)
    actual = hash_password(password, salt).split(":", 1)[1]
    return hmac.compare_digest(actual, expected)


def execute(conn, sql, params=()):
    cur = conn.execute(sql, params)
    conn.commit()
    return cur


def query(conn, sql, params=()):
    return [row_to_dict(row) for row in conn.execute(sql, params).fetchall()]


def query_one(conn, sql, params=()):
    return row_to_dict(conn.execute(sql, params).fetchone())


def slug_filename(name):
    name = Path(name or "upload").name
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", name).strip(" .")
    return name or "upload"


def maybe_int(value):
    if value in (None, "", "null", "undefined"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def save_uploaded_file(file_item):
    if file_item is None or not getattr(file_item, "filename", None):
        return None
    original_name = slug_filename(file_item.filename)
    month_dir = UPLOAD_DIR / datetime.now().strftime("%Y%m")
    month_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{original_name}"
    destination = month_dir / stored_name
    with destination.open("wb") as out:
        shutil.copyfileobj(file_item.file, out)
    return {
        "file_name": original_name,
        "file_path": str(destination.relative_to(DATA_DIR)),
        "file_size": destination.stat().st_size,
        "file_ext": Path(original_name).suffix.lstrip(".").lower() or "link",
    }


def next_version(current):
    try:
        return f"{float(current) + 0.1:.1f}"
    except (TypeError, ValueError):
        return "1.1"


def visibility_clause(alias, owner_col, user):
    if user["role"] == "admin":
        return "1 = 1", []
    return f"({alias}.visibility != 'only_me' OR {alias}.{owner_col} = ?)", [user["id"]]


def can_edit(owner_id, user):
    return user["role"] == "admin" or int(owner_id) == int(user["id"])


def log_action(conn, user_id, action, target_type=None, target_id=None, detail=""):
    execute(
        conn,
        """
        INSERT INTO operation_logs(user_id, action, target_type, target_id, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, action, target_type, target_id, detail, now()),
    )


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    conn = db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'member')),
            status TEXT NOT NULL DEFAULT 'active',
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            name TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            UNIQUE(type, name)
        );

        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            customer TEXT,
            industry_id INTEGER,
            stage_id INTEGER,
            source_type TEXT,
            summary TEXT,
            key_needs TEXT,
            project_time TEXT,
            members TEXT,
            tags TEXT,
            review TEXT,
            visibility TEXT NOT NULL DEFAULT 'department',
            creator_id INTEGER NOT NULL,
            views INTEGER NOT NULL DEFAULT 0,
            favorite_count INTEGER NOT NULL DEFAULT 0,
            deleted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            material_type_id INTEGER,
            project_id INTEGER,
            stage_id INTEGER,
            industry_id INTEGER,
            role_id INTEGER,
            scenario TEXT,
            summary TEXT,
            tags TEXT,
            file_name TEXT,
            file_path TEXT,
            file_size INTEGER,
            file_ext TEXT,
            link TEXT,
            uploader_id INTEGER NOT NULL,
            current_version TEXT NOT NULL DEFAULT '1.0',
            visibility TEXT NOT NULL DEFAULT 'department',
            views INTEGER NOT NULL DEFAULT 0,
            downloads INTEGER NOT NULL DEFAULT 0,
            favorite_count INTEGER NOT NULL DEFAULT 0,
            deleted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS material_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER NOT NULL,
            version_no TEXT NOT NULL,
            note TEXT,
            file_name TEXT,
            file_path TEXT,
            file_size INTEGER,
            link TEXT,
            uploader_id INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category_id INTEGER,
            stage_id INTEGER,
            industry_id INTEGER,
            scenario TEXT,
            summary TEXT,
            tags TEXT,
            file_name TEXT,
            file_path TEXT,
            file_size INTEGER,
            file_ext TEXT,
            link TEXT,
            uploader_id INTEGER NOT NULL,
            current_version TEXT NOT NULL DEFAULT '1.0',
            visibility TEXT NOT NULL DEFAULT 'department',
            views INTEGER NOT NULL DEFAULT 0,
            downloads INTEGER NOT NULL DEFAULT 0,
            favorite_count INTEGER NOT NULL DEFAULT 0,
            deleted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS template_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_id INTEGER NOT NULL,
            version_no TEXT NOT NULL,
            note TEXT,
            file_name TEXT,
            file_path TEXT,
            file_size INTEGER,
            link TEXT,
            uploader_id INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_type TEXT NOT NULL,
            target_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            deleted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_type TEXT NOT NULL,
            target_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(target_type, target_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS operation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id INTEGER,
            detail TEXT,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()
    if query_one(conn, "SELECT COUNT(*) AS c FROM users")["c"] == 0:
        seed(conn)
    conn.close()


def seed_category(conn, category_type, values):
    for index, value in enumerate(values, start=1):
        execute(
            conn,
            """
            INSERT OR IGNORE INTO categories(type, name, sort_order, active, created_at)
            VALUES (?, ?, ?, 1, ?)
            """,
            (category_type, value, index, now()),
        )


def category_id(conn, category_type, name):
    row = query_one(conn, "SELECT id FROM categories WHERE type = ? AND name = ?", (category_type, name))
    return row["id"] if row else None


def seed(conn):
    execute(
        conn,
        """
        INSERT INTO users(username, display_name, role, status, password_hash, created_at)
        VALUES (?, ?, ?, 'active', ?, ?)
        """,
        ("admin", "系统管理员", "admin", hash_password("admin123"), now()),
    )

    seed_category(conn, "industry", ["政企数字化", "交通出行", "能源充电", "园区治理", "教育培训", "通用"])
    seed_category(
        conn,
        "stage",
        [
            "线索 / 机会阶段",
            "售前交流阶段",
            "需求调研阶段",
            "方案设计阶段",
            "立项 / 投标阶段",
            "实施交付阶段",
            "验收 / 交付阶段",
            "复盘总结阶段",
            "模拟方案 / 研究方案",
        ],
    )
    seed_category(
        conn,
        "material_type",
        [
            "行业案例",
            "方案文档",
            "功能清单",
            "汇报 PPT",
            "原型图 / 原型链接",
            "流程图 / 架构图",
            "竞品研究",
            "复盘材料",
            "会议纪要",
            "其他资料",
        ],
    )
    seed_category(
        conn,
        "template_category",
        [
            "需求调研记录模板",
            "需求说明 / 功能清单模板",
            "方案框架模板",
            "PPT 汇报模板",
            "会议纪要模板",
            "任务清单模板",
            "风险清单模板",
            "项目复盘模板",
            "对外材料检查表",
            "原型说明模板",
            "流程图 / 架构图模板或规范",
        ],
    )
    seed_category(
        conn,
        "material_role",
        ["方案文档", "汇报 PPT", "功能清单", "原型图", "流程图 / 架构图", "会议纪要", "验收 / 交付材料", "复盘材料"],
    )

    admin_id = query_one(conn, "SELECT id FROM users WHERE username = 'admin'")["id"]
    industry = category_id(conn, "industry", "通用")
    stage = category_id(conn, "stage", "方案设计阶段")
    material_type = category_id(conn, "material_type", "方案文档")
    template_category = category_id(conn, "template_category", "需求说明 / 功能清单模板")
    created = now()
    cur = execute(
        conn,
        """
        INSERT INTO projects(
            name, customer, industry_id, stage_id, source_type, summary, key_needs,
            project_time, members, tags, review, visibility, creator_id, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'department', ?, ?, ?)
        """,
        (
            "项目部工作方法建设",
            "项目部内部",
            industry,
            stage,
            "行业研究方案",
            "围绕知识沉淀、模板管理和项目资料包复用形成内部方法资产。",
            "先完成资料上传、项目资料包、模板库和后台字典维护的基础闭环。",
            "2026-06",
            "项目部",
            "工作方法,知识沉淀",
            "重点围绕资料沉淀流程、模板管理和项目资料复用开展试运行。",
            admin_id,
            created,
            created,
        ),
    )
    project_id = cur.lastrowid

    source_doc = BASE_DIR / "项目部知识沉淀与模板管理Web应用需求描述.md"
    upload_info = {"file_name": None, "file_path": None, "file_size": None, "file_ext": "md"}
    if source_doc.exists():
        seed_dir = UPLOAD_DIR / "seed"
        seed_dir.mkdir(parents=True, exist_ok=True)
        target = seed_dir / source_doc.name
        if not target.exists():
            shutil.copy(source_doc, target)
        upload_info = {
            "file_name": source_doc.name,
            "file_path": str(target.relative_to(DATA_DIR)),
            "file_size": target.stat().st_size,
            "file_ext": "md",
        }
    cur = execute(
        conn,
        """
        INSERT INTO materials(
            title, material_type_id, project_id, stage_id, industry_id, scenario, summary,
            tags, file_name, file_path, file_size, file_ext, link, uploader_id,
            current_version, visibility, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', 'department', ?, ?)
        """,
        (
            "项目部知识沉淀与模板管理 Web 应用需求描述",
            material_type,
            project_id,
            stage,
            industry,
            "需求说明",
            "本系统的背景、目标、范围、页面、流程、字段和部署要求。",
            "需求描述,模板管理",
            upload_info["file_name"],
            upload_info["file_path"],
            upload_info["file_size"],
            upload_info["file_ext"],
            "",
            admin_id,
            created,
            created,
        ),
    )
    material_id = cur.lastrowid
    execute(
        conn,
        """
        INSERT INTO material_versions(material_id, version_no, note, file_name, file_path, file_size, link, uploader_id, created_at)
        VALUES (?, '1.0', ?, ?, ?, ?, '', ?, ?)
        """,
        (material_id, "需求文档", upload_info["file_name"], upload_info["file_path"], upload_info["file_size"], admin_id, created),
    )
    template_path = UPLOAD_DIR / "seed" / "功能清单模板.md"
    template_path.parent.mkdir(parents=True, exist_ok=True)
    if not template_path.exists():
        template_path.write_text("# 功能清单模板\n\n- 模块\n- 功能点\n- 用户角色\n- 输入输出\n- 验收口径\n", encoding="utf-8")
    cur = execute(
        conn,
        """
        INSERT INTO templates(
            name, category_id, stage_id, industry_id, scenario, summary, tags,
            file_name, file_path, file_size, file_ext, link, uploader_id,
            current_version, visibility, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'md', '', ?, '1.0', 'department', ?, ?)
        """,
        (
            "功能清单模板",
            template_category,
            stage,
            industry,
            "需求拆解、立项前评审",
            "用于把零散需求整理为模块、功能点和验收口径。",
            "功能清单,需求拆解,验收口径",
            "功能清单模板.md",
            str(template_path.relative_to(DATA_DIR)),
            template_path.stat().st_size,
            admin_id,
            created,
            created,
        ),
    )
    template_id = cur.lastrowid
    execute(
        conn,
        """
        INSERT INTO template_versions(template_id, version_no, note, file_name, file_path, file_size, link, uploader_id, created_at)
        VALUES (?, '1.0', '模板文件', ?, ?, ?, '', ?, ?)
        """,
        (template_id, "功能清单模板.md", str(template_path.relative_to(DATA_DIR)), template_path.stat().st_size, admin_id, created),
    )
    log_action(conn, admin_id, "初始化系统", "system", None, "创建基础用户、字典和初始资料")


class Handler(BaseHTTPRequestHandler):
    server_version = "ProjectKnowledge/0.1"

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PUT(self):
        self.route("PUT")

    def do_DELETE(self):
        self.route("DELETE")

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin", "*"))
        self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
        self.end_headers()

    def route(self, method):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/"):
            try:
                self.route_api(method, path, urllib.parse.parse_qs(parsed.query))
            except HTTPError as exc:
                self.send_json({"error": exc.message}, exc.status)
            except Exception as exc:
                self.send_json({"error": f"服务器错误：{exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)
            return
        self.serve_static(path)

    def route_api(self, method, path, params):
        segments = [urllib.parse.unquote(part) for part in path.strip("/").split("/")]
        if method == "POST" and segments == ["api", "login"]:
            return self.login()
        if method == "POST" and segments == ["api", "logout"]:
            return self.logout()

        user = self.require_user()
        if method == "GET" and segments == ["api", "me"]:
            return self.send_json({"user": public_user(user)})
        if method == "PUT" and segments == ["api", "profile"]:
            return self.send_json({"user": update_profile(user, self.read_json())})
        if method == "GET" and segments == ["api", "catalogs"]:
            return self.send_json(get_catalogs())
        if method == "GET" and segments == ["api", "dashboard"]:
            return self.send_json(get_dashboard(user))
        if method == "GET" and segments == ["api", "my", "favorites"]:
            return self.send_json({"items": list_my_favorites(user)})
        if method == "GET" and segments == ["api", "my", "uploads"]:
            return self.send_json(get_my_uploads(user))

        if len(segments) >= 2 and segments[1] == "projects":
            return self.projects(method, segments, params, user)
        if len(segments) >= 2 and segments[1] == "materials":
            return self.materials(method, segments, params, user)
        if len(segments) >= 2 and segments[1] == "templates":
            return self.templates(method, segments, params, user)
        if len(segments) >= 2 and segments[1] == "users":
            return self.users(method, segments, user)
        if len(segments) >= 2 and segments[1] == "categories":
            return self.categories(method, segments, user)
        if method == "GET" and segments == ["api", "admin", "logs"]:
            require_admin(user)
            return self.send_json({"logs": list_logs()})
        raise HTTPError(HTTPStatus.NOT_FOUND, "接口不存在")

    def projects(self, method, segments, params, user):
        if len(segments) == 2 and method == "GET":
            return self.send_json({"projects": list_projects(user, params)})
        if len(segments) == 2 and method == "POST":
            data = self.read_json()
            return self.send_json({"project": create_project(user, data)}, HTTPStatus.CREATED)
        if len(segments) >= 3:
            project_id = int(segments[2])
            if len(segments) == 3 and method == "GET":
                return self.send_json({"project": get_project(user, project_id, increment=True)})
            if len(segments) == 3 and method == "PUT":
                return self.send_json({"project": update_project(user, project_id, self.read_json())})
            if len(segments) == 3 and method == "DELETE":
                delete_project(user, project_id)
                return self.send_json({"ok": True})
            if len(segments) == 4 and segments[3] == "favorite" and method == "POST":
                return self.send_json(toggle_favorite(user, "project", project_id))
            if len(segments) == 4 and segments[3] == "comments" and method == "POST":
                return self.send_json({"comment": create_comment(user, "project", project_id, self.read_json())}, HTTPStatus.CREATED)
        raise HTTPError(HTTPStatus.NOT_FOUND, "项目接口不存在")

    def materials(self, method, segments, params, user):
        if len(segments) == 2 and method == "GET":
            return self.send_json({"materials": list_materials(user, params)})
        if len(segments) == 2 and method == "POST":
            fields, files = self.read_form()
            return self.send_json({"material": create_material(user, fields, files)}, HTTPStatus.CREATED)
        if len(segments) >= 3:
            material_id = int(segments[2])
            if len(segments) == 3 and method == "GET":
                return self.send_json({"material": get_material(user, material_id, increment=True)})
            if len(segments) == 3 and method == "PUT":
                fields, files = self.read_form()
                return self.send_json({"material": update_material(user, material_id, fields, files)})
            if len(segments) == 3 and method == "DELETE":
                delete_material(user, material_id)
                return self.send_json({"ok": True})
            if len(segments) == 4 and segments[3] == "download" and method == "GET":
                return self.download_material(user, material_id)
            if len(segments) == 4 and segments[3] == "favorite" and method == "POST":
                return self.send_json(toggle_favorite(user, "material", material_id))
            if len(segments) == 4 and segments[3] == "comments" and method == "POST":
                return self.send_json({"comment": create_comment(user, "material", material_id, self.read_json())}, HTTPStatus.CREATED)
            if len(segments) == 4 and segments[3] == "versions" and method == "POST":
                fields, files = self.read_form()
                return self.send_json({"material": add_material_version(user, material_id, fields, files)}, HTTPStatus.CREATED)
        raise HTTPError(HTTPStatus.NOT_FOUND, "资料接口不存在")

    def templates(self, method, segments, params, user):
        if len(segments) == 2 and method == "GET":
            return self.send_json({"templates": list_templates(user, params)})
        if len(segments) == 2 and method == "POST":
            fields, files = self.read_form()
            return self.send_json({"template": create_template(user, fields, files)}, HTTPStatus.CREATED)
        if len(segments) >= 3:
            template_id = int(segments[2])
            if len(segments) == 3 and method == "GET":
                return self.send_json({"template": get_template(user, template_id, increment=True)})
            if len(segments) == 3 and method == "PUT":
                fields, files = self.read_form()
                return self.send_json({"template": update_template(user, template_id, fields, files)})
            if len(segments) == 3 and method == "DELETE":
                delete_template(user, template_id)
                return self.send_json({"ok": True})
            if len(segments) == 4 and segments[3] == "download" and method == "GET":
                return self.download_template(user, template_id)
            if len(segments) == 4 and segments[3] == "favorite" and method == "POST":
                return self.send_json(toggle_favorite(user, "template", template_id))
            if len(segments) == 4 and segments[3] == "comments" and method == "POST":
                return self.send_json({"comment": create_comment(user, "template", template_id, self.read_json())}, HTTPStatus.CREATED)
            if len(segments) == 4 and segments[3] == "versions" and method == "POST":
                fields, files = self.read_form()
                return self.send_json({"template": add_template_version(user, template_id, fields, files)}, HTTPStatus.CREATED)
        raise HTTPError(HTTPStatus.NOT_FOUND, "模板接口不存在")

    def users(self, method, segments, user):
        require_admin(user)
        if len(segments) == 2 and method == "GET":
            return self.send_json({"users": list_users()})
        if len(segments) == 2 and method == "POST":
            return self.send_json({"user": create_user(user, self.read_json())}, HTTPStatus.CREATED)
        if len(segments) == 3 and method == "PUT":
            return self.send_json({"user": update_user(user, int(segments[2]), self.read_json())})
        if len(segments) == 3 and method == "DELETE":
            return self.send_json({"user": set_user_status(user, int(segments[2]), "inactive")})
        raise HTTPError(HTTPStatus.NOT_FOUND, "用户接口不存在")

    def categories(self, method, segments, user):
        require_admin(user)
        if len(segments) < 3:
            raise HTTPError(HTTPStatus.NOT_FOUND, "字典类型缺失")
        category_type = segments[2]
        if len(segments) == 3 and method == "GET":
            return self.send_json({"items": list_categories(category_type, include_inactive=True)})
        if len(segments) == 3 and method == "POST":
            return self.send_json({"item": create_category(user, category_type, self.read_json())}, HTTPStatus.CREATED)
        if len(segments) == 4 and method == "PUT":
            return self.send_json({"item": update_category(user, int(segments[3]), self.read_json())})
        if len(segments) == 4 and method == "DELETE":
            return self.send_json({"item": disable_category(user, int(segments[3]))})
        raise HTTPError(HTTPStatus.NOT_FOUND, "字典接口不存在")

    def login(self):
        data = self.read_json()
        conn = db()
        user = query_one(conn, "SELECT * FROM users WHERE username = ?", (data.get("username", ""),))
        if not user or user["status"] != "active" or not verify_password(data.get("password", ""), user["password_hash"]):
            raise HTTPError(HTTPStatus.UNAUTHORIZED, "用户名或密码错误")
        token = secrets.token_urlsafe(32)
        SESSIONS[token] = user["id"]
        log_action(conn, user["id"], "用户登录", "user", user["id"], user["username"])
        conn.close()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Set-Cookie", f"{SESSION_COOKIE}={token}; Path=/; SameSite=Lax; HttpOnly")
        self.end_headers()
        self.wfile.write(json.dumps({"user": public_user(user)}, ensure_ascii=False).encode("utf-8"))

    def logout(self):
        cookie = self.get_cookie()
        if cookie in SESSIONS:
            del SESSIONS[cookie]
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Set-Cookie", f"{SESSION_COOKIE}=; Path=/; Max-Age=0; SameSite=Lax; HttpOnly")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def require_user(self):
        token = self.get_cookie()
        user_id = SESSIONS.get(token)
        if not user_id:
            raise HTTPError(HTTPStatus.UNAUTHORIZED, "请先登录")
        conn = db()
        user = query_one(conn, "SELECT * FROM users WHERE id = ? AND status = 'active'", (user_id,))
        conn.close()
        if not user:
            raise HTTPError(HTTPStatus.UNAUTHORIZED, "登录已失效")
        return user

    def get_cookie(self):
        raw = self.headers.get("Cookie", "")
        cookies = SimpleCookie()
        cookies.load(raw)
        morsel = cookies.get(SESSION_COOKIE)
        return morsel.value if morsel else None

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        body = self.rfile.read(length).decode("utf-8")
        return json.loads(body or "{}")

    def read_form(self):
        content_type = self.headers.get("Content-Type", "")
        if content_type.startswith("multipart/form-data"):
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": content_type,
                    "CONTENT_LENGTH": self.headers.get("Content-Length", "0"),
                },
                keep_blank_values=True,
            )
            fields = {}
            files = {}
            for key in form:
                item = form[key]
                if isinstance(item, list):
                    item = item[0]
                if getattr(item, "filename", None):
                    files[key] = item
                else:
                    fields[key] = item.value
            return fields, files
        if content_type.startswith("application/json"):
            return self.read_json(), {}
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        parsed = urllib.parse.parse_qs(body)
        return {key: values[0] for key, values in parsed.items()}, {}

    def send_json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_static(self, path):
        if path == "/":
            target = PUBLIC_DIR / "index.html"
        else:
            target = (PUBLIC_DIR / path.lstrip("/")).resolve()
        try:
            target.relative_to(PUBLIC_DIR.resolve())
        except ValueError:
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        if not target.exists() or target.is_dir():
            target = PUBLIC_DIR / "index.html"
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, relative_path, file_name):
        full_path = (DATA_DIR / relative_path).resolve()
        try:
            full_path.relative_to(DATA_DIR)
        except ValueError:
            raise HTTPError(HTTPStatus.FORBIDDEN, "文件路径无效")
        if not full_path.exists():
            raise HTTPError(HTTPStatus.NOT_FOUND, "文件不存在")
        content_type = mimetypes.guess_type(file_name or full_path.name)[0] or "application/octet-stream"
        encoded = urllib.parse.quote(file_name or full_path.name)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(full_path.stat().st_size))
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded}")
        self.end_headers()
        with full_path.open("rb") as src:
            shutil.copyfileobj(src, self.wfile)

    def download_material(self, user, material_id):
        material = get_material(user, material_id, increment=False)
        conn = db()
        execute(conn, "UPDATE materials SET downloads = downloads + 1 WHERE id = ?", (material_id,))
        log_action(conn, user["id"], "下载资料", "material", material_id, material["title"])
        conn.close()
        if material.get("file_path"):
            return self.send_file(material["file_path"], material.get("file_name"))
        if material.get("link"):
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", material["link"])
            self.end_headers()
            return
        raise HTTPError(HTTPStatus.NOT_FOUND, "该资料没有可下载文件或链接")

    def download_template(self, user, template_id):
        template = get_template(user, template_id, increment=False)
        conn = db()
        execute(conn, "UPDATE templates SET downloads = downloads + 1 WHERE id = ?", (template_id,))
        log_action(conn, user["id"], "下载模板", "template", template_id, template["name"])
        conn.close()
        if template.get("file_path"):
            return self.send_file(template["file_path"], template.get("file_name"))
        if template.get("link"):
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", template["link"])
            self.end_headers()
            return
        raise HTTPError(HTTPStatus.NOT_FOUND, "该模板没有可下载文件或链接")


class HTTPError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message
        super().__init__(message)


def require_admin(user):
    if user["role"] != "admin":
        raise HTTPError(HTTPStatus.FORBIDDEN, "需要管理员权限")


def public_user(user):
    return {
        "id": user["id"],
        "username": user["username"],
        "displayName": user["display_name"],
        "role": user["role"],
        "status": user["status"],
        "createdAt": user["created_at"],
    }


def get_catalogs():
    return {
        "industries": list_categories("industry"),
        "stages": list_categories("stage"),
        "materialTypes": list_categories("material_type"),
        "templateCategories": list_categories("template_category"),
        "materialRoles": list_categories("material_role"),
        "sourceTypes": ["真实项目", "售前机会", "模拟方案", "行业研究方案"],
        "visibility": [
            {"value": "only_me", "label": "仅自己可见"},
            {"value": "department", "label": "部门内可见"},
            {"value": "public", "label": "公开"},
        ],
        "users": list_users(),
    }


def list_categories(category_type, include_inactive=False):
    conn = db()
    where = "type = ?"
    params = [category_type]
    if not include_inactive:
        where += " AND active = 1"
    items = query(conn, f"SELECT * FROM categories WHERE {where} ORDER BY sort_order, id", params)
    conn.close()
    return items


def get_dashboard(user):
    conn = db()
    p_clause, p_params = visibility_clause("p", "creator_id", user)
    m_clause, m_params = visibility_clause("m", "uploader_id", user)
    t_clause, t_params = visibility_clause("t", "uploader_id", user)
    stats = {
        "projects": query_one(conn, f"SELECT COUNT(*) AS c FROM projects p WHERE p.deleted = 0 AND {p_clause}", p_params)["c"],
        "materials": query_one(conn, f"SELECT COUNT(*) AS c FROM materials m WHERE m.deleted = 0 AND {m_clause}", m_params)["c"],
        "templates": query_one(conn, f"SELECT COUNT(*) AS c FROM templates t WHERE t.deleted = 0 AND {t_clause}", t_params)["c"],
        "favorites": query_one(conn, "SELECT COUNT(*) AS c FROM favorites WHERE user_id = ?", (user["id"],))["c"],
    }
    recent = []
    for item in list_projects(user, {"limit": ["4"]}):
        recent.append({"type": "project", "id": item["id"], "title": item["name"], "meta": item.get("stage_name"), "updatedAt": item["updated_at"]})
    for item in list_materials(user, {"limit": ["4"]}):
        recent.append({"type": "material", "id": item["id"], "title": item["title"], "meta": item.get("type_name"), "updatedAt": item["updated_at"]})
    for item in list_templates(user, {"limit": ["4"]}):
        recent.append({"type": "template", "id": item["id"], "title": item["name"], "meta": item.get("category_name"), "updatedAt": item["updated_at"]})
    recent = sorted(recent, key=lambda item: item["updatedAt"], reverse=True)[:8]
    favorites = list_my_favorites(user)[:6]
    hot_views = []
    hot_downloads = []
    for item in list_materials(user, {"sort": ["views"], "limit": ["5"]}):
        hot_views.append({"type": "material", "id": item["id"], "title": item["title"], "count": item["views"]})
    for item in list_templates(user, {"sort": ["downloads"], "limit": ["5"]}):
        hot_downloads.append({"type": "template", "id": item["id"], "title": item["name"], "count": item["downloads"]})
    conn.close()
    return {"stats": stats, "recent": recent, "favorites": favorites, "hotViews": hot_views, "hotDownloads": hot_downloads}


def list_projects(user, params):
    conn = db()
    clause, values = visibility_clause("p", "creator_id", user)
    where = ["p.deleted = 0", clause]
    q = (params.get("q") or [""])[0].strip()
    if q:
        like = f"%{q}%"
        where.append("(p.name LIKE ? OR p.customer LIKE ? OR p.summary LIKE ? OR p.key_needs LIKE ? OR p.tags LIKE ?)")
        values.extend([like, like, like, like, like])
    for key, column in {"industry": "p.industry_id", "stage": "p.stage_id"}.items():
        value = maybe_int((params.get(key) or [""])[0])
        if value:
            where.append(f"{column} = ?")
            values.append(value)
    source_type = (params.get("sourceType") or [""])[0]
    if source_type:
        where.append("p.source_type = ?")
        values.append(source_type)
    limit = int((params.get("limit") or ["50"])[0])
    rows = query(
        conn,
        f"""
        SELECT p.*, i.name AS industry_name, s.name AS stage_name, u.display_name AS creator_name
        FROM projects p
        LEFT JOIN categories i ON p.industry_id = i.id
        LEFT JOIN categories s ON p.stage_id = s.id
        LEFT JOIN users u ON p.creator_id = u.id
        WHERE {' AND '.join(where)}
        ORDER BY p.updated_at DESC
        LIMIT ?
        """,
        values + [limit],
    )
    conn.close()
    return rows


def project_base(conn, project_id, user):
    clause, values = visibility_clause("p", "creator_id", user)
    project = query_one(
        conn,
        f"""
        SELECT p.*, i.name AS industry_name, s.name AS stage_name, u.display_name AS creator_name
        FROM projects p
        LEFT JOIN categories i ON p.industry_id = i.id
        LEFT JOIN categories s ON p.stage_id = s.id
        LEFT JOIN users u ON p.creator_id = u.id
        WHERE p.id = ? AND p.deleted = 0 AND {clause}
        """,
        [project_id] + values,
    )
    if not project:
        raise HTTPError(HTTPStatus.NOT_FOUND, "项目不存在或无权访问")
    return project


def get_project(user, project_id, increment=False):
    conn = db()
    if increment:
        execute(conn, "UPDATE projects SET views = views + 1 WHERE id = ?", (project_id,))
    project = project_base(conn, project_id, user)
    project["materials"] = list_materials(user, {"project_id": [str(project_id)], "limit": ["100"]})
    project["comments"] = list_comments("project", project_id)
    project["favorited"] = is_favorited(conn, user["id"], "project", project_id)
    conn.close()
    return project


def create_project(user, data):
    if not data.get("name"):
        raise HTTPError(HTTPStatus.BAD_REQUEST, "项目名称不能为空")
    conn = db()
    created = now()
    cur = execute(
        conn,
        """
        INSERT INTO projects(
            name, customer, industry_id, stage_id, source_type, summary, key_needs,
            project_time, members, tags, review, visibility, creator_id, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data.get("name", "").strip(),
            data.get("customer", "").strip(),
            maybe_int(data.get("industry_id")),
            maybe_int(data.get("stage_id")),
            data.get("source_type", "真实项目"),
            data.get("summary", "").strip(),
            data.get("key_needs", "").strip(),
            data.get("project_time", "").strip(),
            data.get("members", "").strip(),
            data.get("tags", "").strip(),
            data.get("review", "").strip(),
            data.get("visibility", "department"),
            user["id"],
            created,
            created,
        ),
    )
    project_id = cur.lastrowid
    log_action(conn, user["id"], "创建项目", "project", project_id, data.get("name", ""))
    conn.close()
    return get_project(user, project_id)


def update_project(user, project_id, data):
    conn = db()
    project = project_base(conn, project_id, user)
    if not can_edit(project["creator_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权编辑该项目")
    execute(
        conn,
        """
        UPDATE projects
        SET name = ?, customer = ?, industry_id = ?, stage_id = ?, source_type = ?,
            summary = ?, key_needs = ?, project_time = ?, members = ?, tags = ?,
            review = ?, visibility = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            data.get("name", project["name"]).strip(),
            data.get("customer", project.get("customer") or "").strip(),
            maybe_int(data.get("industry_id")),
            maybe_int(data.get("stage_id")),
            data.get("source_type", project.get("source_type") or "真实项目"),
            data.get("summary", project.get("summary") or "").strip(),
            data.get("key_needs", project.get("key_needs") or "").strip(),
            data.get("project_time", project.get("project_time") or "").strip(),
            data.get("members", project.get("members") or "").strip(),
            data.get("tags", project.get("tags") or "").strip(),
            data.get("review", project.get("review") or "").strip(),
            data.get("visibility", project.get("visibility") or "department"),
            now(),
            project_id,
        ),
    )
    log_action(conn, user["id"], "编辑项目", "project", project_id, data.get("name", project["name"]))
    conn.close()
    return get_project(user, project_id)


def delete_project(user, project_id):
    conn = db()
    project = project_base(conn, project_id, user)
    if not can_edit(project["creator_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权删除该项目")
    execute(conn, "UPDATE projects SET deleted = 1, updated_at = ? WHERE id = ?", (now(), project_id))
    log_action(conn, user["id"], "删除项目", "project", project_id, project["name"])
    conn.close()


def list_materials(user, params):
    conn = db()
    clause, values = visibility_clause("m", "uploader_id", user)
    where = ["m.deleted = 0", clause]
    q = (params.get("q") or [""])[0].strip()
    if q:
        like = f"%{q}%"
        where.append("(m.title LIKE ? OR m.summary LIKE ? OR m.tags LIKE ? OR m.scenario LIKE ? OR p.name LIKE ? OR u.display_name LIKE ?)")
        values.extend([like, like, like, like, like, like])
    for key, column in {"type": "m.material_type_id", "industry": "m.industry_id", "stage": "m.stage_id", "project_id": "m.project_id"}.items():
        value = maybe_int((params.get(key) or [""])[0])
        if value:
            where.append(f"{column} = ?")
            values.append(value)
    sort = (params.get("sort") or ["updated"])[0]
    order = "m.updated_at DESC"
    if sort == "views":
        order = "m.views DESC, m.updated_at DESC"
    if sort == "downloads":
        order = "m.downloads DESC, m.updated_at DESC"
    limit = int((params.get("limit") or ["50"])[0])
    rows = query(
        conn,
        f"""
        SELECT m.*, mt.name AS type_name, i.name AS industry_name, s.name AS stage_name,
               r.name AS role_name, p.name AS project_name, u.display_name AS uploader_name
        FROM materials m
        LEFT JOIN categories mt ON m.material_type_id = mt.id
        LEFT JOIN categories i ON m.industry_id = i.id
        LEFT JOIN categories s ON m.stage_id = s.id
        LEFT JOIN categories r ON m.role_id = r.id
        LEFT JOIN projects p ON m.project_id = p.id
        LEFT JOIN users u ON m.uploader_id = u.id
        WHERE {' AND '.join(where)}
        ORDER BY {order}
        LIMIT ?
        """,
        values + [limit],
    )
    conn.close()
    return rows


def material_base(conn, material_id, user):
    clause, values = visibility_clause("m", "uploader_id", user)
    material = query_one(
        conn,
        f"""
        SELECT m.*, mt.name AS type_name, i.name AS industry_name, s.name AS stage_name,
               r.name AS role_name, p.name AS project_name, u.display_name AS uploader_name
        FROM materials m
        LEFT JOIN categories mt ON m.material_type_id = mt.id
        LEFT JOIN categories i ON m.industry_id = i.id
        LEFT JOIN categories s ON m.stage_id = s.id
        LEFT JOIN categories r ON m.role_id = r.id
        LEFT JOIN projects p ON m.project_id = p.id
        LEFT JOIN users u ON m.uploader_id = u.id
        WHERE m.id = ? AND m.deleted = 0 AND {clause}
        """,
        [material_id] + values,
    )
    if not material:
        raise HTTPError(HTTPStatus.NOT_FOUND, "资料不存在或无权访问")
    return material


def get_material(user, material_id, increment=False):
    conn = db()
    if increment:
        execute(conn, "UPDATE materials SET views = views + 1 WHERE id = ?", (material_id,))
    material = material_base(conn, material_id, user)
    material["versions"] = query(conn, "SELECT * FROM material_versions WHERE material_id = ? ORDER BY created_at DESC, id DESC", (material_id,))
    material["comments"] = list_comments("material", material_id)
    material["favorited"] = is_favorited(conn, user["id"], "material", material_id)
    conn.close()
    return material


def material_fields(fields, upload_info=None):
    upload_info = upload_info or {}
    return (
        fields.get("title", "").strip(),
        maybe_int(fields.get("material_type_id")),
        maybe_int(fields.get("project_id")),
        maybe_int(fields.get("stage_id")),
        maybe_int(fields.get("industry_id")),
        maybe_int(fields.get("role_id")),
        fields.get("scenario", "").strip(),
        fields.get("summary", "").strip(),
        fields.get("tags", "").strip(),
        upload_info.get("file_name"),
        upload_info.get("file_path"),
        upload_info.get("file_size"),
        upload_info.get("file_ext"),
        fields.get("link", "").strip(),
        fields.get("visibility", "department"),
    )


def create_material(user, fields, files):
    if not fields.get("title"):
        raise HTTPError(HTTPStatus.BAD_REQUEST, "资料标题不能为空")
    upload_info = save_uploaded_file(files.get("file"))
    conn = db()
    created = now()
    cur = execute(
        conn,
        """
        INSERT INTO materials(
            title, material_type_id, project_id, stage_id, industry_id, role_id, scenario,
            summary, tags, file_name, file_path, file_size, file_ext, link,
            uploader_id, current_version, visibility, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', ?, ?, ?)
        """,
        material_fields(fields, upload_info)[:14] + (user["id"], material_fields(fields, upload_info)[14], created, created),
    )
    material_id = cur.lastrowid
    execute(
        conn,
        """
        INSERT INTO material_versions(material_id, version_no, note, file_name, file_path, file_size, link, uploader_id, created_at)
        VALUES (?, '1.0', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            material_id,
            fields.get("version_note", "").strip(),
            (upload_info or {}).get("file_name"),
            (upload_info or {}).get("file_path"),
            (upload_info or {}).get("file_size"),
            fields.get("link", "").strip(),
            user["id"],
            created,
        ),
    )
    log_action(conn, user["id"], "上传资料", "material", material_id, fields.get("title", ""))
    conn.close()
    return get_material(user, material_id)


def update_material(user, material_id, fields, files):
    conn = db()
    material = material_base(conn, material_id, user)
    if not can_edit(material["uploader_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权编辑该资料")
    upload_info = save_uploaded_file(files.get("file"))
    if not upload_info:
        upload_info = {
            "file_name": material.get("file_name"),
            "file_path": material.get("file_path"),
            "file_size": material.get("file_size"),
            "file_ext": material.get("file_ext"),
        }
    values = material_fields(fields, upload_info)
    execute(
        conn,
        """
        UPDATE materials
        SET title = ?, material_type_id = ?, project_id = ?, stage_id = ?, industry_id = ?,
            role_id = ?, scenario = ?, summary = ?, tags = ?, file_name = ?, file_path = ?,
            file_size = ?, file_ext = ?, link = ?, visibility = ?, updated_at = ?
        WHERE id = ?
        """,
        values + (now(), material_id),
    )
    log_action(conn, user["id"], "编辑资料", "material", material_id, fields.get("title", material["title"]))
    conn.close()
    return get_material(user, material_id)


def add_material_version(user, material_id, fields, files):
    conn = db()
    material = material_base(conn, material_id, user)
    if not can_edit(material["uploader_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权上传该资料的新版本")
    upload_info = save_uploaded_file(files.get("file"))
    link = fields.get("link", "").strip()
    if not upload_info and not link:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "新版本需要上传文件或填写链接")
    version_no = fields.get("version_no", "").strip() or next_version(material["current_version"])
    upload_info = upload_info or {"file_name": material.get("file_name"), "file_path": material.get("file_path"), "file_size": material.get("file_size"), "file_ext": material.get("file_ext")}
    created = now()
    execute(
        conn,
        """
        INSERT INTO material_versions(material_id, version_no, note, file_name, file_path, file_size, link, uploader_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (material_id, version_no, fields.get("note", "").strip(), upload_info.get("file_name"), upload_info.get("file_path"), upload_info.get("file_size"), link, user["id"], created),
    )
    execute(
        conn,
        """
        UPDATE materials
        SET current_version = ?, file_name = ?, file_path = ?, file_size = ?, file_ext = ?, link = ?, updated_at = ?
        WHERE id = ?
        """,
        (version_no, upload_info.get("file_name"), upload_info.get("file_path"), upload_info.get("file_size"), upload_info.get("file_ext"), link, created, material_id),
    )
    log_action(conn, user["id"], "上传资料新版本", "material", material_id, version_no)
    conn.close()
    return get_material(user, material_id)


def delete_material(user, material_id):
    conn = db()
    material = material_base(conn, material_id, user)
    if not can_edit(material["uploader_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权删除该资料")
    execute(conn, "UPDATE materials SET deleted = 1, updated_at = ? WHERE id = ?", (now(), material_id))
    log_action(conn, user["id"], "删除资料", "material", material_id, material["title"])
    conn.close()


def list_templates(user, params):
    conn = db()
    clause, values = visibility_clause("t", "uploader_id", user)
    where = ["t.deleted = 0", clause]
    q = (params.get("q") or [""])[0].strip()
    if q:
        like = f"%{q}%"
        where.append("(t.name LIKE ? OR t.summary LIKE ? OR t.tags LIKE ? OR t.scenario LIKE ? OR u.display_name LIKE ?)")
        values.extend([like, like, like, like, like])
    for key, column in {"category": "t.category_id", "industry": "t.industry_id", "stage": "t.stage_id"}.items():
        value = maybe_int((params.get(key) or [""])[0])
        if value:
            where.append(f"{column} = ?")
            values.append(value)
    sort = (params.get("sort") or ["updated"])[0]
    order = "t.updated_at DESC"
    if sort == "views":
        order = "t.views DESC, t.updated_at DESC"
    if sort == "downloads":
        order = "t.downloads DESC, t.updated_at DESC"
    limit = int((params.get("limit") or ["50"])[0])
    rows = query(
        conn,
        f"""
        SELECT t.*, c.name AS category_name, i.name AS industry_name, s.name AS stage_name,
               u.display_name AS uploader_name
        FROM templates t
        LEFT JOIN categories c ON t.category_id = c.id
        LEFT JOIN categories i ON t.industry_id = i.id
        LEFT JOIN categories s ON t.stage_id = s.id
        LEFT JOIN users u ON t.uploader_id = u.id
        WHERE {' AND '.join(where)}
        ORDER BY {order}
        LIMIT ?
        """,
        values + [limit],
    )
    conn.close()
    return rows


def template_base(conn, template_id, user):
    clause, values = visibility_clause("t", "uploader_id", user)
    template = query_one(
        conn,
        f"""
        SELECT t.*, c.name AS category_name, i.name AS industry_name, s.name AS stage_name,
               u.display_name AS uploader_name
        FROM templates t
        LEFT JOIN categories c ON t.category_id = c.id
        LEFT JOIN categories i ON t.industry_id = i.id
        LEFT JOIN categories s ON t.stage_id = s.id
        LEFT JOIN users u ON t.uploader_id = u.id
        WHERE t.id = ? AND t.deleted = 0 AND {clause}
        """,
        [template_id] + values,
    )
    if not template:
        raise HTTPError(HTTPStatus.NOT_FOUND, "模板不存在或无权访问")
    return template


def get_template(user, template_id, increment=False):
    conn = db()
    if increment:
        execute(conn, "UPDATE templates SET views = views + 1 WHERE id = ?", (template_id,))
    template = template_base(conn, template_id, user)
    template["versions"] = query(conn, "SELECT * FROM template_versions WHERE template_id = ? ORDER BY created_at DESC, id DESC", (template_id,))
    template["comments"] = list_comments("template", template_id)
    template["favorited"] = is_favorited(conn, user["id"], "template", template_id)
    conn.close()
    return template


def template_fields(fields, upload_info=None):
    upload_info = upload_info or {}
    return (
        fields.get("name", "").strip(),
        maybe_int(fields.get("category_id")),
        maybe_int(fields.get("stage_id")),
        maybe_int(fields.get("industry_id")),
        fields.get("scenario", "").strip(),
        fields.get("summary", "").strip(),
        fields.get("tags", "").strip(),
        upload_info.get("file_name"),
        upload_info.get("file_path"),
        upload_info.get("file_size"),
        upload_info.get("file_ext"),
        fields.get("link", "").strip(),
        fields.get("visibility", "department"),
    )


def create_template(user, fields, files):
    if not fields.get("name"):
        raise HTTPError(HTTPStatus.BAD_REQUEST, "模板名称不能为空")
    upload_info = save_uploaded_file(files.get("file"))
    conn = db()
    created = now()
    cur = execute(
        conn,
        """
        INSERT INTO templates(
            name, category_id, stage_id, industry_id, scenario, summary, tags,
            file_name, file_path, file_size, file_ext, link, uploader_id,
            current_version, visibility, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '1.0', ?, ?, ?)
        """,
        template_fields(fields, upload_info)[:12] + (user["id"], template_fields(fields, upload_info)[12], created, created),
    )
    template_id = cur.lastrowid
    execute(
        conn,
        """
        INSERT INTO template_versions(template_id, version_no, note, file_name, file_path, file_size, link, uploader_id, created_at)
        VALUES (?, '1.0', ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            template_id,
            fields.get("version_note", "").strip(),
            (upload_info or {}).get("file_name"),
            (upload_info or {}).get("file_path"),
            (upload_info or {}).get("file_size"),
            fields.get("link", "").strip(),
            user["id"],
            created,
        ),
    )
    log_action(conn, user["id"], "上传模板", "template", template_id, fields.get("name", ""))
    conn.close()
    return get_template(user, template_id)


def update_template(user, template_id, fields, files):
    conn = db()
    template = template_base(conn, template_id, user)
    if not can_edit(template["uploader_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权编辑该模板")
    upload_info = save_uploaded_file(files.get("file"))
    if not upload_info:
        upload_info = {
            "file_name": template.get("file_name"),
            "file_path": template.get("file_path"),
            "file_size": template.get("file_size"),
            "file_ext": template.get("file_ext"),
        }
    values = template_fields(fields, upload_info)
    execute(
        conn,
        """
        UPDATE templates
        SET name = ?, category_id = ?, stage_id = ?, industry_id = ?, scenario = ?,
            summary = ?, tags = ?, file_name = ?, file_path = ?, file_size = ?,
            file_ext = ?, link = ?, visibility = ?, updated_at = ?
        WHERE id = ?
        """,
        values + (now(), template_id),
    )
    log_action(conn, user["id"], "编辑模板", "template", template_id, fields.get("name", template["name"]))
    conn.close()
    return get_template(user, template_id)


def add_template_version(user, template_id, fields, files):
    conn = db()
    template = template_base(conn, template_id, user)
    if not can_edit(template["uploader_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权上传该模板的新版本")
    upload_info = save_uploaded_file(files.get("file"))
    link = fields.get("link", "").strip()
    if not upload_info and not link:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "新版本需要上传文件或填写链接")
    version_no = fields.get("version_no", "").strip() or next_version(template["current_version"])
    upload_info = upload_info or {"file_name": template.get("file_name"), "file_path": template.get("file_path"), "file_size": template.get("file_size"), "file_ext": template.get("file_ext")}
    created = now()
    execute(
        conn,
        """
        INSERT INTO template_versions(template_id, version_no, note, file_name, file_path, file_size, link, uploader_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (template_id, version_no, fields.get("note", "").strip(), upload_info.get("file_name"), upload_info.get("file_path"), upload_info.get("file_size"), link, user["id"], created),
    )
    execute(
        conn,
        """
        UPDATE templates
        SET current_version = ?, file_name = ?, file_path = ?, file_size = ?, file_ext = ?, link = ?, updated_at = ?
        WHERE id = ?
        """,
        (version_no, upload_info.get("file_name"), upload_info.get("file_path"), upload_info.get("file_size"), upload_info.get("file_ext"), link, created, template_id),
    )
    log_action(conn, user["id"], "上传模板新版本", "template", template_id, version_no)
    conn.close()
    return get_template(user, template_id)


def delete_template(user, template_id):
    conn = db()
    template = template_base(conn, template_id, user)
    if not can_edit(template["uploader_id"], user):
        raise HTTPError(HTTPStatus.FORBIDDEN, "无权删除该模板")
    execute(conn, "UPDATE templates SET deleted = 1, updated_at = ? WHERE id = ?", (now(), template_id))
    log_action(conn, user["id"], "删除模板", "template", template_id, template["name"])
    conn.close()


def list_comments(target_type, target_id):
    conn = db()
    comments = query(
        conn,
        """
        SELECT c.*, u.display_name AS user_name
        FROM comments c
        LEFT JOIN users u ON c.user_id = u.id
        WHERE c.target_type = ? AND c.target_id = ? AND c.deleted = 0
        ORDER BY c.created_at DESC, c.id DESC
        """,
        (target_type, target_id),
    )
    conn.close()
    return comments


def create_comment(user, target_type, target_id, data):
    body = (data.get("body") or "").strip()
    if not body:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "评论内容不能为空")
    conn = db()
    created = now()
    cur = execute(
        conn,
        """
        INSERT INTO comments(target_type, target_id, user_id, body, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (target_type, target_id, user["id"], body, created),
    )
    log_action(conn, user["id"], "发表评论", target_type, target_id, body[:80])
    comment = query_one(
        conn,
        """
        SELECT c.*, u.display_name AS user_name
        FROM comments c
        LEFT JOIN users u ON c.user_id = u.id
        WHERE c.id = ?
        """,
        (cur.lastrowid,),
    )
    conn.close()
    return comment


def is_favorited(conn, user_id, target_type, target_id):
    row = query_one(
        conn,
        "SELECT id FROM favorites WHERE user_id = ? AND target_type = ? AND target_id = ?",
        (user_id, target_type, target_id),
    )
    return bool(row)


def toggle_favorite(user, target_type, target_id):
    table = {"project": "projects", "material": "materials", "template": "templates"}[target_type]
    count_col = "favorite_count"
    conn = db()
    existing = query_one(conn, "SELECT id FROM favorites WHERE user_id = ? AND target_type = ? AND target_id = ?", (user["id"], target_type, target_id))
    if existing:
        execute(conn, "DELETE FROM favorites WHERE id = ?", (existing["id"],))
        execute(conn, f"UPDATE {table} SET {count_col} = MAX({count_col} - 1, 0) WHERE id = ?", (target_id,))
        favorited = False
        action = "取消收藏"
    else:
        execute(
            conn,
            "INSERT OR IGNORE INTO favorites(target_type, target_id, user_id, created_at) VALUES (?, ?, ?, ?)",
            (target_type, target_id, user["id"], now()),
        )
        execute(conn, f"UPDATE {table} SET {count_col} = {count_col} + 1 WHERE id = ?", (target_id,))
        favorited = True
        action = "收藏"
    log_action(conn, user["id"], action, target_type, target_id, "")
    row = query_one(conn, f"SELECT {count_col} AS c FROM {table} WHERE id = ?", (target_id,))
    conn.close()
    return {"favorited": favorited, "favoriteCount": row["c"] if row else 0}


def list_my_favorites(user):
    conn = db()
    favorites = query(conn, "SELECT * FROM favorites WHERE user_id = ? ORDER BY created_at DESC", (user["id"],))
    items = []
    for favorite in favorites:
        try:
            if favorite["target_type"] == "project":
                item = project_base(conn, favorite["target_id"], user)
                items.append({"type": "project", "id": item["id"], "title": item["name"], "meta": item.get("stage_name"), "createdAt": favorite["created_at"]})
            elif favorite["target_type"] == "material":
                item = material_base(conn, favorite["target_id"], user)
                items.append({"type": "material", "id": item["id"], "title": item["title"], "meta": item.get("type_name"), "createdAt": favorite["created_at"]})
            elif favorite["target_type"] == "template":
                item = template_base(conn, favorite["target_id"], user)
                items.append({"type": "template", "id": item["id"], "title": item["name"], "meta": item.get("category_name"), "createdAt": favorite["created_at"]})
        except HTTPError:
            continue
    conn.close()
    return items


def get_my_uploads(user):
    return {
        "materials": list_materials(user, {"limit": ["100"]}) if user["role"] == "admin" else [item for item in list_materials(user, {"limit": ["100"]}) if item["uploader_id"] == user["id"]],
        "projects": list_projects(user, {"limit": ["100"]}) if user["role"] == "admin" else [item for item in list_projects(user, {"limit": ["100"]}) if item["creator_id"] == user["id"]],
        "templates": list_templates(user, {"limit": ["100"]}) if user["role"] == "admin" else [item for item in list_templates(user, {"limit": ["100"]}) if item["uploader_id"] == user["id"]],
    }


def list_users():
    conn = db()
    users = query(conn, "SELECT id, username, display_name, role, status, created_at FROM users ORDER BY id")
    conn.close()
    return users


def create_user(actor, data):
    username = (data.get("username") or "").strip()
    password = data.get("password") or DEFAULT_USER_PASSWORD
    if not username:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "用户名不能为空")
    conn = db()
    cur = execute(
        conn,
        """
        INSERT INTO users(username, display_name, role, status, password_hash, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            username,
            (data.get("display_name") or username).strip(),
            data.get("role", "member"),
            data.get("status", "active"),
            hash_password(password),
            now(),
        ),
    )
    log_action(conn, actor["id"], "创建用户", "user", cur.lastrowid, username)
    user = query_one(conn, "SELECT id, username, display_name, role, status, created_at FROM users WHERE id = ?", (cur.lastrowid,))
    conn.close()
    return user


def update_user(actor, user_id, data):
    conn = db()
    user = query_one(conn, "SELECT * FROM users WHERE id = ?", (user_id,))
    if not user:
        raise HTTPError(HTTPStatus.NOT_FOUND, "用户不存在")
    password = data.get("password")
    role = data.get("role", user["role"])
    status = data.get("status", user["status"])
    if user["username"] == "admin":
        role = "admin"
        status = "active"
    if password:
        execute(
            conn,
            """
            UPDATE users SET display_name = ?, role = ?, status = ?, password_hash = ? WHERE id = ?
            """,
            (
                (data.get("display_name") or user["display_name"]).strip(),
                role,
                status,
                hash_password(password),
                user_id,
            ),
        )
    else:
        execute(
            conn,
            "UPDATE users SET display_name = ?, role = ?, status = ? WHERE id = ?",
            ((data.get("display_name") or user["display_name"]).strip(), role, status, user_id),
        )
    log_action(conn, actor["id"], "编辑用户", "user", user_id, user["username"])
    updated = query_one(conn, "SELECT id, username, display_name, role, status, created_at FROM users WHERE id = ?", (user_id,))
    conn.close()
    return updated


def update_profile(actor, data):
    display_name = (data.get("display_name") or "").strip()
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""
    confirm_password = data.get("confirm_password") or ""
    if not display_name:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "显示名称不能为空")
    if new_password and new_password != confirm_password:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "两次输入的新密码不一致")
    if new_password and len(new_password) < 6:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "新密码至少需要 6 位")
    conn = db()
    user = query_one(conn, "SELECT * FROM users WHERE id = ?", (actor["id"],))
    if not user:
        conn.close()
        raise HTTPError(HTTPStatus.NOT_FOUND, "用户不存在")
    if new_password:
        if not verify_password(current_password, user["password_hash"]):
            conn.close()
            raise HTTPError(HTTPStatus.BAD_REQUEST, "当前密码不正确")
        execute(conn, "UPDATE users SET display_name = ?, password_hash = ? WHERE id = ?", (display_name, hash_password(new_password), actor["id"]))
        log_action(conn, actor["id"], "修改个人资料", "user", actor["id"], "更新显示名称和密码")
    else:
        execute(conn, "UPDATE users SET display_name = ? WHERE id = ?", (display_name, actor["id"]))
        log_action(conn, actor["id"], "修改个人资料", "user", actor["id"], "更新显示名称")
    updated = query_one(conn, "SELECT * FROM users WHERE id = ?", (actor["id"],))
    conn.close()
    return public_user(updated)


def set_user_status(actor, user_id, status):
    conn = db()
    user = query_one(conn, "SELECT * FROM users WHERE id = ?", (user_id,))
    if not user:
        conn.close()
        raise HTTPError(HTTPStatus.NOT_FOUND, "用户不存在")
    if user["username"] == "admin" and status != "active":
        conn.close()
        raise HTTPError(HTTPStatus.BAD_REQUEST, "初始管理员不能停用")
    execute(conn, "UPDATE users SET status = ? WHERE id = ?", (status, user_id))
    log_action(conn, actor["id"], "停用用户", "user", user_id, "")
    user = query_one(conn, "SELECT id, username, display_name, role, status, created_at FROM users WHERE id = ?", (user_id,))
    conn.close()
    return user


def create_category(actor, category_type, data):
    name = (data.get("name") or "").strip()
    if not name:
        raise HTTPError(HTTPStatus.BAD_REQUEST, "字典名称不能为空")
    conn = db()
    cur = execute(
        conn,
        "INSERT INTO categories(type, name, sort_order, active, created_at) VALUES (?, ?, ?, 1, ?)",
        (category_type, name, maybe_int(data.get("sort_order")) or 100, now()),
    )
    log_action(conn, actor["id"], "新增分类字典", "category", cur.lastrowid, f"{category_type}:{name}")
    item = query_one(conn, "SELECT * FROM categories WHERE id = ?", (cur.lastrowid,))
    conn.close()
    return item


def update_category(actor, category_id, data):
    conn = db()
    item = query_one(conn, "SELECT * FROM categories WHERE id = ?", (category_id,))
    if not item:
        raise HTTPError(HTTPStatus.NOT_FOUND, "字典项不存在")
    execute(
        conn,
        "UPDATE categories SET name = ?, sort_order = ?, active = ? WHERE id = ?",
        (
            (data.get("name") or item["name"]).strip(),
            maybe_int(data.get("sort_order")) or item["sort_order"],
            1 if str(data.get("active", item["active"])) in ("1", "true", "True") else 0,
            category_id,
        ),
    )
    log_action(conn, actor["id"], "编辑分类字典", "category", category_id, item["type"])
    updated = query_one(conn, "SELECT * FROM categories WHERE id = ?", (category_id,))
    conn.close()
    return updated


def disable_category(actor, category_id):
    conn = db()
    execute(conn, "UPDATE categories SET active = 0 WHERE id = ?", (category_id,))
    log_action(conn, actor["id"], "停用分类字典", "category", category_id, "")
    item = query_one(conn, "SELECT * FROM categories WHERE id = ?", (category_id,))
    conn.close()
    return item


def list_logs():
    conn = db()
    logs = query(
        conn,
        """
        SELECT l.*, u.display_name AS user_name
        FROM operation_logs l
        LEFT JOIN users u ON l.user_id = u.id
        ORDER BY l.created_at DESC, l.id DESC
        LIMIT 120
        """,
    )
    conn.close()
    return logs


def main():
    init_db()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Project Knowledge running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
