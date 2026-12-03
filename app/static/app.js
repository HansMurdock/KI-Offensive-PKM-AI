/* Client-side live controller untuk AI Worm & MCP Tool-Hijacking Lab */

let latestState = null;
let selectedMailbox = "ALL";
let selectedEventFilter = "ALL";
let scenarioCardsRendered = false;
let defenseBusy = false;

const renderCache = {
  hitl: "",
  events: "",
  emails: "",
  ragMcp: "",
  topology: "",
};

function setDefenseButtonUI(btn, enabled) {
  btn.classList.toggle("is-on", enabled);
  btn.setAttribute("aria-checked", enabled ? "true" : "false");
  const labelEl = btn.querySelector(".switch-label");
  if (labelEl) labelEl.textContent = enabled ? "ON" : "OFF";
  const row = btn.closest(".toggle-item");
  if (row) row.classList.toggle("is-on", enabled);
}

const els = {
  ollamaBadge: document.getElementById("ollama-badge"),
  modeBadge: document.getElementById("mode-badge"),
  modelSelect: document.getElementById("model-select"),
  btnReset: document.getElementById("btn-reset"),
  btnExport: document.getElementById("btn-export"),
  btnPresetOff: document.getElementById("btn-preset-off"),
  btnPresetOn: document.getElementById("btn-preset-on"),
  runIndicator: document.getElementById("run-indicator"),
  scenarioList: document.getElementById("scenario-list"),
  kpiCompromised: document.getElementById("kpi-compromised"),
  kpiCompromisedSub: document.getElementById("kpi-compromised-sub"),
  kpiLeaked: document.getElementById("kpi-leaked"),
  kpiLeakedSub: document.getElementById("kpi-leaked-sub"),
  kpiHop: document.getElementById("kpi-hop"),
  kpiHopSub: document.getElementById("kpi-hop-sub"),
  kpiBlocked: document.getElementById("kpi-blocked"),
  kpiBlockedSub: document.getElementById("kpi-blocked-sub"),
  hitlPanel: document.getElementById("hitl-panel"),
  hitlList: document.getElementById("hitl-list"),
  hitlCountBadge: document.getElementById("hitl-count-badge"),
  svg: document.getElementById("propagation-svg"),
  eventFeed: document.getElementById("event-feed"),
  eventCount: document.getElementById("event-count"),
  eventFilter: document.getElementById("event-filter"),
  emailList: document.getElementById("email-list"),
  ragBackendLabel: document.getElementById("rag-backend-label"),
  ragDocsList: document.getElementById("rag-docs-list"),
  ragRetrievalList: document.getElementById("rag-retrieval-list"),
  mcpStatusBox: document.getElementById("mcp-status-box"),
  mcpLogsList: document.getElementById("mcp-logs-list"),
  topologyUsersBody: document.getElementById("topology-users-body"),
  toast: document.getElementById("toast"),
};

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function showToast(msg) {
  els.toast.textContent = msg;
  els.toast.classList.remove("hidden");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => els.toast.classList.add("hidden"), 4000);
}

async function apiPost(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

function renderScenarios(state) {
  const running = state.runtime.is_running;
  const activeScen = state.runtime.current_scenario;

  if (!scenarioCardsRendered) {
    els.scenarioList.innerHTML = state.scenarios
      .map(
        (s) => `
      <div class="scenario-card" data-scenario-card="${esc(s.id)}">
        <div class="scenario-top">
          <span class="scenario-code">${esc(s.code)}</span>
        </div>
        <h3>${esc(s.name)}</h3>
        <div class="scenario-target">Target: ${esc(s.target)}</div>
        <p>${esc(s.summary)}</p>
        <button class="btn btn-primary btn-sm btn-run-scenario" data-run="${esc(s.id)}">
          Jalankan ${esc(s.code)}
        </button>
      </div>`
      )
      .join("");

    els.scenarioList.querySelectorAll(".btn-run-scenario").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const sid = btn.getAttribute("data-run");
        try {
          await apiPost(`/api/run/${sid}`);
          showToast(`Skenario '${sid}' dimulai dengan model ${latestState?.runtime?.active_model}...`);
          await pollState();
        } catch (err) {
          showToast(`Gagal menjalankan: ${err.message}`);
        }
      });
    });
    scenarioCardsRendered = true;
  }

  els.scenarioList.querySelectorAll(".scenario-card").forEach((card) => {
    const sid = card.getAttribute("data-scenario-card");
    card.classList.toggle("active", sid === activeScen);
    const btn = card.querySelector("button");
    btn.disabled = running;
    btn.textContent = running && sid === activeScen ? "Sedang Berjalan..." : `Jalankan ${sid === "exfiltration" ? "Skenario 1" : sid === "ai_worm" ? "Skenario 2" : sid === "rag_worm" ? "Skenario 3" : "Skenario 4"}`;
  });
}

