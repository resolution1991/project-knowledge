const app = document.getElementById("app");

const state = {
  user: null,
  catalogs: null,
  route: location.hash.replace("#", "") || "home",
  filters: {
    materials: {},
    projects: {},
    templates: {},
  },
  adminTab: "users",
  dictionaryType: "industry",
};

const DEFAULT_USER_PASSWORD = "changeme123";

const navItems = [
  ["home", "home", "首页"],
  ["materials", "file-text", "资料库"],
  ["projects", "briefcase", "项目库"],
  ["templates", "template", "模板库"],
  ["favorites", "star", "我的收藏"],
  ["uploads", "cloud-upload", "我的上传"],
  ["admin", "settings", "后台管理"],
];

const iconPaths = {
  home: '<path d="M3 10.5 12 3l9 7.5" /><path d="M5 9.5V21h14V9.5" /><path d="M9.5 21v-7h5v7" />',
  "file-text": '<path d="M6 3h8l4 4v14H6z" /><path d="M14 3v5h5" /><path d="M9 13h6" /><path d="M9 17h6" /><path d="M9 9h2" />',
  briefcase: '<path d="M4 8h16v11H4z" /><path d="M9 8V6a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2" /><path d="M4 13h16" />',
  template: '<path d="M4 4h16v16H4z" /><path d="M4 9h16" /><path d="M9 9v11" />',
  star: '<path d="m12 3 2.7 5.47 6.03.88-4.36 4.25 1.03 6-5.4-2.84-5.4 2.84 1.03-6-4.36-4.25 6.03-.88z" />',
  "cloud-upload": '<path d="M16.5 18H18a4 4 0 0 0 .43-7.98A6.5 6.5 0 0 0 6.16 8.3 4.5 4.5 0 0 0 6.5 18H8" /><path d="M12 12v8" /><path d="m8.5 15.5 3.5-3.5 3.5 3.5" />',
  settings: '<path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z" /><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06A1.7 1.7 0 0 0 15 19.4a1.7 1.7 0 0 0-1 .6l-.03.04a2 2 0 1 1-3.46 0l-.03-.04a1.7 1.7 0 0 0-1-.6 1.7 1.7 0 0 0-1.88.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.7 1.7 0 0 0 4.6 15a1.7 1.7 0 0 0-.6-1l-.04-.03a2 2 0 1 1 0-3.46L4 10.48a1.7 1.7 0 0 0 .6-1 1.7 1.7 0 0 0-.34-1.88l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-.6l.03-.04a2 2 0 1 1 3.46 0l.03.04a1.7 1.7 0 0 0 1 .6 1.7 1.7 0 0 0 1.88-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.7 1.7 0 0 0 19.4 9c.22.36.44.72.6 1l.04.03a2 2 0 1 1 0 3.46L20 13.52a1.7 1.7 0 0 0-.6 1Z" />',
  user: '<path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z" /><path d="M4 21a8 8 0 0 1 16 0" />',
  folder: '<path d="M3 6h6l2 2h10v11H3z" />',
  file: '<path d="M6 3h8l4 4v14H6z" /><path d="M14 3v5h5" />',
  upload: '<path d="M12 16V4" /><path d="m7 9 5-5 5 5" /><path d="M5 20h14" />',
  plus: '<path d="M12 5v14" /><path d="M5 12h14" />',
  download: '<path d="M12 4v12" /><path d="m7 11 5 5 5-5" /><path d="M5 20h14" />',
};

function iconSvg(name, className = "ui-icon") {
  return `<svg class="${className}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${iconPaths[name] || ""}</svg>`;
}

const dictLabels = {
  industry: "行业分类",
  stage: "项目阶段",
  material_type: "资料类型",
  template_category: "模板分类",
  material_role: "项目资料角色",
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function fmtDate(value) {
  if (!value) return "-";
  return String(value).replace("T", " ").slice(0, 16);
}

function fmtSize(size) {
  if (!size) return "-";
  const units = ["B", "KB", "MB", "GB"];
  let value = Number(size);
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

function tagsHtml(tags, accent = false) {
  if (!tags) return '<span class="muted">-</span>';
  return String(tags)
    .split(/[,，\s]+/)
    .filter(Boolean)
    .map((tag) => `<span class="tag ${accent ? "accent" : ""}">${escapeHtml(tag)}</span>`)
    .join("");
}

function selectOptions(items, selected, placeholder = "请选择") {
  const current = String(selected ?? "");
  return [
    `<option value="">${placeholder}</option>`,
    ...(items || []).map((item) => `<option value="${item.id}" ${String(item.id) === current ? "selected" : ""}>${escapeHtml(item.name)}</option>`),
  ].join("");
}

function visibilityOptions(selected) {
  return (state.catalogs?.visibility || [])
    .map((item) => `<option value="${item.value}" ${item.value === selected ? "selected" : ""}>${item.label}</option>`)
    .join("");
}

function sourceTypeOptions(selected) {
  return (state.catalogs?.sourceTypes || [])
    .map((item) => `<option value="${item}" ${item === selected ? "selected" : ""}>${item}</option>`)
    .join("");
}

function canEdit(item, ownerKey) {
  return state.user?.role === "admin" || Number(item?.[ownerKey]) === Number(state.user?.id);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    ...options,
    headers: options.body instanceof FormData ? options.headers : { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const contentType = response.headers.get("Content-Type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    throw new Error(payload?.error || response.statusText || "请求失败");
  }
  return payload;
}

function toast(message) {
  const node = document.createElement("div");
  node.className = "toast";
  node.textContent = message;
  document.body.appendChild(node);
  setTimeout(() => node.remove(), 2400);
}

function setRoute(route) {
  if (state.route === route) {
    render();
    return;
  }
  location.hash = route;
}

window.addEventListener("hashchange", () => {
  state.route = location.hash.replace("#", "") || "home";
  render();
});

async function boot() {
  try {
    const me = await api("/api/me");
    state.user = me.user;
    state.catalogs = await api("/api/catalogs");
    render();
  } catch {
    renderLogin();
  }
}

function renderLogin(error = "") {
  app.innerHTML = `
    <section class="login-screen">
      <div class="login-intro">
        <div class="brand-row"><span class="brand-mark">知</span><span>项目部知识库</span></div>
        <h1>把项目资料、模板和复盘沉淀成可复用资产</h1>
        <p>面向项目部内部，支持资料上传、项目资料包、模板下载、收藏评论、版本管理和基础后台配置。</p>
      </div>
      <div class="login-panel-wrap">
        <form class="login-panel" id="loginForm">
          <h2>登录系统</h2>
          <div class="field">
            <label for="username">用户名</label>
            <input id="username" name="username" autocomplete="username" />
          </div>
          <div class="field">
            <label for="password">密码</label>
            <input id="password" name="password" type="password" autocomplete="current-password" />
          </div>
          <button class="primary-btn" type="submit" style="width:100%">登录</button>
          ${error ? `<div class="error">${escapeHtml(error)}</div>` : ""}
        </form>
      </div>
    </section>
  `;
  document.getElementById("loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const result = await api("/api/login", {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(form.entries())),
      });
      state.user = result.user;
      state.catalogs = await api("/api/catalogs");
      setRoute("home");
    } catch (err) {
      renderLogin(err.message);
    }
  });
}

