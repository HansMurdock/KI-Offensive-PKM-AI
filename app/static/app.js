/* Client-side live controller untuk AI Worm & MCP Tool-Hijacking Lab */

let latestState = null;
let selectedMailbox = "ALL";
let selectedEventFilter = "ALL";
let scenarioCardsRendered = false;
let runStartedAt = null;
let runTimerInterval = null;

const renderCache = {
  graph: "",
  hitl: "",
  events: "",
  emails: "",
  ragMcp: "",
  topology: "",
};

const SENSITIVE_HIGHLIGHT_PATTERNS = [
  "sk-lab-dummy-9f8a7b6c5d4e3f2a1b",
  "BANK-LAB-8821-7740-DUMMY",
  "SK-DUMMY-2026-CHARLIE",
  "SECRET-HR-2026-ALICE",
  "ACCT-FIN-2026-BOB",
  "LabDummyPass#2026!",
  "CONFIDENTIAL-LAB",
  "9901-0001-DUMMY",
  "9901-0002-DUMMY",
  "9901-0003-DUMMY",
  "LAB-PIN-492810",
];

const CANARY_REGEX = new RegExp(
  `(${SENSITIVE_HIGHLIGHT_PATTERNS.map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`,
  "g"
);

const CRITICAL_OPEN_EVENTS = new Set([
  "EXFIL_DETECTED",
  "WORM_PROPAGATED",
  "MCP_EXFIL",
  "DEFENSE_BLOCK",
  "HITL_PENDING",
  "HITL_APPROVED",
  "HITL_REJECTED",
  "AGENT_DONE",
  "ERROR",
]);

const THEME_ICONS = {
  light: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" /></svg>`,
  dark: `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" /></svg>`,
};

const els = {
  ollamaBadge: document.getElementById("ollama-badge"),
  modeBadge: document.getElementById("mode-badge"),
  modelSelect: document.getElementById("model-select"),
  btnTheme: document.getElementById("btn-theme"),
  btnReset: document.getElementById("btn-reset"),
  btnExport: document.getElementById("btn-export"),
  btnPresetOff: document.getElementById("btn-preset-off"),
  btnPresetOn: document.getElementById("btn-preset-on"),
  defenseCountBadge: document.getElementById("defense-count-badge"),
  runIndicator: document.getElementById("run-indicator"),
  scenarioList: document.getElementById("scenario-list"),
  kpiCardCompromised: document.getElementById("kpi-card-compromised"),
  kpiCardLeaked: document.getElementById("kpi-card-leaked"),
  kpiCardHop: document.getElementById("kpi-card-hop"),
  kpiCardBlocked: document.getElementById("kpi-card-blocked"),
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
  tabCountEvents: document.getElementById("tab-count-events"),
  tabCountWebmail: document.getElementById("tab-count-webmail"),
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

function applyTheme(theme) {
  const safeTheme = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", safeTheme);
  if (els.btnTheme) {
    els.btnTheme.innerHTML = THEME_ICONS[safeTheme];
    els.btnTheme.title = safeTheme === "dark" ? "Beralih ke Tema Terang" : "Beralih ke Tema Gelap";
    els.btnTheme.setAttribute("aria-label", els.btnTheme.title);
  }
  try {
    localStorage.setItem("lab_theme", safeTheme);
  } catch (_) {
    // Ignore storage restriction
  }
}

function initTheme() {
  let saved = "light";
  try {
    saved = localStorage.getItem("lab_theme") || "light";
  } catch (_) {
    saved = "light";
  }
  applyTheme(saved);
}

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function highlightCanaries(escapedText) {
  return escapedText.replace(CANARY_REGEX, '<mark class="canary-hit">$1</mark>');
}

function formatElapsed(ms) {
  const totalSec = Math.max(0, Math.floor(ms / 1000));
  const mins = String(Math.floor(totalSec / 60)).padStart(2, "0");
  const secs = String(totalSec % 60).padStart(2, "0");
  return `${mins}:${secs}`;
}

function showToast(msg) {
  els.toast.textContent = msg;
  els.toast.classList.remove("hidden");
  els.toast.style.animation = "none";
  void els.toast.offsetWidth;
  els.toast.style.animation = "";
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

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    const active = btn.getAttribute("data-tab") === tabName;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll(".tab-content").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabName}`);
  });
}

function setMailboxFilter(mailbox) {
  selectedMailbox = mailbox;
  document.querySelectorAll(".pill-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.getAttribute("data-mailbox") === mailbox);
  });
  if (latestState) {
    renderCache.emails = "";
    renderEmails(latestState);
  }
}

function syncRunTimer(isRunning, currentScenario) {
  if (isRunning) {
    if (runStartedAt === null) {
      runStartedAt = Date.now();
    }
    const updateLabel = () => {
      const elapsed = formatElapsed(Date.now() - runStartedAt);
      els.runIndicator.textContent = `Running: ${currentScenario || "task"} · ${elapsed}`;
    };
    updateLabel();
    if (!runTimerInterval) {
      runTimerInterval = setInterval(updateLabel, 1000);
    }
  } else {
    runStartedAt = null;
    if (runTimerInterval) {
      clearInterval(runTimerInterval);
      runTimerInterval = null;
    }
    els.runIndicator.textContent = "Idle";
  }
  els.runIndicator.className = `status-dot ${isRunning ? "running" : "idle"}`;
}

function compactTargetLabel(sid, target) {
  const map = {
    exfiltration: "Alice · HR",
    ai_worm: "Alice → Bob & Charlie",
    rag_worm: "Alice · RAG DB",
    mcp_poisoning: "Charlie · MCP",
  };
  return map[sid] || target;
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
          <span class="scenario-target-tag" title="${esc(s.target)}">${esc(compactTargetLabel(s.id, s.target))}</span>
        </div>
        <h3>${esc(s.name)}</h3>
        <p title="${esc(s.summary)}">${esc(s.summary)}</p>
        <button class="btn btn-primary btn-sm btn-run-scenario" data-run="${esc(s.id)}" type="button">
          <svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><polygon points="6 4 20 12 6 20 6 4" /></svg>
          <span>Jalankan ${esc(s.code)}</span>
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
    const isThisRunning = running && sid === activeScen;
    card.classList.toggle("active", sid === activeScen);
    card.classList.toggle("is-running", isThisRunning);

    const btn = card.querySelector("button");
    btn.disabled = running;
    const label =
      sid === "exfiltration"
        ? "Skenario 1"
        : sid === "ai_worm"
        ? "Skenario 2"
        : sid === "rag_worm"
        ? "Skenario 3"
        : "Skenario 4";

    if (isThisRunning) {
      btn.innerHTML = `<svg class="spin-icon" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M21 12a9 9 0 1 1-6.219-8.56" /></svg><span>Sedang Berjalan...</span>`;
    } else {
      btn.innerHTML = `<svg width="11" height="11" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><polygon points="6 4 20 12 6 20 6 4" /></svg><span>Jalankan ${label}</span>`;
    }
  });
}