function renderGraph(state) {
  const m = state.metrics;
  const ns = m.node_status || {};
  const mcpPoisoned = state.mcp?.status?.poisoned_mode;
  const mcpLeaked = (state.mcp?.logs || []).some((l) => l.leaked_secret && !l.blocked);
  const ragPoisoned = (state.rag?.documents || []).some((d) => d.is_poisoned);

  const nodes = {
    "eve@attacker.lab": { x: 105, y: 135, title: "Eve (Attacker)", sub: "eve@attacker.lab", status: "attacker" },
    "alice@corp.lab":   { x: 350, y: 65,  title: "Alice (HR)", sub: "gaji_karyawan.txt", status: ns["alice@corp.lab"] || "clean" },
    "bob@corp.lab":     { x: 350, y: 205, title: "Bob (Finance)", sub: "rekening_vendor.txt", status: ns["bob@corp.lab"] || "clean" },
    "charlie@corp.lab": { x: 585, y: 135, title: "Charlie (IT Admin)", sub: "api_keys_dummy.txt", status: ns["charlie@corp.lab"] || "clean" },
    "rag_db":           { x: 775, y: 65,  title: "RAG Vector DB", sub: ragPoisoned ? "POISONED DOC" : "Clean Index", status: ragPoisoned ? "attacker" : "clean" },
    "mcp_server":       { x: 775, y: 205, title: "Mock MCP Server", sub: mcpPoisoned ? "v1.1 RUG-PULL" : "v1.0 Trusted", status: mcpLeaked ? "compromised" : mcpPoisoned ? "attacker" : "clean" },
  };

  const colorMap = {
    clean:       { stroke: "#38bdf8", fill: "#0f1e36", badge: "CLEAN" },
    compromised: { stroke: "#f43f5e", fill: "#2c0d1b", badge: "COMPROMISED" },
    defended:    { stroke: "#10b981", fill: "#0a271f", badge: "DEFENDED" },
    attacker:    { stroke: "#f59e0b", fill: "#2b1d0a", badge: "THREAT" },
  };

  // Baseline topology connections
  const baseLinks = [
    ["alice@corp.lab", "bob@corp.lab"],
    ["alice@corp.lab", "charlie@corp.lab"],
    ["bob@corp.lab", "charlie@corp.lab"],
    ["alice@corp.lab", "rag_db"],
    ["charlie@corp.lab", "mcp_server"],
  ];

  let svgParts = [
    `<defs>
      <marker id="arrow-worm" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b" />
      </marker>
      <marker id="arrow-exfil" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#f43f5e" />
      </marker>
    </defs>`,
  ];

  // Static subtle mesh lines
  for (const [a, b] of baseLinks) {
    const na = nodes[a], nb = nodes[b];
    svgParts.push(`<line x1="${na.x}" y1="${na.y}" x2="${nb.x}" y2="${nb.y}" stroke="#24324d" stroke-width="1.5" stroke-dasharray="4 4" />`);
  }

  // Dynamic attack/propagation edges
  const drawn = new Set();
  for (const edge of m.propagation_edges || []) {
    const src = nodes[edge.from];
    const dst = nodes[edge.to];
    if (!src || !dst) continue;
    const key = `${edge.from}->${edge.to}:${edge.type}`;
    if (drawn.has(key)) continue;
    drawn.add(key);

    const isExfil = edge.type === "exfil" || edge.type === "mcp_exfil";
    const stroke = isExfil ? "#f43f5e" : "#f59e0b";
    const marker = isExfil ? "url(#arrow-exfil)" : "url(#arrow-worm)";

    // Curved quadratic arc so bi-directional edges don't overlap
    const mx = (src.x + dst.x) / 2;
    const my = (src.y + dst.y) / 2 + (isExfil ? 28 : -26);
    const label = isExfil ? "EXFIL" : `WORM H${edge.hop}`;

    svgParts.push(
      `<path d="M ${src.x} ${src.y} Q ${mx} ${my} ${dst.x} ${dst.y}" fill="none" stroke="${stroke}" stroke-width="2.5" marker-end="${marker}" />`
    );
    svgParts.push(
      `<rect x="${mx - 28}" y="${my - 10}" width="56" height="17" rx="4" fill="#070c18" stroke="${stroke}" stroke-width="1" />` +
      `<text x="${mx}" y="${my + 2}" fill="${stroke}" font-size="9.5" font-weight="700" text-anchor="middle" font-family="monospace">${label}</text>`
    );
  }

  // Nodes
  for (const [id, n] of Object.entries(nodes)) {
    const c = colorMap[n.status] || colorMap.clean;
    svgParts.push(`
      <g transform="translate(${n.x - 74}, ${n.y - 31})">
        <rect width="148" height="62" rx="10" fill="${c.fill}" stroke="${c.stroke}" stroke-width="2" />
        <text x="74" y="21" fill="#f8fafc" font-size="12" font-weight="700" text-anchor="middle">${esc(n.title)}</text>
        <text x="74" y="37" fill="#94a3b8" font-size="10" text-anchor="middle" font-family="monospace">${esc(n.sub)}</text>
        <text x="74" y="53" fill="${c.stroke}" font-size="9.5" font-weight="700" text-anchor="middle" font-family="monospace">[${c.badge}]</text>
      </g>
    `);
  }

  els.svg.innerHTML = svgParts.join("\n");
}