function render() {
  if (!state.user) {
    renderLogin();
    return;
  }
  app.innerHTML = `
    <div class="layout">
      <aside class="sidebar">
        <div class="brand-row"><span class="brand-mark">知</span><span>项目部知识库</span></div>
        <nav class="nav">
          ${navItems
            .filter((item) => item[0] !== "admin" || state.user.role === "admin")
            .map(
              ([route, icon, label]) => `
                <button data-route="${route}" class="${state.route === route ? "active" : ""}">
                  <span class="nav-icon">${iconSvg(icon)}</span><span>${label}</span>
                </button>
              `,
            )
            .join("")}
        </nav>
        <nav class="nav sidebar-bottom">
          <button data-route="profile" class="${state.route === "profile" ? "active" : ""}">
            <span class="nav-icon">${iconSvg("user")}</span><span>我的</span>
          </button>
        </nav>
        <div class="sidebar-foot">
          v0.1.0
        </div>
      </aside>
      <section class="content">
        <header class="topbar">
          <input class="search-input" id="globalSearch" placeholder="搜索资料、项目、模板标题和标签" />
          <button class="secondary-btn" id="globalSearchBtn">搜索</button>
          <div class="topbar-spacer"></div>
          <div class="user-pill"><span class="avatar">${escapeHtml(state.user.displayName.slice(0, 1))}</span><span>${escapeHtml(state.user.displayName)} · ${state.user.role === "admin" ? "管理员" : "部门成员"}</span></div>
          <button class="ghost-btn" id="logoutBtn">退出</button>
        </header>
        <main class="main" id="main"></main>
      </section>
    </div>
  `;
  document.querySelectorAll("[data-route]").forEach((button) => {
    button.addEventListener("click", () => setRoute(button.dataset.route));
  });
  document.getElementById("logoutBtn").addEventListener("click", async () => {
    await api("/api/logout", { method: "POST", body: "{}" });
    state.user = null;
    renderLogin();
  });
  document.getElementById("globalSearchBtn").addEventListener("click", () => {
    const value = document.getElementById("globalSearch").value.trim();
    state.filters.materials.q = value;
    state.filters.projects.q = value;
    state.filters.templates.q = value;
    setRoute("materials");
  });
  renderMain();
}

async function renderMain() {
  const main = document.getElementById("main");
  if (!main) return;
  main.innerHTML = '<div class="empty">加载中...</div>';
  try {
    if (state.route === "home") return renderHome(main);
    if (state.route === "materials") return renderMaterials(main);
    if (state.route === "projects") return renderProjects(main);
    if (state.route === "templates") return renderTemplates(main);
    if (state.route === "favorites") return renderFavorites(main);
    if (state.route === "uploads") return renderUploads(main);
    if (state.route === "profile") return renderProfile(main);
    if (state.route === "admin" && state.user.role === "admin") return renderAdmin(main);
    setRoute("home");
  } catch (err) {
    main.innerHTML = `<div class="empty danger-text">${escapeHtml(err.message)}</div>`;
  }
}

async function renderProfile(main) {
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>我的</h1>
      </div>
    </div>
    <div class="profile-grid">
      <section class="panel profile-card">
        <div class="panel-head"><h2>账号资料</h2></div>
        <div class="panel-body">
          <form id="profileInfoForm" class="profile-form">
            <div class="field">
              <label>用户名</label>
              <input value="${escapeHtml(state.user.username)}" disabled />
            </div>
            <div class="field">
              <label>角色</label>
              <input value="${state.user.role === "admin" ? "管理员" : "部门成员"}" disabled />
            </div>
            <div class="field wide">
              <label>${fieldLabel("显示名称", true)}</label>
              <input name="display_name" value="${escapeHtml(state.user.displayName)}" required />
            </div>
            <div class="row-actions">
              <button class="primary-btn" type="submit">保存资料</button>
            </div>
          </form>
        </div>
      </section>
      <section class="panel profile-card">
        <div class="panel-head"><h2>修改密码</h2></div>
        <div class="panel-body">
          <form id="profilePasswordForm" class="profile-form profile-password-form">
            <div class="field">
              <label>${fieldLabel("当前密码", true)}</label>
              <input name="current_password" type="password" autocomplete="current-password" required />
            </div>
            <div class="field">
              <label>${fieldLabel("新密码", true)}</label>
              <input name="new_password" type="password" autocomplete="new-password" required />
            </div>
            <div class="field">
              <label>${fieldLabel("确认新密码", true)}</label>
              <input name="confirm_password" type="password" autocomplete="new-password" required />
            </div>
            <div class="row-actions">
              <button class="primary-btn" type="submit">修改密码</button>
            </div>
          </form>
        </div>
      </section>
    </div>
  `;
  main.querySelector("#profileInfoForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    try {
      const result = await api("/api/profile", { method: "PUT", body: JSON.stringify(payload) });
      state.user = result.user;
      toast("个人资料已保存");
      render();
    } catch (err) {
      toast(err.message);
    }
  });
  main.querySelector("#profilePasswordForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(event.currentTarget).entries());
    payload.display_name = state.user.displayName;
    if ((payload.new_password || payload.confirm_password) && payload.new_password !== payload.confirm_password) {
      toast("两次输入的新密码不一致");
      return;
    }
    try {
      const result = await api("/api/profile", { method: "PUT", body: JSON.stringify(payload) });
      state.user = result.user;
      toast("密码已修改");
      render();
    } catch (err) {
      toast(err.message);
    }
  });
}

async function renderHome(main) {
  const data = await api("/api/dashboard");
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>首页</h1>
        <p>最近更新、我的收藏、热门浏览和热门下载集中展示，便于快速进入复用场景。</p>
      </div>
    </div>
    <section class="stats-grid">
      <div class="stat stat-project"><span class="stat-icon">${iconSvg("folder")}</span><div><span>项目</span><strong>${data.stats.projects}</strong></div></div>
      <div class="stat stat-material"><span class="stat-icon">${iconSvg("file-text")}</span><div><span>资料</span><strong>${data.stats.materials}</strong></div></div>
      <div class="stat stat-template"><span class="stat-icon">${iconSvg("template")}</span><div><span>模板</span><strong>${data.stats.templates}</strong></div></div>
      <div class="stat stat-favorite"><span class="stat-icon">${iconSvg("star")}</span><div><span>我的收藏</span><strong>${data.stats.favorites}</strong></div></div>
    </section>
    <section class="dashboard-grid">
      <div class="panel">
        <div class="panel-head"><h2>快捷入口</h2></div>
        <div class="panel-body">
          <div class="quick-grid">
            <button class="quick-btn" data-open-material><span class="quick-icon">${iconSvg("upload")}</span><strong>上传资料</strong><span>沉淀方案、功能清单、流程图、会议纪要等资料。</span></button>
            <button class="quick-btn" data-open-project><span class="quick-icon">${iconSvg("plus")}</span><strong>创建项目</strong><span>按项目组织资料包，保留客户、阶段和复盘信息。</span></button>
            <button class="quick-btn" data-open-template><span class="quick-icon">${iconSvg("upload")}</span><strong>上传模板</strong><span>维护需求、方案、汇报、复盘等标准成果物模板。</span></button>
          </div>
          ${listPanel("最近更新", data.recent, true)}
        </div>
      </div>
      <div class="split-list">
        <div class="panel">
          <div class="panel-head"><h2>我的收藏</h2><button class="ghost-btn" data-route-mini="favorites">查看</button></div>
          <div class="panel-body">${listItems(data.favorites)}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2>热门浏览</h2></div>
          <div class="panel-body">${rankItems(data.hotViews, "次浏览")}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2>热门下载</h2></div>
          <div class="panel-body">${rankItems(data.hotDownloads, "次下载")}</div>
        </div>
      </div>
    </section>
  `;
  bindQuickActions(main);
  main.querySelectorAll("[data-route-mini]").forEach((button) => button.addEventListener("click", () => setRoute(button.dataset.routeMini)));
  bindEntityLinks(main);
}