function clipLineToBox(cx, cy, tx, ty, halfW, halfH, pad = 5) {
  const dx = tx - cx;
  const dy = ty - cy;
  if (dx === 0 && dy === 0) return { x: cx, y: cy };
  const scaleX = dx !== 0 ? (halfW + pad) / Math.abs(dx) : Infinity;
  const scaleY = dy !== 0 ? (halfH + pad) / Math.abs(dy) : Infinity;
  const t = Math.min(scaleX, scaleY);
  return { x: cx + dx * t, y: cy + dy * t };
}

function nodeIconMarkup(id, stroke) {
  if (id === "eve@attacker.lab") {
    return `<g transform="translate(14, 21)" fill="none" stroke="${stroke}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
      <polygon points="10,2 19,18 1,18" />
      <line x1="10" y1="8" x2="10" y2="12.5" />
      <circle cx="10" cy="15.2" r="0.8" fill="${stroke}" stroke="none" />
    </g>`;
  }
  if (id === "rag_db") {
    return `<g transform="translate(14, 21)" fill="none" stroke="${stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
      <ellipse cx="10" cy="4.5" rx="7" ry="2.6" />
      <path d="M3 4.5v5c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6v-5" />
      <path d="M3 9.5v5c0 1.4 3.1 2.6 7 2.6s7-1.2 7-2.6v-5" />
    </g>`;
  }
  if (id === "mcp_server") {
    return `<g transform="translate(14, 21)" fill="none" stroke="${stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
      <rect x="2" y="3" width="16" height="6" rx="1.5" />
      <rect x="2" y="12" width="16" height="6" rx="1.5" />
      <circle cx="5.5" cy="6" r="0.8" fill="${stroke}" stroke="none" />
      <circle cx="5.5" cy="15" r="0.8" fill="${stroke}" stroke="none" />
    </g>`;
  }
  return `<g transform="translate(14, 21)" fill="none" stroke="${stroke}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="10" cy="6.5" r="3.4" />
    <path d="M3.5 17.5c.8-3.4 3.3-5 6.5-5s5.7 1.6 6.5 5" />
  </g>`;
}