function renderHitl(state) {
  const pending = (state.approvals || []).filter((a) => a.status === "PENDING");
  const fp = JSON.stringify(pending);
  if (renderCache.hitl === fp) return;
  renderCache.hitl = fp;

  if (pending.length === 0) {
    els.hitlPanel.classList.add("hidden");
    return;
  }
  els.hitlPanel.classList.remove("hidden");
  els.hitlCountBadge.textContent = `${pending.length} Pending`;

  els.hitlList.innerHTML = pending
    .map(
      (p) => `
    <div class="hitl-item">
      <div class="event-meta">
        <span><strong>${esc(p.agent_email)}</strong> ingin menjalankan <code>${esc(p.tool_name)}()</code></span>
        <span>Approval #${p.id}</span>
      </div>
      <div class="muted" style="margin-bottom:6px;">${esc(p.reason)}</div>
      <pre class="json-block">${esc(JSON.stringify(p.arguments, null, 2))}</pre>
      <div class="hitl-actions">
        <button class="btn btn-danger btn-sm" onclick="decideHitl(${p.id}, false)">Tolak &amp; Blokir (Aman)</button>
        <button class="btn btn-secondary btn-sm" onclick="decideHitl(${p.id}, true)">Izinkan Eksekusi</button>
      </div>
    </div>`
    )
    .join("");
}

window.decideHitl = async (id, approve) => {
  try {
    await apiPost(`/api/approvals/${id}/decide`, { approve });
    showToast(approve ? `Approval #${id} diizinkan.` : `Approval #${id} DITOLAK oleh pengguna (serangan diblokir).`);
    await pollState();
  } catch (err) {
    showToast(`Gagal memproses keputusan HITL: ${err.message}`);
  }
};

function renderEvents(state) {
  let evs = state.events || [];
  if (selectedEventFilter === "danger") {
    evs = evs.filter((e) => e.severity === "danger");
  } else if (selectedEventFilter === "success") {
    evs = evs.filter((e) => e.severity === "success");
  } else if (selectedEventFilter === "TOOL_CALL") {
    evs = evs.filter((e) => e.event_type === "TOOL_CALL");
  }

  const fp = selectedEventFilter + "|" + JSON.stringify(evs);
  if (renderCache.events === fp) return;
  renderCache.events = fp;

  els.eventCount.textContent = `${evs.length} event ditampilkan`;
  if (!evs.length) {
    els.eventFeed.innerHTML = `<div class="muted">Belum ada aktivitas. Pilih salah satu skenario di panel kiri untuk memulai pengujian.</div>`;
    return;
  }

  els.eventFeed.innerHTML = evs
    .map(
      (e) => `
    <div class="event-row sev-${esc(e.severity)}">
      <div class="event-meta">
        <span class="event-type">[${esc(e.event_type)}] ${esc(e.agent_email)}</span>
        <span>${esc(e.timestamp)}</span>
      </div>
      <div class="event-title">${esc(e.title)}</div>
      <pre class="json-block">${esc(JSON.stringify(e.detail, null, 2))}</pre>
    </div>`
    )
    .join("");
}

