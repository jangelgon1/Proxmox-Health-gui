let tabs = [];

window.addEventListener("pywebviewready", async () => {
    tabs = await window.pywebview.api.get_tabs();
    renderTabs();
    if (tabs.length) loadModule(tabs[0].name);
    setInterval(() => {
        const active = document.querySelector(".tab.active");
        if (active) loadModule(active.dataset.name);
    }, 30000);
});

function renderTabs() {
    const nav = document.getElementById("tabs");
    nav.innerHTML = tabs.map((t, i) =>
        `<button class="tab ${i === 0 ? "active" : ""}" data-name="${t.name}">${t.category}</button>`
    ).join("");
    nav.querySelectorAll(".tab").forEach(btn => {
        btn.onclick = () => {
            document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            loadModule(btn.dataset.name);
        };
    });
}

function renderMaquinasArrancadas(data) {
    const vms = data.items.filter(it => it.label.startsWith("VM "));
    const cts = data.items.filter(it => it.label.startsWith("CT "));
    const otros = data.items.filter(it => !it.label.startsWith("VM ") && !it.label.startsWith("CT "));

    const table = (rows, title) => `
        <section class="panel">
            <h2>${title}</h2>
            <table>
                <tr><th>Máquina</th><th>Detalle</th><th>Estado</th></tr>
                ${rows.map(it => `<tr><td>${it.label}</td><td>${it.value}</td>
                    <td><span class="badge ${it.status}">${it.status}</span></td></tr>`).join("")}
            </table>
        </section>`;

    return `
        <section class="panel">
            <h2>Resumen</h2>
            <table>
                <tr><th>Indicador</th><th>Valor</th><th>Estado</th></tr>
                ${otros.map(it => `<tr><td>${it.label}</td><td>${it.value}</td>
                    <td><span class="badge ${it.status}">${it.status}</span></td></tr>`).join("")}
            </table>
        </section>
        ${table(vms, "VMs QEMU arrancadas")}
        ${table(cts, "Contenedores LXC arrancados")}
    `;
}

async function loadModule(name) {
    const container = document.getElementById("module-content");
    const data = await window.pywebview.api.get_module(name);
    document.getElementById("timestamp").textContent =
        `Actualizado: ${new Date(data.timestamp).toLocaleString()}`;

    if (name === "maquinas_arrancadas") {
        container.innerHTML = renderMaquinasArrancadas(data);
        return;
    }

    if (!data.ok) {
        container.innerHTML = `<div class="alert critical">${data.error}</div>`;
        return;
    }

    const itemsHtml = data.items.map(it => `
        <tr>
            <td>${it.label}</td>
            <td>${it.value}</td>
            <td><span class="badge ${it.status}">${it.status}</span></td>
        </tr>
    `).join("");

    const alertsHtml = data.alerts.length
        ? data.alerts.map(a => `<div class="alert ${a.level}">${a.msg}</div>`).join("")
        : '<div class="alert ok">Sin alertas</div>';

    container.innerHTML = `
        <section class="panel">
            <h2>Alertas</h2>
            <div class="alerts">${alertsHtml}</div>
        </section>
        <section class="panel">
            <h2>Indicadores</h2>
            <table>
                <tr><th>Indicador</th><th>Valor</th><th>Estado</th></tr>
                ${itemsHtml}
            </table>
        </section>
    `;
}