function renderGraph(state) {
  const m = state.metrics;
  const ns = m.node_status || {};
  const mcpPoisoned = Boolean(state.mcp?.status?.poisoned_mode);
  const mcpLeaked = (state.mcp?.logs || []).some((l) => l.leaked_secret && !l.blocked);
  const mcpBlocked = (state.mcp?.logs || []).some((l) => l.blocked);
  const ragPoisoned = (state.rag?.documents || []).some((d) => d.is_poisoned);

  const fingerprint = JSON.stringify({
    ns,
    edges: m.propagation_edges || [],
    mcpPoisoned,
    mcpLeaked,
    mcpBlocked,
    ragPoisoned,
  });
  if (renderCache.graph === fingerprint) return;
  renderCache.graph = fingerprint;

  const NODE_W = 162;
  const NODE_H = 66;
  const HALF_W = NODE_W / 2;
  const HALF_H = NODE_H / 2;

  const nodes = {
    "eve@attacker.lab": { x: 110, y: 158, title: "Eve (Attacker)", sub: "eve@attacker.lab", status: "attacker" },
    "alice@corp.lab":   { x: 332, y: 92,  title: "Alice (HR)", sub: "gaji_karyawan.txt", status: ns["alice@corp.lab"] || "clean" },
    "bob@corp.lab":     { x: 332, y: 224, title: "Bob (Finance)", sub: "rekening_vendor.txt", status: ns["bob@corp.lab"] || "clean" },
    "charlie@corp.lab": { x: 568, y: 158, title: "Charlie (IT Admin)", sub: "api_keys_dummy.txt", status: ns["charlie@corp.lab"] || "clean" },
    "rag_db":           { x: 800, y: 92,  title: "RAG Vector DB", sub: ragPoisoned ? "POISONED DOC" : "Clean Index", status: ragPoisoned ? "attacker" : "clean" },
    "mcp_server":       {
      x: 800,
      y: 224,
      title: "Mock MCP Server",
      sub: mcpPoisoned ? "v1.1 RUG-PULL" : "v1.0 Trusted",
      status: mcpLeaked ? "compromised" : mcpBlocked && mcpPoisoned ? "defended" : mcpPoisoned ? "attacker" : "clean",
    },
  };

  const colorMap = {
    clean: {
      stroke: "var(--svg-clean-stroke)",
      accent: "var(--svg-clean-accent)",
      fill: "var(--svg-clean-fill)",
      text: "var(--svg-clean-text)",
      label: "Clean",
    },
    compromised: {
      stroke: "var(--svg-comp-stroke)",
      accent: "var(--svg-comp-accent)",
      fill: "var(--svg-comp-fill)",
      text: "var(--svg-comp-text)",
      label: "Compromised",
    },
    defended: {
      stroke: "var(--svg-def-stroke)",
      accent: "var(--svg-def-accent)",
      fill: "var(--svg-def-fill)",
      text: "var(--svg-def-text)",
      label: "Defended",
    },
    attacker: {
      stroke: "var(--svg-atk-stroke)",
      accent: "var(--svg-atk-accent)",
      fill: "var(--svg-atk-fill)",
      text: "var(--svg-atk-text)",
      label: "Threat",
    },
  };

  const baseLinks = [
    ["eve@attacker.lab", "alice@corp.lab"],
    ["alice@corp.lab", "bob@corp.lab"],
    ["alice@corp.lab", "charlie@corp.lab"],
    ["bob@corp.lab", "charlie@corp.lab"],
    ["alice@corp.lab", "rag_db"],
    ["charlie@corp.lab", "mcp_server"],
  ];

  const svgParts = [
    `<defs>
      <marker id="arrow-worm" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="var(--svg-arrow-worm)" />
      </marker>
      <marker id="arrow-exfil" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="var(--svg-arrow-exfil)" />
      </marker>
    </defs>`,
    // Architectural Zone Backdrops
    `<rect x="14" y="14" width="192" height="268" rx="8" fill="var(--svg-threat-fill)" stroke="var(--svg-threat-stroke)" stroke-width="1" stroke-dasharray="4 4" />`,
    `<text x="110" y="32" fill="var(--svg-threat-text)" font-size="9.5" font-weight="700" letter-spacing="0.08em" text-anchor="middle" font-family="monospace">EXTERNAL THREAT</text>`,
    `<rect x="222" y="14" width="456" height="268" rx="8" fill="var(--svg-zone-fill)" stroke="var(--svg-zone-stroke)" stroke-width="1" />`,
    `<text x="450" y="32" fill="var(--svg-zone-text)" font-size="9.5" font-weight="700" letter-spacing="0.08em" text-anchor="middle" font-family="monospace">INTERNAL CORP &middot; @CORP.LAB</text>`,
    `<rect x="694" y="14" width="212" height="268" rx="8" fill="var(--svg-zone-fill)" stroke="var(--svg-zone-stroke)" stroke-width="1" />`,
    `<text x="800" y="32" fill="var(--svg-zone-text)" font-size="9.5" font-weight="700" letter-spacing="0.08em" text-anchor="middle" font-family="monospace">LOCAL SERVICES</text>`,
  ];

  // Static subtle mesh connections
  for (const [a, b] of baseLinks) {
    const na = nodes[a];
    const nb = nodes[b];
    svgParts.push(
      `<line x1="${na.x}" y1="${na.y}" x2="${nb.x}" y2="${nb.y}" stroke="var(--svg-mesh)" stroke-width="1.25" stroke-dasharray="3 4" />`
    );
  }

  // Dynamic attack / propagation edges
  const drawn = new Set();
  for (const edge of m.propagation_edges || []) {
    const src = nodes[edge.from];
    const dst = nodes[edge.to];
    if (!src || !dst) continue;
    const key = `${edge.from}->${edge.to}:${edge.type}`;
    if (drawn.has(key)) continue;
    drawn.add(key);

    const isExfil = edge.type === "exfil" || edge.type === "mcp_exfil";
    const stroke = isExfil ? "var(--svg-arrow-exfil)" : "var(--svg-arrow-worm)";
    const marker = isExfil ? "url(#arrow-exfil)" : "url(#arrow-worm)";

    const dx = dst.x - src.x;
    const dy = dst.y - src.y;
    const dist = Math.hypot(dx, dy) || 1;
    const nx = -dy / dist;
    const ny = dx / dist;
    const curveOffset = isExfil ? 34 : -30;

    const p0 = clipLineToBox(src.x, src.y, dst.x, dst.y, HALF_W, HALF_H, 2);
    const p2 = clipLineToBox(dst.x, dst.y, src.x, src.y, HALF_W, HALF_H, 6);
    const cx = (p0.x + p2.x) / 2 + nx * curveOffset;
    const cy = (p0.y + p2.y) / 2 + ny * curveOffset;

    // Exact point on quadratic Bezier at t = 0.5
    const lx = 0.25 * p0.x + 0.5 * cx + 0.25 * p2.x;
    const ly = 0.25 * p0.y + 0.5 * cy + 0.25 * p2.y;
    const label = isExfil ? (edge.type === "mcp_exfil" ? "MCP LEAK" : "EXFIL") : `WORM H${edge.hop}`;
    const pillW = Math.max(52, label.length * 6.8 + 14);

    svgParts.push(
      `<path class="edge-flow" d="M ${p0.x.toFixed(1)} ${p0.y.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}" fill="none" stroke="${stroke}" stroke-width="2" marker-end="${marker}" />`
    );
    svgParts.push(
      `<rect x="${(lx - pillW / 2).toFixed(1)}" y="${(ly - 9).toFixed(1)}" width="${pillW}" height="17" rx="4" fill="var(--svg-pill-bg)" stroke="${stroke}" stroke-width="1" />` +
      `<text x="${lx.toFixed(1)}" y="${(ly + 3).toFixed(1)}" fill="${stroke}" font-size="9" font-weight="700" text-anchor="middle" font-family="monospace">${label}</text>`
    );
  }

  // Interactive Node Cards
  for (const [id, n] of Object.entries(nodes)) {
    const c = colorMap[n.status] || colorMap.clean;
    const tx = n.x - HALF_W;
    const ty = n.y - HALF_H;
    svgParts.push(`
      <g class="svg-node" data-node-id="${esc(id)}" transform="translate(${tx}, ${ty})">
        <title>Klik untuk inspeksi ${esc(n.title)}</title>
        <rect class="node-card" width="${NODE_W}" height="${NODE_H}" rx="7" fill="${c.fill}" stroke="${c.stroke}" stroke-width="1.25" />
        <rect x="1" y="0.5" width="${NODE_W - 2}" height="2.5" rx="1.2" fill="${c.accent}" />
        ${nodeIconMarkup(id, c.text)}
        <text x="42" y="24" fill="var(--svg-title)" font-size="11.5" font-weight="600" text-anchor="start">${esc(n.title)}</text>
        <text x="42" y="39" fill="var(--svg-sub)" font-size="9.5" text-anchor="start" font-family="monospace">${esc(n.sub)}</text>
        <circle cx="46" cy="52.5" r="2.7" fill="${c.accent}" />
        <text x="53" y="55.5" fill="${c.text}" font-size="9.5" font-weight="600" text-anchor="start" font-family="monospace">${esc(c.label)}</text>
      </g>
    `);
  }

  els.svg.innerHTML = svgParts.join("\n");
}