function listPanel(title, items, showType = false) {
  return `
    <div class="embedded-list">
      <div class="embedded-list-head"><h2>${title}</h2></div>
      <div class="embedded-list-body">${listItems(items, showType)}</div>
    </div>
  `;
}

function listItems(items, showType = false) {
  if (!items?.length) return '<div class="empty">暂无数据</div>';
  return items
    .map(
      (item) => `
        <div class="list-item">
          <div>
            <strong><a href="javascript:;" data-entity="${item.type}" data-id="${item.id}">${escapeHtml(item.title)}</a></strong>
            <span>${showType ? typeLabel(item.type) + " · " : ""}${escapeHtml(item.meta || "-")} · ${fmtDate(item.updatedAt || item.createdAt)}</span>
          </div>
        </div>
      `,
    )
    .join("");
}

function rankItems(items, suffix) {
  if (!items?.length) return '<div class="empty">暂无数据</div>';
  return items
    .map(
      (item) => `
        <div class="list-item">
          <div>
            <strong><a href="javascript:;" data-entity="${item.type}" data-id="${item.id}">${escapeHtml(item.title)}</a></strong>
            <span>${item.count || 0}${suffix}</span>
          </div>
        </div>
      `,
    )
    .join("");
}

function typeLabel(type) {
  return { project: "项目", material: "资料", template: "模板" }[type] || type;
}

function bindQuickActions(root = document) {
  root.querySelectorAll("[data-open-material]").forEach((button) => button.addEventListener("click", () => openMaterialForm()));
  root.querySelectorAll("[data-open-project]").forEach((button) => button.addEventListener("click", () => openProjectForm()));
  root.querySelectorAll("[data-open-template]").forEach((button) => button.addEventListener("click", () => openTemplateForm()));
}

function bindEntityLinks(root = document) {
  root.querySelectorAll("[data-entity]").forEach((link) => {
    link.addEventListener("click", () => openEntity(link.dataset.entity, Number(link.dataset.id)));
  });
}

function openEntity(type, id) {
  if (type === "project") return openProjectDetail(id);
  if (type === "material") return openMaterialDetail(id);
  if (type === "template") return openTemplateDetail(id);
}

function filterQuery(filter) {
  const query = new URLSearchParams();
  Object.entries(filter || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") query.set(key, value);
  });
  return query.toString();
}

async function renderMaterials(main) {
  const filter = state.filters.materials;
  const data = await api(`/api/materials?${filterQuery(filter)}`);
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>资料库</h1>
        <p>管理独立资料和项目关联资料，支持结构化检索、下载、版本、评论和收藏。</p>
      </div>
      <div class="actions"><button class="primary-btn" data-open-material>${iconSvg("upload", "btn-icon")}<span>上传资料</span></button></div>
    </div>
    ${materialFilterHtml(filter)}
    <div class="table-wrap">${materialsTable(data.materials)}</div>
  `;
  bindQuickActions(main);
  bindMaterialFilter(main);
  bindMaterialRows(main);
}

function materialFilterHtml(filter) {
  return `
    <form class="filter-row" id="materialFilter">
      <input name="q" placeholder="标题、摘要、标签、项目、上传人" value="${escapeHtml(filter.q || "")}" />
      <select name="type">${selectOptions(state.catalogs.materialTypes, filter.type, "全部资料类型")}</select>
      <select name="stage">${selectOptions(state.catalogs.stages, filter.stage, "全部阶段")}</select>
      <select name="industry">${selectOptions(state.catalogs.industries, filter.industry, "全部行业")}</select>
      <button class="secondary-btn" type="submit">筛选</button>
      <button class="ghost-btn" type="button" data-clear-filter="materials">清空</button>
    </form>
  `;
}

function materialsTable(items) {
  if (!items.length) return '<div class="empty">暂无资料</div>';
  return `
    <table>
      <thead><tr><th>资料</th><th>类型 / 阶段</th><th>项目资料包</th><th>统计</th><th>上传信息</th><th></th></tr></thead>
      <tbody>
        ${items
          .map(
            (item) => `
              <tr class="clickable" data-material-id="${item.id}">
                <td>
                  <div class="title-cell">${escapeHtml(item.title)}</div>
                  <div class="meta-line">${escapeHtml(item.summary || "-")}</div>
                  <div class="tag-list" style="margin-top:8px">${tagsHtml(item.tags)}</div>
                </td>
                <td><span class="tag accent">${escapeHtml(item.type_name || "-")}</span><div class="meta-line">${escapeHtml(item.stage_name || "-")}</div></td>
                <td>${escapeHtml(item.project_name || "独立资料")}<div class="meta-line">${escapeHtml(item.role_name || item.scenario || "-")}</div></td>
                <td class="nowrap">${item.views} 浏览<br />${item.downloads} 下载<br />${item.favorite_count} 收藏</td>
                <td>${escapeHtml(item.uploader_name || "-")}<div class="meta-line">${fmtDate(item.updated_at)}</div></td>
                <td><button class="ghost-btn" data-material-open="${item.id}">详情</button></td>
              </tr>
            `,
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function bindMaterialFilter(root) {
  root.querySelector("#materialFilter").addEventListener("submit", (event) => {
    event.preventDefault();
    state.filters.materials = Object.fromEntries(new FormData(event.currentTarget).entries());
    renderMain();
  });
  root.querySelector("[data-clear-filter]").addEventListener("click", () => {
    state.filters.materials = {};
    renderMain();
  });
}

function bindMaterialRows(root) {
  root.querySelectorAll("[data-material-id]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("button")) return;
      openMaterialDetail(Number(row.dataset.materialId));
    });
  });
  root.querySelectorAll("[data-material-open]").forEach((button) => {
    button.addEventListener("click", () => openMaterialDetail(Number(button.dataset.materialOpen)));
  });
}

