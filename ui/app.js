/* ============================================================
 *  Detección de entorno y shim para modo web (FastAPI)
 * ============================================================ */
const isPyWebView = typeof window.pywebview !== "undefined";

if (!isPyWebView) {
    // Permitir ?key=... la primera vez y guardarla en localStorage
    const params = new URLSearchParams(window.location.search);
    if (params.has("key")) {
        localStorage.setItem("phg_api_key", params.get("key"));
        window.history.replaceState({}, document.title, window.location.pathname);
    }

    const apiKey = localStorage.getItem("phg_api_key") || "";

    const apiFetch = (url, opts = {}) => {
        const headers = Object.assign({}, opts.headers || {});
        if (apiKey) headers["X-API-Key"] = apiKey;
        return fetch(url, Object.assign({}, opts, { headers }));
    };

    window.pywebview = {
        api: {
            get_version: () =>
                apiFetch("/api/version").then(r => {
                    if (r.status === 401) throw new Error("401 Unauthorized: API Key inválida o ausente");
                    return r.json();
                }).then(d => d.version),
            get_tabs: () =>
                apiFetch("/api/tabs").then(r => {
                    if (r.status === 401) throw new Error("401 Unauthorized: API Key inválida o ausente");
                    return r.json();
                }),
            get_module: (name) =>
                apiFetch(`/api/module/${encodeURIComponent(name)}`).then(r => {
                    if (r.status === 401) return { ok: false, error: "401 Unauthorized: API Key inválida o ausente" };
                    return r.json();
                }),
            get_global_alerts: () =>
                apiFetch("/api/global_alerts").then(r => r.json()),
        }
    };
}

/* ============================================================
 *  Estado global
 * ============================================================ */
let themes = [];
let activeModule = null;
let activeCategory = "";
let refreshTimer = null;

/* ============================================================
 *  Inicialización
 * ============================================================ */
async function initApp() {
    // 1. Versión en la cabecera
    try {
        const ver = await window.pywebview.api.get_version();
        const verEl = document.getElementById("app-version");
        if (verEl) verEl.textContent = `v${ver}`;
    } catch (e) {
        console.warn("No se pudo obtener la versión:", e);
    }

    // 2. Cargar árbol de temas y módulos
    try {
        themes = await window.pywebview.api.get_tabs();
    } catch (e) {
        themes = [];
        const container = document.getElementById("module-content");
        if (container) {
            container.innerHTML = `<div class="alert critical">Error cargando menú: ${e}</div>`;
        }
        return;
    }
    renderSidebar();

    // 3. Seleccionar módulo inicial (último guardado o el primero)
    const last = localStorage.getItem("phg_active_module");
    let found = false;
    if (last) {
        for (const t of themes) {
            const m = t.modules.find(x => x.name === last);
            if (m) {
                selectModule(m.name, m.category);
                found = true;
                break;
            }
        }
    }
    if (!found && themes.length && themes[0].modules.length) {
        const first = themes[0].modules[0];
        selectModule(first.name, first.category);
    }

    // 4. Refresco automático cada 30 s
    refreshTimer = setInterval(() => {
        if (activeModule) loadModule(activeModule, activeCategory);
    }, 30000);
}

/* ============================================================
 *  Menú lateral (acordeón por temas)
 * ============================================================ */
function renderSidebar() {
    const container = document.getElementById("theme-list");
    if (!container) return;
    container.innerHTML = "";

    themes.forEach((t, idx) => {
        const themeEl = document.createElement("div");
        themeEl.className = "theme" + (idx === 0 ? " open" : "");

        const header = document.createElement("div");
        header.className = "theme-header";
        header.innerHTML = `<span>${t.theme}</span><span class="arrow">▶</span>`;
        header.onclick = () => themeEl.classList.toggle("open");

        const items = document.createElement("div");
        items.className = "theme-items";

        t.modules.forEach(m => {
            const link = document.createElement("div");
            link.className = "module-link";
            link.dataset.name = m.name;
            link.textContent = m.category;
            link.onclick = () => selectModule(m.name, m.category);
            items.appendChild(link);
        });

        themeEl.appendChild(header);
        themeEl.appendChild(items);
        container.appendChild(themeEl);
    });
}

function selectModule(name, category) {
    activeModule = name;
    activeCategory = category || name;

    document.querySelectorAll(".module-link").forEach(el => {
        const isActive = el.dataset.name === name;
        el.classList.toggle("active", isActive);
        if (isActive) {
            const themeEl = el.closest(".theme");
            if (themeEl) themeEl.classList.add("open");
        }
    });

    localStorage.setItem("phg_active_module", name);
    loadModule(name, activeCategory);
}

/* ============================================================
 *  Carga y renderizado del módulo seleccionado
 * ============================================================ */
async function loadModule(name, category = name) {
    const container = document.getElementById("module-content");
    if (!container) return;

    container.innerHTML = `<p class="loading">Cargando ${category}...</p>`;

    let data;
    try {
        data = await window.pywebview.api.get_module(name);
    } catch (e) {
        container.innerHTML = `<div class="alert critical">Error llamando al backend: ${e}</div>`;
        return;
    }

    const tsEl = document.getElementById("timestamp");
    if (data && data.timestamp && tsEl) {
        tsEl.textContent = `Actualizado: ${new Date(data.timestamp).toLocaleString()}`;
    }

    if (!data || !data.ok) {
        container.innerHTML = `<div class="alert critical">${(data && data.error) || "Error desconocido"}</div>`;
        return;
    }

    const itemsHtml = (data.items || []).map(it => `
        <tr>
            <td>${it.label}</td>
            <td>${it.value}</td>
            <td><span class="badge ${it.status}">${it.status}</span></td>
        </tr>
    `).join("");

    const alertsHtml = (data.alerts && data.alerts.length)
        ? data.alerts.map(a => `<div class="alert ${a.level}">${a.msg}</div>`).join("")
        : '<div class="alert ok">Sin alertas</div>';

    container.innerHTML = `
        <section class="panel">
            <h2>Alertas</h2>
            <div class="alerts">${alertsHtml}</div>
        </section>
        <section class="panel">
            <h2>Indicadores · ${category}</h2>
            <table>
                <thead>
                    <tr><th>Indicador</th><th>Valor</th><th>Estado</th></tr>
                </thead>
                <tbody>
                    ${itemsHtml}
                </tbody>
            </table>
        </section>
    `;
}

/* ============================================================
 *  Arranque según entorno
 * ============================================================ */
if (isPyWebView) {
    window.addEventListener("pywebviewready", initApp);
} else {
    if (document.readyState === "loading") {
        window.addEventListener("DOMContentLoaded", initApp);
    } else {
        initApp();
    }
}