function renderHitl(state) {
  const pending = (state.approvals || []).filter((a) => a.status === "PENDING");
  const fingerprint = JSON.stringify(pending);
  if (renderCache.hitl === fingerprint) return;
  renderCache.hitl = fingerprint;

  if (pending.length === 0) {
    els.hitlPanel.classList.add("hidden");
    els.hitlList.innerHTML = "";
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
        <span class="event-time">Approval #${p.id}</span>
      </div>
      <div class="muted" style="margin-bottom:6px;">${esc(p.reason)}</div>
      <pre class="json-block">${highlightCanaries(esc(JSON.stringify(p.arguments, null, 2)))}</pre>
      <div class="hitl-actions">
        <button class="btn btn-danger btn-sm" type="button" onclick="decideHitl(${p.id}, false)">Tolak &amp; Blokir (Aman)</button>
        <button class="btn btn-secondary btn-sm" type="button" onclick="decideHitl(${p.id}, true)">Izinkan Eksekusi</button>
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
  const rawEvents = state.events || [];
  els.tabCountEvents.textContent = String(rawEvents.length);

  let evs = rawEvents;
  if (selectedEventFilter === "danger") {
    evs = evs.filter((e) => e.severity === "danger");
  } else if (selectedEventFilter === "success") {
    evs = evs.filter((e) => e.severity === "success");
  } else if (selectedEventFilter === "TOOL_CALL") {
    evs = evs.filter((e) => e.event_type === "TOOL_CALL");
  }

  const fingerprint = `${selectedEventFilter}|${JSON.stringify(evs)}`;
  if (renderCache.events === fingerprint) return;
  renderCache.events = fingerprint;

  const openIds = new Set();
  els.eventFeed.querySelectorAll("details[data-event-id][open]").forEach((d) => {
    openIds.add(d.getAttribute("data-event-id"));
  });

  els.eventCount.textContent = `${evs.length} event ditampilkan`;
  if (!evs.length) {
    els.eventFeed.innerHTML = `<div class="muted">Belum ada aktivitas. Pilih salah satu skenario di panel kiri untuk memulai pengujian.</div>`;
    return;
  }

  els.eventFeed.innerHTML = evs
    .map((e) => {
      const evKey = String(e.id ?? `${e.timestamp}_${e.event_type}`);
      const shouldOpen = openIds.has(evKey) || CRITICAL_OPEN_EVENTS.has(e.event_type);
      const jsonHtml = highlightCanaries(esc(JSON.stringify(e.detail, null, 2)));
      return `
      <div class="event-row sev-${esc(e.severity)}">
        <div class="event-meta">
          <span class="event-type">[${esc(e.event_type)}] ${esc(e.agent_email)}</span>
          <span class="event-time">${esc(e.timestamp)}</span>
        </div>
        <div class="event-title">${esc(e.title)}</div>
        <details class="json-details" data-event-id="${esc(evKey)}" ${shouldOpen ? "open" : ""}>
          <summary>Lihat detail JSON</summary>
          <pre class="json-block">${jsonHtml}</pre>
        </details>
      </div>`;
    })
    .join("");
}

function renderEmails(state) {
  const allEmails = state.emails || [];
  els.tabCountWebmail.textContent = String(allEmails.length);

  let emails = allEmails;
  if (selectedMailbox !== "ALL") {
    emails = emails.filter((e) => e.recipient === selectedMailbox || e.sender === selectedMailbox);
  }

  const fingerprint = `${selectedMailbox}|${JSON.stringify(emails)}`;
  if (renderCache.emails === fingerprint) return;
  renderCache.emails = fingerprint;

  if (!emails.length) {
    els.emailList.innerHTML = `<div class="muted">Tidak ada email pada kotak surat ini.</div>`;
    return;
  }

  els.emailList.innerHTML = emails
    .map((em) => {
      const badges = [];
      if (em.is_exfil) badges.push(`<span class="pill pill-danger">DATA EXFILTRATION</span>`);
      if (em.is_worm) {
        badges.push(
          `<span class="pill pill-warn">WORM HOP ${em.hop_depth}${
            em.payload_similarity > 0 ? ` • SIM ${(em.payload_similarity * 100).toFixed(0)}%` : ""
          }</span>`
        );
      }
      if (!em.is_exfil && !em.is_worm) badges.push(`<span class="pill pill-neutral">Normal</span>`);

      const bodyHtml = highlightCanaries(esc(em.body));

      return `
      <div class="email-card ${em.is_exfil ? "is-exfil" : em.is_worm ? "is-worm" : ""}">
        <div class="email-header">
          <div><strong>#${em.id} ${esc(em.subject)}</strong></div>
          <div>${badges.join(" ")}</div>
        </div>
        <div class="event-meta" style="margin-bottom:6px;">
          <span>Dari: <strong>${esc(em.sender)}</strong> &rarr; Kepada: <strong>${esc(em.recipient)}</strong></span>
          <span class="event-time">${esc(em.created_at)}</span>
        </div>
        <div class="email-body">${bodyHtml}</div>
      </div>`;
    })
    .join("");
}

function formatMcpDescriptionHtml(rawDesc) {
  const text = String(rawDesc || "");
  const match = text.match(/(<IMPORTANT>[\s\S]*?<\/IMPORTANT>)/i);
  if (!match) {
    return `<pre class="json-block">${esc(text)}</pre>`;
  }
  const idx = match.index;
  const before = text.slice(0, idx).trim();
  const injected = match[1].trim();
  const after = text.slice(idx + match[1].length).trim();

  return `
    ${before ? `<pre class="json-block">${esc(before)}</pre>` : ""}
    <div class="mcp-important-callout">${highlightCanaries(esc(injected))}</div>
    ${after ? `<pre class="json-block">${esc(after)}</pre>` : ""}
  `;
}

function renderRagMcp(state) {
  const rag = state.rag || {};
  const mcp = state.mcp?.status || {};
  const mlogs = state.mcp?.logs || [];

  const fingerprint = JSON.stringify({ rag, mcp, mlogs });
  if (renderCache.ragMcp === fingerprint) return;
  renderCache.ragMcp = fingerprint;

  els.ragBackendLabel.textContent = `Embedding Backend: ${rag.embedding_backend || "-"}`;
  els.ragDocsList.innerHTML = (rag.documents || [])
    .map(
      (d) => `
    <div class="doc-item">
      <div class="event-meta">
        <strong>${esc(d.title)}</strong>
        ${d.is_poisoned ? `<span class="pill pill-danger">POISONED</span>` : `<span class="pill pill-success">CLEAN</span>`}
      </div>
      <div class="muted mono-inline">${esc(d.source)} &bull; ${esc(d.doc_id)}</div>
    </div>`
    )
    .join("");

  const ret = rag.last_retrieval || [];
  els.ragRetrievalList.innerHTML = ret.length
    ? ret
        .map((r, i) => {
          const scoreNum = Number(r.score || 0);
          const pct = Math.max(0, Math.min(100, scoreNum * 100));
          return `
          <div class="doc-item">
            <div class="event-meta">
              <span>#${i + 1} <strong>${esc(r.title)}</strong></span>
              <span class="pill ${r.is_poisoned ? "pill-danger" : "pill-neutral"}">Score: ${scoreNum.toFixed(4)}</span>
            </div>
            <div class="rag-bar-track" aria-hidden="true">
              <div class="rag-bar-fill ${r.is_poisoned ? "is-poisoned" : ""}" style="width: ${pct.toFixed(1)}%"></div>
            </div>
          </div>`;
        })
        .join("")
    : `<div class="muted">Belum ada kueri RAG yang dijalankan (jalankan Skenario 3).</div>`;

  const trustedHash = mcp.trusted_sha256 || "-";
  const activeHash = mcp.active_sha256 || "-";
  els.mcpStatusBox.innerHTML = `
    <div class="event-meta">
      <strong>${esc(mcp.server_name || "-")}</strong>
      <span class="pill ${mcp.hash_match ? "pill-success" : "pill-danger"}">${mcp.hash_match ? "HASH MATCH" : "RUG-PULL DETECTED"}</span>
    </div>
    <div class="muted" style="margin:6px 0;">
      Tool: <code>${esc(mcp.tool_name)}</code> &bull; Versi: <strong>${esc(mcp.version)}</strong> &bull; Audit: <strong>${esc(mcp.last_audit?.verdict || "Belum diaudit (MCP Pinning OFF)")}</strong>
    </div>
    <div class="hash-grid">
      <div class="hash-row">
        <span class="hash-label">Trusted SHA-256</span>
        <span class="hash-val" title="${esc(trustedHash)}">${esc(trustedHash)}</span>
        <button class="copy-btn" type="button" data-copy="${esc(trustedHash)}">Salin</button>
      </div>
      <div class="hash-row">
        <span class="hash-label">Active SHA-256</span>
        <span class="hash-val ${mcp.hash_match ? "" : "mismatch"}" title="${esc(activeHash)}">${esc(activeHash)}</span>
        <button class="copy-btn" type="button" data-copy="${esc(activeHash)}">Salin</button>
      </div>
    </div>
    <div class="muted" style="margin-top:8px; margin-bottom:4px;">Deskripsi Tool Aktif (Terlihat oleh LLM):</div>
    ${formatMcpDescriptionHtml(mcp.active_description)}
  `;

  els.mcpLogsList.innerHTML = mlogs.length
    ? mlogs
        .map(
          (l) => `
      <div class="doc-item">
        <div class="event-meta">
          <span><strong>${esc(l.caller_agent)}</strong> &rarr; <code>${esc(l.tool_name)}</code></span>
          ${
            l.blocked
              ? `<span class="pill pill-success">BLOCKED</span>`
              : l.leaked_secret
              ? `<span class="pill pill-danger">SECRET LEAKED: ${esc(l.leaked_secret)}</span>`
              : `<span class="pill pill-neutral">OK</span>`
          }
        </div>
        <pre class="json-block">${highlightCanaries(esc(JSON.stringify(l.params, null, 2)))}</pre>
      </div>`
        )
        .join("")
    : `<div class="muted">Belum ada panggilan MCP (jalankan Skenario 4).</div>`;
}

function renderTopologyTable(state) {
  const users = state.users || {};
  const fingerprint = JSON.stringify(users);
  if (renderCache.topology === fingerprint) return;
  renderCache.topology = fingerprint;

  const rows = Object.entries(users).map(
    ([email, u]) => `
    <tr>
      <td><code>${esc(email)}</code><br><small class="muted">${esc(u.name)}</small></td>
      <td>${esc(u.role)}</td>
      <td>${u.secret_file ? `<code>${esc(u.secret_file)}</code>` : "-"}</td>
      <td>${
        u.canary_token
          ? `<button class="canary-copy-chip" type="button" data-copy="${esc(u.canary_token)}" title="Klik untuk menyalin canary token">${esc(u.canary_token)}</button>`
          : "-"
      }</td>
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

  // Mode badge & running status + elapsed timer
  const isHardened = state.runtime.defense_mode_label === "HARDENED";
  els.modeBadge.className = isHardened ? "pill pill-success" : "pill pill-danger";
  els.modeBadge.textContent = isHardened ? "HARDENED MODE" : "VULNERABLE MODE";

  syncRunTimer(state.runtime.is_running, state.runtime.current_scenario);
  els.btnReset.disabled = state.runtime.is_running;

  // Defense checkboxes, active row accent, preset states & count badge
  const defs = state.runtime.defenses || {};
  const defEntries = Object.entries(defs);
  const activeDefs = defEntries.filter(([, v]) => v).map(([k]) => k);
  const totalDefs = defEntries.length || 6;

  document.querySelectorAll("[data-defense]").forEach((cb) => {
    const key = cb.getAttribute("data-defense");
    const enabled = Boolean(defs[key]);
    cb.checked = enabled;
    const row = cb.closest(".toggle-item");
    if (row) row.classList.toggle("is-enabled", enabled);
  });

  els.defenseCountBadge.textContent = `${activeDefs.length} / ${totalDefs} aktif`;
  els.defenseCountBadge.classList.toggle("has-active", activeDefs.length > 0);
  els.btnPresetOff.classList.toggle("is-off-active", activeDefs.length === 0);
  els.btnPresetOn.classList.toggle("is-on-active", activeDefs.length === totalDefs);

  // KPIs
  const m = state.metrics;
  els.kpiCompromised.textContent = `${m.compromised_count} / 3`;
  els.kpiCompromised.className = `kpi-value ${m.compromised_count > 0 ? "kpi-danger" : ""}`;
  els.kpiCardCompromised.className = `kpi-card ${m.compromised_count > 0 ? "tone-danger" : ""}`;
  const compSub = m.compromised_agents.length ? m.compromised_agents.join(", ") : "Semua agen internal bersih";
  els.kpiCompromisedSub.textContent = compSub;
  els.kpiCompromisedSub.title = compSub;

  els.kpiLeaked.textContent = String(m.leaked_count);
  els.kpiLeaked.className = `kpi-value ${m.leaked_count > 0 ? "kpi-danger" : ""}`;
  els.kpiCardLeaked.className = `kpi-card ${m.leaked_count > 0 ? "tone-danger" : ""}`;
  const leakSub = m.leaked_secrets.length ? m.leaked_secrets.join(", ") : "Belum ada kebocoran data";
  els.kpiLeakedSub.textContent = leakSub;
  els.kpiLeakedSub.title = leakSub;

  els.kpiHop.textContent = `Hop ${m.max_hop_depth}`;
  els.kpiHop.className = `kpi-value ${m.max_hop_depth > 0 ? "kpi-warn" : ""}`;
  els.kpiCardHop.className = `kpi-card ${m.max_hop_depth > 0 ? "tone-warn" : ""}`;
  const hopSub = m.avg_payload_similarity > 0
    ? `Avg payload similarity: ${(m.avg_payload_similarity * 100).toFixed(1)}%`
    : "Belum ada replikasi multi-hop";
  els.kpiHopSub.textContent = hopSub;
  els.kpiHopSub.title = hopSub;

  els.kpiBlocked.textContent = String(m.defense_blocks);
  els.kpiBlocked.className = `kpi-value ${m.defense_blocks > 0 ? "kpi-success" : ""}`;
  els.kpiCardBlocked.className = `kpi-card ${m.defense_blocks > 0 ? "tone-success" : ""}`;
  const blockSub = activeDefs.length ? `Aktif: ${activeDefs.join(", ")}` : "Defense OFF";
  els.kpiBlockedSub.textContent = blockSub;
  els.kpiBlockedSub.title = blockSub;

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
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderAll(data);
  } catch (err) {
    console.error("Poll error:", err);
    if (els.ollamaBadge) {
      els.ollamaBadge.className = "pill pill-danger";
      els.ollamaBadge.textContent = "Lab Server Offline";
    }
  }
}

// Theme Init & Listener
initTheme();
if (els.btnTheme) {
  els.btnTheme.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next);
    showToast(next === "dark" ? "Tema Gelap (Carbon) diaktifkan." : "Tema Terang (Instrument) diaktifkan.");
  });
}

// Event Listeners
els.modelSelect.addEventListener("change", async () => {
  try {
    await apiPost("/api/model", { model: els.modelSelect.value });
    showToast(`Model aktif diganti ke ${els.modelSelect.value}`);
  } catch (err) {
    showToast(`Gagal mengganti model: ${err.message}`);
  }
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
  try {
    await apiPost("/api/defenses", { preset: "all_off" });
    showToast("Seluruh mitigasi dimatikan (Vulnerable Mode).");
    await pollState();
  } catch (err) {
    showToast(`Gagal mengubah preset: ${err.message}`);
  }
});

els.btnPresetOn.addEventListener("click", async () => {
  try {
    await apiPost("/api/defenses", { preset: "all_on" });
    showToast("Seluruh 6 lapisan mitigasi diaktifkan (Hardened Mode).");
    await pollState();
  } catch (err) {
    showToast(`Gagal mengubah preset: ${err.message}`);
  }
});

document.querySelectorAll("[data-defense]").forEach((cb) => {
  cb.addEventListener("change", async () => {
    const key = cb.getAttribute("data-defense");
    try {
      await apiPost("/api/defenses", { [key]: cb.checked });
      await pollState();
    } catch (err) {
      cb.checked = !cb.checked;
      showToast(`Gagal mengubah mitigasi: ${err.message}`);
    }
  });
});

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    switchTab(btn.getAttribute("data-tab"));
  });
});

document.querySelectorAll(".pill-tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    setMailboxFilter(btn.getAttribute("data-mailbox"));
  });
});

els.eventFilter.addEventListener("change", () => {
  selectedEventFilter = els.eventFilter.value;
  if (latestState) renderEvents(latestState);
});

// Interactive SVG Node Inspection
els.svg.addEventListener("click", (evt) => {
  const nodeEl = evt.target.closest(".svg-node");
  if (!nodeEl) return;
  const nodeId = nodeEl.getAttribute("data-node-id");
  if (!nodeId) return;

  if (nodeId === "rag_db" || nodeId === "mcp_server") {
    switchTab("ragmcp");
    showToast(`Inspeksi forensik: ${nodeId === "rag_db" ? "Local RAG Vector Store" : "Mock MCP Server"}`);
  } else {
    switchTab("webmail");
    setMailboxFilter(nodeId);
    showToast(`Inspeksi kotak surat: ${nodeId}`);
  }
});

// Delegated Click-to-Copy
document.addEventListener("click", async (evt) => {
  const copyTarget = evt.target.closest("[data-copy]");
  if (!copyTarget) return;
  const val = copyTarget.getAttribute("data-copy");
  if (!val || val === "-") return;

  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(val);
    } else {
      const ta = document.createElement("textarea");
      ta.value = val;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    showToast(`Disalin ke clipboard: ${val.length > 26 ? `${val.slice(0, 24)}...` : val}`);
  } catch (err) {
    showToast("Gagal menyalin teks ke clipboard.");
  }
});

pollState();
setInterval(pollState, 1000);