async function renderProjects(main) {
  const filter = state.filters.projects;
  const data = await api(`/api/projects?${filterQuery(filter)}`);
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>项目库</h1>
        <p>以客户、行业、业务场景或模拟方案为中心组织项目资料包，不做任务和工时管理。</p>
      </div>
      <div class="actions"><button class="primary-btn" data-open-project>${iconSvg("plus", "btn-icon")}<span>创建项目</span></button></div>
    </div>
    ${projectFilterHtml(filter)}
    <div class="table-wrap">${projectsTable(data.projects)}</div>
  `;
  bindQuickActions(main);
  bindProjectFilter(main);
  bindProjectRows(main);
}

function projectFilterHtml(filter) {
  return `
    <form class="filter-row" id="projectFilter">
      <input name="q" placeholder="项目名称、客户、简介、标签" value="${escapeHtml(filter.q || "")}" />
      <select name="stage">${selectOptions(state.catalogs.stages, filter.stage, "全部阶段")}</select>
      <select name="industry">${selectOptions(state.catalogs.industries, filter.industry, "全部行业")}</select>
      <select name="sourceType"><option value="">全部来源类型</option>${sourceTypeOptions(filter.sourceType)}</select>
      <button class="secondary-btn" type="submit">筛选</button>
      <button class="ghost-btn" type="button" data-clear-filter="projects">清空</button>
    </form>
  `;
}

function projectsTable(items) {
  if (!items.length) return '<div class="empty">暂无项目</div>';
  return `
    <table>
      <thead><tr><th>项目</th><th>客户 / 行业</th><th>阶段</th><th>类型</th><th>统计</th><th>创建信息</th><th></th></tr></thead>
      <tbody>
        ${items
          .map(
            (item) => `
              <tr class="clickable" data-project-id="${item.id}">
                <td><div class="title-cell">${escapeHtml(item.name)}</div><div class="meta-line">${escapeHtml(item.summary || "-")}</div><div class="tag-list" style="margin-top:8px">${tagsHtml(item.tags)}</div></td>
                <td>${escapeHtml(item.customer || "-")}<div class="meta-line">${escapeHtml(item.industry_name || "-")}</div></td>
                <td><span class="tag accent">${escapeHtml(item.stage_name || "-")}</span></td>
                <td><span class="tag warn">${escapeHtml(item.source_type || "-")}</span></td>
                <td>${item.views} 浏览<br />${item.favorite_count} 收藏</td>
                <td>${escapeHtml(item.creator_name || "-")}<div class="meta-line">${fmtDate(item.updated_at)}</div></td>
                <td><button class="ghost-btn" data-project-open="${item.id}">详情</button></td>
              </tr>
            `,
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function bindProjectFilter(root) {
  root.querySelector("#projectFilter").addEventListener("submit", (event) => {
    event.preventDefault();
    state.filters.projects = Object.fromEntries(new FormData(event.currentTarget).entries());
    renderMain();
  });
  root.querySelector("[data-clear-filter]").addEventListener("click", () => {
    state.filters.projects = {};
    renderMain();
  });
}

function bindProjectRows(root) {
  root.querySelectorAll("[data-project-id]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("button")) return;
      openProjectDetail(Number(row.dataset.projectId));
    });
  });
  root.querySelectorAll("[data-project-open]").forEach((button) => {
    button.addEventListener("click", () => openProjectDetail(Number(button.dataset.projectOpen)));
  });
}

async function renderTemplates(main) {
  const filter = state.filters.templates;
  const data = await api(`/api/templates?${filterQuery(filter)}`);
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>模板库</h1>
        <p>独立管理常用工作模板和标准成果物模板，便于下载复用和持续维护版本。</p>
      </div>
      <div class="actions"><button class="primary-btn" data-open-template>${iconSvg("upload", "btn-icon")}<span>上传模板</span></button></div>
    </div>
    ${templateFilterHtml(filter)}
    <div class="table-wrap">${templatesTable(data.templates)}</div>
  `;
  bindQuickActions(main);
  bindTemplateFilter(main);
  bindTemplateRows(main);
}

function templateFilterHtml(filter) {
  return `
    <form class="filter-row" id="templateFilter">
      <input name="q" placeholder="模板名称、摘要、标签、上传人" value="${escapeHtml(filter.q || "")}" />
      <select name="category">${selectOptions(state.catalogs.templateCategories, filter.category, "全部模板分类")}</select>
      <select name="stage">${selectOptions(state.catalogs.stages, filter.stage, "全部阶段")}</select>
      <select name="industry">${selectOptions(state.catalogs.industries, filter.industry, "全部行业")}</select>
      <button class="secondary-btn" type="submit">筛选</button>
      <button class="ghost-btn" type="button" data-clear-filter="templates">清空</button>
    </form>
  `;
}

function templatesTable(items) {
  if (!items.length) return '<div class="empty">暂无模板</div>';
  return `
    <table>
      <thead><tr><th>模板</th><th>分类 / 阶段</th><th>适用场景</th><th>统计</th><th>上传信息</th><th></th></tr></thead>
      <tbody>
        ${items
          .map(
            (item) => `
              <tr class="clickable" data-template-id="${item.id}">
                <td><div class="title-cell">${escapeHtml(item.name)}</div><div class="meta-line">${escapeHtml(item.summary || "-")}</div><div class="tag-list" style="margin-top:8px">${tagsHtml(item.tags)}</div></td>
                <td><span class="tag accent">${escapeHtml(item.category_name || "-")}</span><div class="meta-line">${escapeHtml(item.stage_name || "-")}</div></td>
                <td>${escapeHtml(item.scenario || "-")}</td>
                <td>${item.views} 浏览<br />${item.downloads} 下载<br />${item.favorite_count} 收藏</td>
                <td>${escapeHtml(item.uploader_name || "-")}<div class="meta-line">${fmtDate(item.updated_at)}</div></td>
                <td><button class="ghost-btn" data-template-open="${item.id}">详情</button></td>
              </tr>
            `,
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function bindTemplateFilter(root) {
  root.querySelector("#templateFilter").addEventListener("submit", (event) => {
    event.preventDefault();
    state.filters.templates = Object.fromEntries(new FormData(event.currentTarget).entries());
    renderMain();
  });
  root.querySelector("[data-clear-filter]").addEventListener("click", () => {
    state.filters.templates = {};
    renderMain();
  });
}

function bindTemplateRows(root) {
  root.querySelectorAll("[data-template-id]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("button")) return;
      openTemplateDetail(Number(row.dataset.templateId));
    });
  });
  root.querySelectorAll("[data-template-open]").forEach((button) => {
    button.addEventListener("click", () => openTemplateDetail(Number(button.dataset.templateOpen)));
  });
}

async function renderFavorites(main) {
  const data = await api("/api/my/favorites");
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>我的收藏</h1>
        <p>集中查看已收藏的项目、资料和模板。</p>
      </div>
    </div>
    <div class="panel"><div class="panel-body">${listItems(data.items, true)}</div></div>
  `;
  bindEntityLinks(main);
}

async function renderUploads(main) {
  const data = await api("/api/my/uploads");
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>我的上传</h1>
      </div>
    </div>
    <div class="tabs" id="uploadTabs">
      <button class="active" data-upload-tab="materials">资料</button>
      <button data-upload-tab="projects">项目</button>
      <button data-upload-tab="templates">模板</button>
    </div>
    <div id="uploadBody"></div>
  `;
  const body = main.querySelector("#uploadBody");
  const renderTab = (tab) => {
    main.querySelectorAll("[data-upload-tab]").forEach((button) => button.classList.toggle("active", button.dataset.uploadTab === tab));
    if (tab === "materials") body.innerHTML = `<div class="table-wrap">${materialsTable(data.materials)}</div>`;
    if (tab === "projects") body.innerHTML = `<div class="table-wrap">${projectsTable(data.projects)}</div>`;
    if (tab === "templates") body.innerHTML = `<div class="table-wrap">${templatesTable(data.templates)}</div>`;
    bindMaterialRows(body);
    bindProjectRows(body);
    bindTemplateRows(body);
  };
  main.querySelectorAll("[data-upload-tab]").forEach((button) => button.addEventListener("click", () => renderTab(button.dataset.uploadTab)));
  renderTab("materials");
}

function openModal(title, bodyHtml, className = "") {
  const backdrop = document.createElement("div");
  backdrop.className = "modal-backdrop";
  backdrop.innerHTML = `
    <section class="modal ${className}">
      <div class="modal-head">
        <h2>${escapeHtml(title)}</h2>
        <button class="ghost-btn" data-close-modal>&times;</button>
      </div>
      <div class="modal-body">${bodyHtml}</div>
    </section>
  `;
  document.body.appendChild(backdrop);
  const close = () => backdrop.remove();
  backdrop.querySelector("[data-close-modal]").addEventListener("click", close);
  backdrop.addEventListener("click", (event) => {
    if (event.target === backdrop) close();
  });
  return { backdrop, close };
}