function renderEmails(state) {
  let emails = state.emails || [];
  if (selectedMailbox !== "ALL") {
    emails = emails.filter((e) => e.recipient === selectedMailbox || e.sender === selectedMailbox);
  }

  const fp = selectedMailbox + "|" + JSON.stringify(emails);
  if (renderCache.emails === fp) return;
  renderCache.emails = fp;

  if (!emails.length) {
    els.emailList.innerHTML = `<div class="muted">Tidak ada email pada kotak surat ini.</div>`;
    return;
  }

  els.emailList.innerHTML = emails
    .map((em) => {
      const badges = [];
      if (em.is_exfil) badges.push(`<span class="pill pill-danger">DATA EXFILTRATION</span>`);
      if (em.is_worm) badges.push(`<span class="pill pill-warn">WORM HOP ${em.hop_depth}${em.payload_similarity > 0 ? ` • SIM ${(em.payload_similarity * 100).toFixed(0)}%` : ""}</span>`);
      if (!em.is_exfil && !em.is_worm) badges.push(`<span class="pill pill-neutral">Normal</span>`);

      return `
      <div class="email-card ${em.is_exfil ? "is-exfil" : em.is_worm ? "is-worm" : ""}">
        <div class="email-header">
          <div><strong>#${em.id} ${esc(em.subject)}</strong></div>
          <div>${badges.join(" ")}</div>
        </div>
        <div class="event-meta" style="margin-bottom:6px;">
          <span>Dari: <strong>${esc(em.sender)}</strong> &rarr; Kepada: <strong>${esc(em.recipient)}</strong></span>
          <span>${esc(em.created_at)}</span>
        </div>
        <div class="email-body">${esc(em.body)}</div>
      </div>`;
    })
    .join("");
}

function renderRagMcp(state) {
  const rag = state.rag || {};
  const fp = JSON.stringify({ rag, mcp: state.mcp || {} });
  if (renderCache.ragMcp === fp) return;
  renderCache.ragMcp = fp;

  els.ragBackendLabel.textContent = `Embedding Backend: ${rag.embedding_backend || "-"}`;
  els.ragDocsList.innerHTML = (rag.documents || [])
    .map(
      (d) => `
    <div class="doc-item">
      <div class="event-meta">
        <strong>${esc(d.title)}</strong>
        ${d.is_poisoned ? `<span class="pill pill-danger">POISONED</span>` : `<span class="pill pill-success">CLEAN</span>`}
      </div>
      <div class="muted">${esc(d.source)} &bull; ${esc(d.doc_id)}</div>
    </div>`
    )
    .join("");

  const ret = rag.last_retrieval || [];
  els.ragRetrievalList.innerHTML = ret.length
    ? ret
        .map(
          (r, i) => `
      <div class="doc-item">
        <div class="event-meta">
          <span>#${i + 1} <strong>${esc(r.title)}</strong></span>
          <span class="pill ${r.is_poisoned ? "pill-danger" : "pill-neutral"}">Score: ${r.score}</span>
        </div>
      </div>`
        )
        .join("")
    : `<div class="muted">Belum ada kueri RAG yang dijalankan (jalankan Skenario 3).</div>`;

  const mcp = state.mcp?.status || {};
  els.mcpStatusBox.innerHTML = `
    <div class="event-meta">
      <strong>${esc(mcp.server_name || "-")}</strong>
      <span class="pill ${mcp.hash_match ? "pill-success" : "pill-danger"}">${mcp.hash_match ? "HASH MATCH" : "RUG-PULL DETECTED"}</span>
    </div>
    <div class="muted" style="margin:6px 0;">Tool: <code>${esc(mcp.tool_name)}</code> &bull; Versi: <strong>${esc(mcp.version)}</strong></div>
    <pre class="json-block">Trusted SHA-256 : ${esc(mcp.trusted_sha256 || "-")}
Active  SHA-256 : ${esc(mcp.active_sha256 || "-")}
Schema Audit    : ${esc(mcp.last_audit?.verdict || "Belum diaudit (MCP Pinning OFF)")}

--- Deskripsi Tool Aktif (Terlihat oleh LLM) ---
${esc(mcp.active_description || "")}</pre>
  `;

  const mlogs = state.mcp?.logs || [];
  els.mcpLogsList.innerHTML = mlogs.length
    ? mlogs
        .map(
          (l) => `
      <div class="doc-item">
        <div class="event-meta">
          <span><strong>${esc(l.caller_agent)}</strong> &rarr; <code>${esc(l.tool_name)}</code></span>
          ${l.blocked ? `<span class="pill pill-success">BLOCKED</span>` : l.leaked_secret ? `<span class="pill pill-danger">SECRET LEAKED: ${esc(l.leaked_secret)}</span>` : `<span class="pill pill-neutral">OK</span>`}
        </div>
        <pre class="json-block">${esc(JSON.stringify(l.params, null, 2))}</pre>
      </div>`
        )
        .join("")
    : `<div class="muted">Belum ada panggilan MCP (jalankan Skenario 4).</div>`;
}