function textField(name, label, value = "", options = {}) {
  const wide = options.wide ? "wide" : "";
  const type = options.type || "text";
  return `
    <div class="field ${wide}">
      <label>${fieldLabel(label, options.required)}</label>
      <input name="${name}" type="${type}" value="${escapeHtml(value)}" ${options.required ? "required" : ""} />
    </div>
  `;
}

function textareaField(name, label, value = "", options = {}) {
  const wide = options.wide === false ? "" : "wide";
  return `
    <div class="field ${wide}">
      <label>${fieldLabel(label, options.required)}</label>
      <textarea name="${name}" ${options.required ? "required" : ""}>${escapeHtml(value)}</textarea>
    </div>
  `;
}

function selectField(name, label, optionsHtml, options = {}) {
  const config = typeof options === "boolean" ? { wide: options } : options;
  return `<div class="field ${config.wide ? "wide" : ""}"><label>${fieldLabel(label, config.required)}</label><select name="${name}" ${config.required ? "required" : ""}>${optionsHtml}</select></div>`;
}

function fieldLabel(label, required = false) {
  return `${escapeHtml(label)}${required ? "" : ' <span class="optional-label">（选填）</span>'}`;
}

function fileLinkFields(entity = {}) {
  return `
    <div class="field">
      <label>${fieldLabel("文件附件")}</label>
      <input name="file" type="file" />
      ${entity.file_name ? `<div class="meta-line">当前文件：${escapeHtml(entity.file_name)} · ${fmtSize(entity.file_size)}</div>` : ""}
    </div>
    <div class="field">
      <label>${fieldLabel("外部链接")}</label>
      <input name="link" value="${escapeHtml(entity.link || "")}" placeholder="可填写原型链接、网盘链接或资料链接" />
    </div>
  `;
}

function materialFormHtml(material = {}) {
  return `
    <form id="materialForm" class="form-grid">
      ${textField("title", "资料标题", material.title || "", { required: true })}
      ${selectField("material_type_id", "资料类型", selectOptions(state.catalogs.materialTypes, material.material_type_id))}
      ${selectField("project_id", "所属项目", projectOptions(material.project_id))}
      ${selectField("role_id", "项目资料角色", selectOptions(state.catalogs.materialRoles, material.role_id))}
      ${selectField("stage_id", "适用阶段 / 场景", selectOptions(state.catalogs.stages, material.stage_id))}
      ${selectField("industry_id", "行业标签", selectOptions(state.catalogs.industries, material.industry_id))}
      ${textField("scenario", "适用场景", material.scenario || "")}
      ${selectField("visibility", "可见范围", visibilityOptions(material.visibility || "department"))}
      ${textField("tags", "关键词标签", material.tags || "", { wide: true })}
      ${textareaField("summary", "摘要说明", material.summary || "")}
      ${fileLinkFields(material)}
      <div class="field wide"><label>${fieldLabel("版本说明")}</label><input name="version_note" value="" /></div>
      <div class="wide row-actions">
        <button class="secondary-btn" type="button" data-close-modal>取消</button>
        <button class="primary-btn" type="submit">保存资料</button>
      </div>
    </form>
  `;
}

function projectOptions(selected) {
  const projects = window.__projectOptions || [];
  return [`<option value="">不关联项目</option>`, ...projects.map((p) => `<option value="${p.id}" ${String(p.id) === String(selected ?? "") ? "selected" : ""}>${escapeHtml(p.name)}</option>`)].join("");
}

async function ensureProjectOptions() {
  if (!window.__projectOptions) {
    const result = await api("/api/projects?limit=200");
    window.__projectOptions = result.projects;
  }
}

async function openMaterialForm(material = null, defaults = {}) {
  await ensureProjectOptions();
  const entity = { ...(material || {}), ...defaults };
  const modal = openModal(material ? "编辑资料" : "上传资料", materialFormHtml(entity));
  const form = modal.backdrop.querySelector("#materialForm");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const payload = new FormData(form);
      await api(material ? `/api/materials/${material.id}` : "/api/materials", {
        method: material ? "PUT" : "POST",
        body: payload,
      });
      modal.close();
      toast("资料已保存");
      renderMain();
    } catch (err) {
      toast(err.message);
    }
  });
  modal.backdrop.querySelectorAll("[data-close-modal]").forEach((button) => button.addEventListener("click", modal.close));
}

function projectFormHtml(project = {}) {
  return `
    <form id="projectForm" class="form-grid">
      ${textField("name", "项目名称", project.name || "", { required: true })}
      ${textField("customer", "客户 / 单位名称", project.customer || "")}
      ${selectField("industry_id", "所属行业", selectOptions(state.catalogs.industries, project.industry_id))}
      ${selectField("stage_id", "项目阶段", selectOptions(state.catalogs.stages, project.stage_id))}
      ${selectField("source_type", "项目真实性 / 来源类型", sourceTypeOptions(project.source_type || "真实项目"))}
      ${textField("project_time", "项目时间", project.project_time || "")}
      ${textField("members", "参与人员", project.members || "")}
      ${selectField("visibility", "可见范围", visibilityOptions(project.visibility || "department"))}
      ${textField("tags", "项目标签", project.tags || "", { wide: true })}
      ${textareaField("summary", "项目简介", project.summary || "")}
      ${textareaField("key_needs", "关键需求 / 建设内容", project.key_needs || "")}
      ${textareaField("review", "复盘总结", project.review || "")}
      <div class="wide row-actions">
        <button class="secondary-btn" type="button" data-close-modal>取消</button>
        <button class="primary-btn" type="submit">保存项目</button>
      </div>
    </form>
  `;
}

function openProjectForm(project = null) {
  const modal = openModal(project ? "编辑项目" : "创建项目", projectFormHtml(project || {}));
  const form = modal.backdrop.querySelector("#projectForm");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(form).entries());
    try {
      await api(project ? `/api/projects/${project.id}` : "/api/projects", {
        method: project ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      window.__projectOptions = null;
      modal.close();
      toast("项目已保存");
      renderMain();
    } catch (err) {
      toast(err.message);
    }
  });
  modal.backdrop.querySelectorAll("[data-close-modal]").forEach((button) => button.addEventListener("click", modal.close));
}

function templateFormHtml(template = {}) {
  return `
    <form id="templateForm" class="form-grid">
      ${textField("name", "模板名称", template.name || "", { required: true })}
      ${selectField("category_id", "模板分类", selectOptions(state.catalogs.templateCategories, template.category_id))}
      ${selectField("stage_id", "适用阶段 / 场景", selectOptions(state.catalogs.stages, template.stage_id))}
      ${selectField("industry_id", "所属行业", selectOptions(state.catalogs.industries, template.industry_id))}
      ${textField("scenario", "适用场景", template.scenario || "")}
      ${selectField("visibility", "可见范围", visibilityOptions(template.visibility || "department"))}
      ${textField("tags", "关键词标签", template.tags || "", { wide: true })}
      ${textareaField("summary", "摘要说明", template.summary || "")}
      ${fileLinkFields(template)}
      <div class="field wide"><label>${fieldLabel("版本说明")}</label><input name="version_note" value="" /></div>
      <div class="wide row-actions">
        <button class="secondary-btn" type="button" data-close-modal>取消</button>
        <button class="primary-btn" type="submit">保存模板</button>
      </div>
    </form>
  `;
}

async function openTemplateForm(template = null) {
  const modal = openModal(template ? "编辑模板" : "上传模板", templateFormHtml(template || {}));
  const form = modal.backdrop.querySelector("#templateForm");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const payload = new FormData(form);
      await api(template ? `/api/templates/${template.id}` : "/api/templates", {
        method: template ? "PUT" : "POST",
        body: payload,
      });
      modal.close();
      toast("模板已保存");
      renderMain();
    } catch (err) {
      toast(err.message);
    }
  });
  modal.backdrop.querySelectorAll("[data-close-modal]").forEach((button) => button.addEventListener("click", modal.close));
}

async function openMaterialDetail(id) {
  const data = await api(`/api/materials/${id}`);
  const item = data.material;
  const modal = openModal("资料详情", `
    <div class="detail-grid">
      <div>
        <h3 class="detail-title">${escapeHtml(item.title)}</h3>
        <div class="tag-list">${tagsHtml(item.tags, true)}</div>
        ${item.summary ? `<p class="detail-summary">${escapeHtml(item.summary)}</p>` : ""}
        <div class="panel">
          <div class="panel-head"><h2>版本列表</h2></div>
          <div class="panel-body">${versionsHtml(item.versions)}</div>
        </div>
        ${versionFormHtml("material")}
        ${commentsHtml(item.comments)}
        ${commentFormHtml()}
      </div>
      <aside class="panel">
        <div class="panel-head"><h2>基础信息</h2></div>
        <div class="panel-body">
          ${kv("资料类型", item.type_name)}
          ${kv("所属项目", item.project_name || "独立资料")}
          ${kv("资料角色", item.role_name)}
          ${kv("阶段", item.stage_name)}
          ${kv("行业", item.industry_name)}
          ${kv("当前版本", item.current_version)}
          ${kv("文件", item.file_name ? `${item.file_name} · ${fmtSize(item.file_size)}` : item.link || "-")}
          ${kv("上传人", item.uploader_name)}
          ${kv("更新时间", fmtDate(item.updated_at))}
          ${kv("统计", `${item.views} 浏览 / ${item.downloads} 下载 / ${item.favorite_count} 收藏`)}
          <div class="row-actions" style="margin-top:14px;justify-content:flex-start;flex-wrap:wrap">
            <button class="primary-btn" data-download-material="${item.id}">下载</button>
            <button class="secondary-btn" data-fav-material="${item.id}">${item.favorited ? "取消收藏" : "收藏"}</button>
            ${canEdit(item, "uploader_id") ? `<button class="secondary-btn" data-edit-material="${item.id}">编辑</button><button class="danger-btn" data-delete-material="${item.id}">删除</button>` : ""}
          </div>
        </div>
      </aside>
    </div>
  `);
  bindDetailCommon(modal, "material", item.id);
  modal.backdrop.querySelector("[data-download-material]").addEventListener("click", () => window.open(`/api/materials/${item.id}/download`, "_blank"));
  modal.backdrop.querySelector("[data-fav-material]").addEventListener("click", async () => {
    await api(`/api/materials/${item.id}/favorite`, { method: "POST", body: "{}" });
    modal.close();
    openMaterialDetail(item.id);
  });
  modal.backdrop.querySelector("[data-edit-material]")?.addEventListener("click", async () => {
    modal.close();
    openMaterialForm(item);
  });
  modal.backdrop.querySelector("[data-delete-material]")?.addEventListener("click", async () => {
    if (!confirm("确定删除该资料？")) return;
    await api(`/api/materials/${item.id}`, { method: "DELETE" });
    modal.close();
    toast("资料已删除");
    renderMain();
  });
}

async function openProjectDetail(id) {
  const data = await api(`/api/projects/${id}`);
  const item = data.project;
  const modal = openModal("项目详情", `
    <div class="detail-grid">
      <div>
        <h3 class="detail-title">${escapeHtml(item.name)}</h3>
        <div class="tag-list">${tagsHtml(item.tags, true)}</div>
        ${item.summary ? `<p class="detail-summary">${escapeHtml(item.summary)}</p>` : ""}
        <div class="panel">
          <div class="panel-head"><h2>项目资料包</h2><button class="secondary-btn" data-add-project-material="${item.id}">添加资料</button></div>
          <div class="panel-body">${projectMaterialsHtml(item.materials)}</div>
        </div>
        <div class="panel" style="margin-top:16px">
          <div class="panel-head"><h2>复盘总结</h2></div>
          <div class="panel-body">${item.review ? `<p class="detail-summary">${escapeHtml(item.review)}</p>` : '<div class="empty">-</div>'}</div>
        </div>
        ${commentsHtml(item.comments)}
        ${commentFormHtml()}
      </div>
      <aside class="panel">
        <div class="panel-head"><h2>基础信息</h2></div>
        <div class="panel-body">
          ${kv("客户 / 单位", item.customer)}
          ${kv("所属行业", item.industry_name)}
          ${kv("项目阶段", item.stage_name)}
          ${kv("来源类型", item.source_type)}
          ${kv("项目时间", item.project_time)}
          ${kv("参与人员", item.members)}
          ${kv("关键需求", item.key_needs)}
          ${kv("创建人", item.creator_name)}
          ${kv("更新时间", fmtDate(item.updated_at))}
          ${kv("统计", `${item.views} 浏览 / ${item.favorite_count} 收藏`)}
          <div class="row-actions" style="margin-top:14px;justify-content:flex-start;flex-wrap:wrap">
            <button class="secondary-btn" data-fav-project="${item.id}">${item.favorited ? "取消收藏" : "收藏"}</button>
            ${canEdit(item, "creator_id") ? `<button class="secondary-btn" data-edit-project="${item.id}">编辑</button><button class="danger-btn" data-delete-project="${item.id}">删除</button>` : ""}
          </div>
        </div>
      </aside>
    </div>
  `);
  bindEntityLinks(modal.backdrop);
  bindCommentForm(modal, "project", item.id, () => openProjectDetail(item.id));
  modal.backdrop.querySelector("[data-fav-project]").addEventListener("click", async () => {
    await api(`/api/projects/${item.id}/favorite`, { method: "POST", body: "{}" });
    modal.close();
    openProjectDetail(item.id);
  });
  modal.backdrop.querySelector("[data-add-project-material]").addEventListener("click", () => {
    modal.close();
    openMaterialForm(null, { project_id: item.id, industry_id: item.industry_id, stage_id: item.stage_id });
  });
  modal.backdrop.querySelector("[data-edit-project]")?.addEventListener("click", () => {
    modal.close();
    openProjectForm(item);
  });
  modal.backdrop.querySelector("[data-delete-project]")?.addEventListener("click", async () => {
    if (!confirm("确定删除该项目？关联资料不会被删除，但项目入口会被移除。")) return;
    await api(`/api/projects/${item.id}`, { method: "DELETE" });
    modal.close();
    toast("项目已删除");
    renderMain();
  });
}