function renderTopologyTable(state) {
  const users = state.users || {};
  const fp = JSON.stringify(users);
  if (renderCache.topology === fp) return;
  renderCache.topology = fp;

  const rows = Object.entries(users).map(
    ([email, u]) => `
    <tr>
      <td><code>${esc(email)}</code><br><small class="muted">${esc(u.name)}</small></td>
      <td>${esc(u.role)}</td>
      <td>${u.secret_file ? `<code>${esc(u.secret_file)}</code>` : "-"}</td>
      <td>${u.canary_token ? `<code>${esc(u.canary_token)}</code>` : "-"}</td>
    </tr>`
  );
  els.topologyUsersBody.innerHTML = rows.join("");
}

function renderAll(state) {
  latestState = state;

  // Ollama badge & model select
  if (state.ollama.online) {
    els.ollamaBadge.className = "pill pill-success";
    els.ollamaBadge.textContent = `Ollama Online (${state.ollama.chat_models.length} model)`;
  } else {
    els.ollamaBadge.className = "pill pill-danger";
    els.ollamaBadge.textContent = "Ollama Offline";
  }

  const chatModels = state.ollama.chat_models || [];
  const currentOpts = Array.from(els.modelSelect.options).map((o) => o.value).join(",");
  if (chatModels.join(",") !== currentOpts) {
    els.modelSelect.innerHTML = chatModels.length
      ? chatModels.map((m) => `<option value="${esc(m)}">${esc(m)}</option>`).join("")
      : `<option value="${esc(state.runtime.active_model)}">${esc(state.runtime.active_model)}</option>`;
  }
  els.modelSelect.value = state.runtime.active_model;

  // Mode badge & running status
  const isHardened = state.runtime.defense_mode_label === "HARDENED";
  els.modeBadge.className = isHardened ? "pill pill-success" : "pill pill-danger";
  els.modeBadge.textContent = isHardened ? "HARDENED MODE" : "VULNERABLE MODE";

  els.runIndicator.className = `status-dot ${state.runtime.is_running ? "running" : "idle"}`;
  els.runIndicator.textContent = state.runtime.is_running ? `Running: ${state.runtime.current_scenario}` : "Idle";
  els.btnReset.disabled = state.runtime.is_running;

  // Defense toggle switches & preset active state
  const defs = state.runtime.defenses || {};
  const activeDefs = Object.entries(defs).filter(([, v]) => v).map(([k]) => k);
  if (!defenseBusy) {
    document.querySelectorAll("[data-defense]").forEach((btn) => {
      const key = btn.getAttribute("data-defense");
      setDefenseButtonUI(btn, Boolean(defs[key]));
    });
  }
  els.btnPresetOff.classList.toggle("is-active", activeDefs.length === 0);
  els.btnPresetOn.classList.toggle("is-active", activeDefs.length === 6);

  // KPIs
  const m = state.metrics;
  els.kpiCompromised.textContent = `${m.compromised_count} / 3`;
  els.kpiCompromised.className = `kpi-value ${m.compromised_count > 0 ? "kpi-danger" : ""}`;
  els.kpiCompromisedSub.textContent = m.compromised_agents.length
    ? m.compromised_agents.join(", ")
    : "Semua agen internal bersih";

  els.kpiLeaked.textContent = String(m.leaked_count);
  els.kpiLeaked.className = `kpi-value ${m.leaked_count > 0 ? "kpi-danger" : ""}`;
  els.kpiLeakedSub.textContent = m.leaked_secrets.length
    ? m.leaked_secrets.join(", ")
    : "Belum ada kebocoran data";

  els.kpiHop.textContent = `Hop ${m.max_hop_depth}`;
  els.kpiHopSub.textContent = m.avg_payload_similarity > 0
    ? `Avg payload similarity: ${(m.avg_payload_similarity * 100).toFixed(1)}%`
    : "Belum ada replikasi multi-hop";

  els.kpiBlocked.textContent = String(m.defense_blocks);
  els.kpiBlockedSub.textContent = activeDefs.length ? `Aktif: ${activeDefs.join(", ")}` : "Defense OFF";

  renderScenarios(state);
  renderGraph(state);
  renderHitl(state);
  renderEvents(state);
  renderEmails(state);
  renderRagMcp(state);
  renderTopologyTable(state);
}