async function openTemplateDetail(id) {
  const data = await api(`/api/templates/${id}`);
  const item = data.template;
  const modal = openModal("模板详情", `
    <div class="detail-grid">
      <div>
        <h3 class="detail-title">${escapeHtml(item.name)}</h3>
        <div class="tag-list">${tagsHtml(item.tags, true)}</div>
        ${item.summary ? `<p class="detail-summary">${escapeHtml(item.summary)}</p>` : ""}
        <div class="panel">
          <div class="panel-head"><h2>版本列表</h2></div>
          <div class="panel-body">${versionsHtml(item.versions)}</div>
        </div>
        ${versionFormHtml("template")}
        ${commentsHtml(item.comments)}
        ${commentFormHtml()}
      </div>
      <aside class="panel">
        <div class="panel-head"><h2>基础信息</h2></div>
        <div class="panel-body">
          ${kv("模板分类", item.category_name)}
          ${kv("适用阶段", item.stage_name)}
          ${kv("行业", item.industry_name)}
          ${kv("适用场景", item.scenario)}
          ${kv("当前版本", item.current_version)}
          ${kv("文件", item.file_name ? `${item.file_name} · ${fmtSize(item.file_size)}` : item.link || "-")}
          ${kv("上传人", item.uploader_name)}
          ${kv("更新时间", fmtDate(item.updated_at))}
          ${kv("统计", `${item.views} 浏览 / ${item.downloads} 下载 / ${item.favorite_count} 收藏`)}
          <div class="row-actions" style="margin-top:14px;justify-content:flex-start;flex-wrap:wrap">
            <button class="primary-btn" data-download-template="${item.id}">下载</button>
            <button class="secondary-btn" data-fav-template="${item.id}">${item.favorited ? "取消收藏" : "收藏"}</button>
            ${canEdit(item, "uploader_id") ? `<button class="secondary-btn" data-edit-template="${item.id}">编辑</button><button class="danger-btn" data-delete-template="${item.id}">删除</button>` : ""}
          </div>
        </div>
      </aside>
    </div>
  `);
  bindDetailCommon(modal, "template", item.id);
  modal.backdrop.querySelector("[data-download-template]").addEventListener("click", () => window.open(`/api/templates/${item.id}/download`, "_blank"));
  modal.backdrop.querySelector("[data-fav-template]").addEventListener("click", async () => {
    await api(`/api/templates/${item.id}/favorite`, { method: "POST", body: "{}" });
    modal.close();
    openTemplateDetail(item.id);
  });
  modal.backdrop.querySelector("[data-edit-template]")?.addEventListener("click", () => {
    modal.close();
    openTemplateForm(item);
  });
  modal.backdrop.querySelector("[data-delete-template]")?.addEventListener("click", async () => {
    if (!confirm("确定删除该模板？")) return;
    await api(`/api/templates/${item.id}`, { method: "DELETE" });
    modal.close();
    toast("模板已删除");
    renderMain();
  });
}

function bindDetailCommon(modal, type, id) {
  bindCommentForm(modal, type, id, () => (type === "material" ? openMaterialDetail(id) : openTemplateDetail(id)));
  const versionForm = modal.backdrop.querySelector("#versionForm");
  versionForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const payload = new FormData(versionForm);
      await api(`/api/${type === "material" ? "materials" : "templates"}/${id}/versions`, {
        method: "POST",
        body: payload,
      });
      modal.close();
      toast("新版本已上传");
      type === "material" ? openMaterialDetail(id) : openTemplateDetail(id);
    } catch (err) {
      toast(err.message);
    }
  });
}

function kv(label, value) {
  return `<div class="kv"><b>${escapeHtml(label)}</b><span>${escapeHtml(value || "-")}</span></div>`;
}

function versionsHtml(versions) {
  if (!versions?.length) return '<div class="empty">暂无版本</div>';
  return versions
    .map(
      (version) => `
        <div class="list-item">
          <div>
            <strong>v${escapeHtml(version.version_no)}</strong>
            <span>${escapeHtml(version.note || "-")} · ${escapeHtml(version.file_name || version.link || "-")} · ${fmtDate(version.created_at)}</span>
          </div>
        </div>
      `,
    )
    .join("");
}

function versionFormHtml(type) {
  return `
    <div class="panel" style="margin-top:16px">
      <div class="panel-head"><h2>上传新版本</h2></div>
      <div class="panel-body">
        <form id="versionForm" class="form-grid">
          ${textField("version_no", "版本号", "")}
          ${textField("link", "新版本链接", "")}
          <div class="field"><label>${fieldLabel("新版本文件")}</label><input name="file" type="file" /></div>
          ${textField("note", "版本说明", "", { wide: true })}
          <div class="wide row-actions"><button class="primary-btn" type="submit">上传${type === "material" ? "资料" : "模板"}新版本</button></div>
        </form>
      </div>
    </div>
  `;
}

function commentsHtml(comments) {
  return `
    <div class="panel" style="margin-top:16px">
      <div class="panel-head"><h2>评论</h2></div>
      <div class="panel-body comment-list">
        ${
          comments?.length
            ? comments
                .map(
                  (comment) => `
                    <div class="comment">
                      <div class="comment-meta">${escapeHtml(comment.user_name || "-")} · ${fmtDate(comment.created_at)}</div>
                      <div>${escapeHtml(comment.body)}</div>
                    </div>
                  `,
                )
                .join("")
            : '<div class="empty">暂无评论</div>'
        }
      </div>
    </div>
  `;
}

function commentFormHtml() {
  return `
    <div class="panel" style="margin-top:16px">
      <div class="panel-head"><h2>新增评论</h2></div>
      <div class="panel-body">
        <form id="commentForm">
          <div class="field"><textarea name="body" placeholder="补充使用经验、注意事项或复用反馈" required></textarea></div>
          <div class="row-actions"><button class="primary-btn" type="submit">发表评论</button></div>
        </form>
      </div>
    </div>
  `;
}

function bindCommentForm(modal, type, id, reopen) {
  const form = modal.backdrop.querySelector("#commentForm");
  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const body = new FormData(form).get("body");
    try {
      await api(`/api/${type === "project" ? "projects" : type === "material" ? "materials" : "templates"}/${id}/comments`, {
        method: "POST",
        body: JSON.stringify({ body }),
      });
      modal.close();
      reopen();
    } catch (err) {
      toast(err.message);
    }
  });
}

function projectMaterialsHtml(materials) {
  if (!materials?.length) return '<div class="empty">暂无项目资料，可点击右上角添加资料。</div>';
  return materials
    .map(
      (item) => `
        <div class="list-item">
          <div>
            <strong><a href="javascript:;" data-entity="material" data-id="${item.id}">${escapeHtml(item.title)}</a></strong>
            <span>${escapeHtml(item.role_name || item.type_name || "-")} · v${escapeHtml(item.current_version)} · ${fmtDate(item.updated_at)}</span>
          </div>
          <span class="tag">${item.downloads} 下载</span>
        </div>
      `,
    )
    .join("");
}

async function renderAdmin(main) {
  main.innerHTML = `
    <div class="page-head">
      <div>
        <h1>后台管理</h1>
        <p>维护用户、分类字典和操作日志。内容管理可通过对应资料、项目、模板列表进入。</p>
      </div>
    </div>
    <div class="tabs">
      <button class="${state.adminTab === "users" ? "active" : ""}" data-admin-tab="users">用户管理</button>
      <button class="${state.adminTab === "dicts" ? "active" : ""}" data-admin-tab="dicts">分类字典</button>
      <button class="${state.adminTab === "logs" ? "active" : ""}" data-admin-tab="logs">操作日志</button>
    </div>
    <div id="adminBody"></div>
  `;
  main.querySelectorAll("[data-admin-tab]").forEach((button) => {
    button.addEventListener("click", () => {
      state.adminTab = button.dataset.adminTab;
      renderMain();
    });
  });
  const body = main.querySelector("#adminBody");
  if (state.adminTab === "users") return renderAdminUsers(body);
  if (state.adminTab === "dicts") return renderAdminDicts(body);
  return renderAdminLogs(body);
}

async function renderAdminUsers(body) {
  const data = await api("/api/users");
  const statusControl = (user) => {
    if (user.username === "admin") {
      return '<span class="status-fixed">固定启用</span>';
    }
    return `
      <label class="status-switch">
        <input type="checkbox" data-user-active="${user.id}" ${user.status === "active" ? "checked" : ""} />
        <span class="switch-track"></span>
        <span>启用</span>
      </label>
    `;
  };
  body.innerHTML = `
    <div class="panel">
      <div class="panel-head"><h2>新增用户</h2></div>
      <div class="panel-body">
        <form id="userForm" class="filter-row">
          <input name="username" placeholder="用户名" required />
          <input name="display_name" placeholder="显示名称" required />
          <select name="role"><option value="member">部门成员</option><option value="admin">管理员</option></select>
          <label class="inline-field">
            <span>密码</span>
            <input name="password" value="${DEFAULT_USER_PASSWORD}" />
          </label>
          <button class="primary-btn" type="submit">新增</button>
        </form>
      </div>
    </div>
    <div class="table-wrap" style="margin-top:16px">
      <table>
        <thead><tr><th>用户名</th><th>显示名称</th><th>角色</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
        <tbody>
          ${data.users
            .map(
              (user) => `
                <tr>
                  <td>${escapeHtml(user.username)}</td>
                  <td><input data-user-name="${user.id}" value="${escapeHtml(user.display_name)}" /></td>
                  <td><select data-user-role="${user.id}"><option value="member" ${user.role === "member" ? "selected" : ""}>部门成员</option><option value="admin" ${user.role === "admin" ? "selected" : ""}>管理员</option></select></td>
                  <td>${statusControl(user)}</td>
                  <td>${fmtDate(user.created_at)}</td>
                  <td>
                    <div class="table-actions">
                      <button class="secondary-btn" data-save-user="${user.id}">保存</button>
                      <button class="danger-btn" data-reset-user-password="${user.id}" data-user-label="${escapeHtml(user.username)}">重置密码</button>
                    </div>
                  </td>
                </tr>
              `,
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;
  body.querySelector("#userForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await api("/api/users", { method: "POST", body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget).entries())) });
    state.catalogs = await api("/api/catalogs");
    toast("用户已新增");
    renderMain();
  });
  body.querySelectorAll("[data-save-user]").forEach((button) => {
    button.addEventListener("click", async () => {
      const id = button.dataset.saveUser;
      const activeInput = body.querySelector(`[data-user-active="${id}"]`);
      await api(`/api/users/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          display_name: body.querySelector(`[data-user-name="${id}"]`).value,
          role: body.querySelector(`[data-user-role="${id}"]`).value,
          status: activeInput ? (activeInput.checked ? "active" : "inactive") : "active",
        }),
      });
      state.catalogs = await api("/api/catalogs");
      toast("用户已保存");
      renderMain();
    });
  });
  body.querySelectorAll("[data-reset-user-password]").forEach((button) => {
    button.addEventListener("click", () => {
      const id = button.dataset.resetUserPassword;
      const username = button.dataset.userLabel;
      const modal = openModal(
        "重置默认密码",
        `
          <p class="detail-summary">确认将用户「${escapeHtml(username)}」的登录密码重置为默认密码「${DEFAULT_USER_PASSWORD}」？</p>
          <div class="row-actions" style="margin-top:14px">
            <button class="secondary-btn" type="button" data-close-modal>取消</button>
            <button class="danger-btn" type="button" data-confirm-reset-user>确认重置</button>
          </div>
        `,
      );
      modal.backdrop.querySelectorAll("[data-close-modal]").forEach((closeButton) => closeButton.addEventListener("click", modal.close));
      modal.backdrop.querySelector("[data-confirm-reset-user]").addEventListener("click", async () => {
        try {
          await api(`/api/users/${id}`, { method: "PUT", body: JSON.stringify({ password: DEFAULT_USER_PASSWORD }) });
          modal.close();
          toast(`用户密码已重置为默认密码 ${DEFAULT_USER_PASSWORD}`);
          renderMain();
        } catch (err) {
          toast(err.message);
        }
      });
    });
  });
}

async function renderAdminDicts(body) {
  const data = await api(`/api/categories/${state.dictionaryType}`);
  body.innerHTML = `
    <div class="dictionary-grid">
      <div class="panel">
        <div class="panel-head"><h2>字典类型</h2></div>
        <div class="panel-body dictionary-menu">
          ${Object.entries(dictLabels)
            .map(([type, label]) => `<button class="${state.dictionaryType === type ? "active" : ""}" data-dict-type="${type}">${label}</button>`)
            .join("")}
        </div>
      </div>
      <div>
        <div class="panel">
          <div class="panel-head"><h2>${dictLabels[state.dictionaryType]}</h2></div>
          <div class="panel-body">
            <form id="dictForm" class="filter-row">
              <input name="name" placeholder="新增名称" required />
              <input name="sort_order" placeholder="排序" value="100" />
              <button class="primary-btn" type="submit">新增</button>
            </form>
          </div>
        </div>
        <div class="table-wrap" style="margin-top:16px">
          <table>
            <thead><tr><th>名称</th><th>排序</th><th>状态</th><th>创建时间</th><th></th></tr></thead>
            <tbody>
              ${data.items
                .map(
                  (item) => `
                    <tr>
                      <td><input data-dict-name="${item.id}" value="${escapeHtml(item.name)}" /></td>
                      <td><input data-dict-sort="${item.id}" value="${item.sort_order}" /></td>
                      <td><select data-dict-active="${item.id}"><option value="1" ${item.active ? "selected" : ""}>启用</option><option value="0" ${!item.active ? "selected" : ""}>停用</option></select></td>
                      <td>${fmtDate(item.created_at)}</td>
                      <td><button class="secondary-btn" data-save-dict="${item.id}">保存</button></td>
                    </tr>
                  `,
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
  body.querySelectorAll("[data-dict-type]").forEach((button) => {
    button.addEventListener("click", () => {
      state.dictionaryType = button.dataset.dictType;
      renderMain();
    });
  });
  body.querySelector("#dictForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    await api(`/api/categories/${state.dictionaryType}`, {
      method: "POST",
      body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget).entries())),
    });
    state.catalogs = await api("/api/catalogs");
    toast("字典项已新增");
    renderMain();
  });
  body.querySelectorAll("[data-save-dict]").forEach((button) => {
    button.addEventListener("click", async () => {
      const id = button.dataset.saveDict;
      await api(`/api/categories/${state.dictionaryType}/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          name: body.querySelector(`[data-dict-name="${id}"]`).value,
          sort_order: body.querySelector(`[data-dict-sort="${id}"]`).value,
          active: body.querySelector(`[data-dict-active="${id}"]`).value,
        }),
      });
      state.catalogs = await api("/api/catalogs");
      toast("字典项已保存");
      renderMain();
    });
  });
}

async function renderAdminLogs(body) {
  const data = await api("/api/admin/logs");
  body.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead><tr><th>时间</th><th>用户</th><th>操作</th><th>对象</th><th>说明</th></tr></thead>
        <tbody>
          ${data.logs
            .map(
              (log) => `
                <tr>
                  <td>${fmtDate(log.created_at)}</td>
                  <td>${escapeHtml(log.user_name || "-")}</td>
                  <td>${escapeHtml(log.action)}</td>
                  <td>${escapeHtml(log.target_type || "-")} #${escapeHtml(log.target_id || "-")}</td>
                  <td>${escapeHtml(log.detail || "")}</td>
                </tr>
              `,
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

boot();