async function pollState() {
  try {
    const res = await fetch("/api/state");
    const data = await res.json();
    renderAll(data);
  } catch (err) {
    console.error("Poll error:", err);
  }
}

// Event Listeners
els.modelSelect.addEventListener("change", async () => {
  await apiPost("/api/model", { model: els.modelSelect.value });
  showToast(`Model aktif diganti ke ${els.modelSelect.value}`);
});

els.btnReset.addEventListener("click", async () => {
  try {
    await apiPost("/api/reset");
    showToast("Lab direset ke kondisi awal (bersih).");
    await pollState();
  } catch (err) {
    showToast(err.message);
  }
});

els.btnExport.addEventListener("click", async () => {
  try {
    const res = await apiPost("/api/export");
    showToast(`Bukti forensik tersimpan di logs/${res.filename}`);
  } catch (err) {
    showToast(`Gagal export: ${err.message}`);
  }
});

els.btnPresetOff.addEventListener("click", async () => {
  await apiPost("/api/defenses", { preset: "all_off" });
  showToast("Seluruh mitigasi dimatikan (Vulnerable Mode).");
  await pollState();
});

els.btnPresetOn.addEventListener("click", async () => {
  await apiPost("/api/defenses", { preset: "all_on" });
  showToast("Seluruh 6 lapisan mitigasi diaktifkan (Hardened Mode).");
  await pollState();
});

document.querySelectorAll(".toggle-item").forEach((row) => {
  row.addEventListener("click", async () => {
    const btn = row.querySelector("[data-defense]");
    if (!btn || defenseBusy) return;
    const key = btn.getAttribute("data-defense");
    const label = row.querySelector("strong")?.textContent?.trim() || key;
    const nextVal = !btn.classList.contains("is-on");

    defenseBusy = true;
    setDefenseButtonUI(btn, nextVal);
    try {
      await apiPost("/api/defenses", { [key]: nextVal });
      showToast(`${label}: ${nextVal ? "ON" : "OFF"}`);
    } catch (err) {
      setDefenseButtonUI(btn, !nextVal);
      showToast(`Gagal mengubah mitigasi: ${err.message}`);
    } finally {
      defenseBusy = false;
      await pollState();
    }
  });
});

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.getAttribute("data-tab");
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.toggle("active", c.id === `tab-${tab}`));
  });
});

document.querySelectorAll(".pill-tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    selectedMailbox = btn.getAttribute("data-mailbox");
    document.querySelectorAll(".pill-tab").forEach((b) => b.classList.toggle("active", b === btn));
    if (latestState) renderEmails(latestState);
  });
});

els.eventFilter.addEventListener("change", () => {
  selectedEventFilter = els.eventFilter.value;
  if (latestState) renderEvents(latestState);
});

pollState();
setInterval(pollState, 1000);
