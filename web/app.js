const $ = (id) => document.getElementById(id);
let catalog = [], instances = [], approvals = [];
let favorites = new Set(JSON.parse(localStorage.getItem("hubFavorites") || "[]"));

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
async function api(path, options = {}) {
  const token = sessionStorage.getItem("hubToken") || "";
  const res = await fetch(path, {
    ...options,
    headers: {"Content-Type": "application/json", ...(token ? {"X-Hub-Token": token} : {}), ...(options.headers || {})}
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}
function show(id, value) { $(id).textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2); }
function optionsFor(select, items, emptyLabel) {
  select.innerHTML = items.length ? items.map(i => `<option value="${esc(i.id)}">${esc(i.name)} (${esc(i.type)})</option>`).join("") : `<option value="">${esc(emptyLabel)}</option>`;
}
function renderInstances() {
  $("statInstances").textContent = instances.length;
  const models = instances.filter(i => ["demo","ollama","openai-compatible","anthropic-compatible","gemini"].includes(i.type));
  optionsFor($("chatInstance"), models, "Connect a model first");
  optionsFor($("homeInstance"), instances.filter(i => i.type === "home-assistant"), "Connect Home Assistant first");
  optionsFor($("githubInstance"), instances.filter(i => i.type === "github"), "Connect GitHub first");
  $("instances").innerHTML = instances.length ? instances.map(i => `
    <article class="item"><strong>${esc(i.name)}</strong>
    <small>${esc(i.type)} • ${esc(i.base_url || "offline")} ${i.model ? "• " + esc(i.model) : ""}</small>
    <div class="row" style="margin-top:10px"><button data-test="${esc(i.id)}" class="secondary">Test</button>
    <button data-remove="${esc(i.id)}" class="ghost">Remove</button></div>
    <pre class="output" id="test-${esc(i.id)}" style="display:none"></pre></article>`).join("")
    : `<div class="empty">Nothing connected yet. Try Demo Brain, then add one real connector at a time.</div>`;
  document.querySelectorAll("[data-test]").forEach(btn => btn.onclick = async () => {
    const out = $("test-" + btn.dataset.test); out.style.display = "block"; out.textContent = "Testing…";
    try { show(out.id, await api("/api/test", {method:"POST", body:JSON.stringify({instance_id:btn.dataset.test})})); }
    catch (e) { out.textContent = e.message; }
  });
  document.querySelectorAll("[data-remove]").forEach(btn => btn.onclick = async () => {
    if (!confirm("Remove this connector instance? Secrets in environment variables are not touched.")) return;
    await api("/api/instances/" + encodeURIComponent(btn.dataset.remove), {method:"DELETE"}); await refresh();
  });
}
function renderCatalog() {
  const q = $("search").value.toLowerCase(), cat = $("category").value, status = $("status").value;
  const rows = [...catalog].sort((a,b)=>(favorites.has(b.id)-favorites.has(a.id))||a.name.localeCompare(b.name)).filter(c => (!cat || c.category === cat) && (!status || c.status === status) &&
    JSON.stringify(c).toLowerCase().includes(q));
  $("catalog").innerHTML = rows.map(c => `
    <article class="card"><div class="tags"><span class="tag ${esc(c.status)}">${esc(c.status)}</span><span class="tag ${esc(c.risk)}">${esc(c.risk)} risk</span><span class="tag">${esc(c.category)}</span></div>
    <h3>${esc(c.name)}<button class="fav" data-fav="${esc(c.id)}" aria-label="Favorite ${esc(c.name)}">${favorites.has(c.id) ? "★" : "☆"}</button></h3><p>${esc(c.setup)}</p><p><strong>Free note:</strong> ${esc(c.free)}</p>
    <div class="tags">${(c.capabilities||[]).map(x=>`<span class="tag">${esc(x)}</span>`).join("")}</div>
    <button data-connect="${esc(c.id)}">Connect</button></article>`).join("") || `<div class="empty">No connector matches.</div>`;
  document.querySelectorAll("[data-connect]").forEach(btn => btn.onclick = () => openConnect(btn.dataset.connect));
  document.querySelectorAll("[data-fav]").forEach(btn => btn.onclick = () => { favorites.has(btn.dataset.fav) ? favorites.delete(btn.dataset.fav) : favorites.add(btn.dataset.fav); localStorage.setItem("hubFavorites", JSON.stringify([...favorites])); renderCatalog(); });
}
function openConnect(id) {
  const c = catalog.find(x => x.id === id); if (!c) return;
  $("dialogTitle").textContent = c.name;
  $("dialogSetup").textContent = `${c.setup} Free note: ${c.free}`;
  $("dialogSteps").innerHTML = (c.steps || []).map(step => `<li>${esc(step)}</li>`).join("");
  $("fTemplate").value = c.id; $("fInstance").value = c.id; $("fName").value = c.name;
  $("fBase").value = c.base_url || ""; $("fModel").value = "";
  $("fLocal").checked = !c.base_url || /127\.0\.0\.1|localhost|\.local|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\./.test(c.base_url);
  $("fTokenEnv").value = c.env_var && /TOKEN|PASSWORD/.test(c.env_var) ? c.env_var : (c.id === "home-assistant" ? "HA_TOKEN" : c.id === "github" ? "GITHUB_TOKEN" : "");
  $("fKeyEnv").value = c.env_var && /KEY/.test(c.env_var) ? c.env_var : (["jellyfin","gemini"].includes(c.id) ? (c.id === "gemini" ? "GEMINI_API_KEY" : "JELLYFIN_API_KEY") : "");
  $("dialogOut").textContent = "";
  $("connectDialog").showModal();
}
async function saveConnector(event) {
  event.preventDefault();
  const template = catalog.find(c => c.id === $("fTemplate").value) || {};
  const env = {};
  if ($("fTokenEnv").value.trim()) env.token = $("fTokenEnv").value.trim();
  if ($("fKeyEnv").value.trim()) env.api_key = $("fKeyEnv").value.trim();
  if (template.id === "nextcloud" && $("fTokenEnv").value.trim()) { env.app_password = $("fTokenEnv").value.trim(); delete env.token; }
  const options = {};
  if ($("fUsername").value.trim()) options.username = $("fUsername").value.trim();
  if ($("fOwner").value.trim()) options.owner = $("fOwner").value.trim();
  try {
    const data = await api("/api/instances", {method:"POST", body:JSON.stringify({
      template_id: template.id, instance_id: $("fInstance").value.trim(), name: $("fName").value.trim(),
      type: template.type, base_url: $("fBase").value.trim(), model: $("fModel").value.trim(),
      local_network: $("fLocal").checked, env, options
    })});
    show("dialogOut", {saved: data.instance, next: "Close this dialog, then press Test on the instance."});
    await refresh();
  } catch (e) { $("dialogOut").textContent = e.message; }
}
function renderApprovals() {
  const pending = approvals.filter(a => a.status === "pending");
  $("statApprovals").textContent = pending.length;
  $("approvals").innerHTML = approvals.length ? approvals.slice(0, 20).map(a => `
    <article class="item"><strong>${esc(a.summary)}</strong>
    <small>${esc(a.status)} • ${esc(a.risk)} risk • hash ${esc(a.hash)} • expires ${new Date(a.expires_at*1000).toLocaleTimeString()}</small>
    <p><code>${esc(JSON.stringify(a.payload))}</code></p>
    ${a.status === "pending" ? `<div class="row"><button data-approve="${esc(a.id)}">Approve exact action</button><button data-reject="${esc(a.id)}" class="danger">Reject</button></div>` : ""}
    </article>`).join("") : `<div class="empty">No proposals yet. Writes and home actions will wait here.</div>`;
  document.querySelectorAll("[data-approve]").forEach(btn => btn.onclick = async () => {
    const a = approvals.find(x => x.id === btn.dataset.approve);
    let confirmation = "";
    if (a.risk === "high") confirmation = prompt(`High-risk exact action. Type APPROVE ${a.id}`) || "";
    else if (!confirm("Execute this exact action now?")) return;
    try { show("chatOut", await api(`/api/approvals/${encodeURIComponent(a.id)}/approve`, {method:"POST", body:JSON.stringify({confirmation})})); }
    catch (e) { show("chatOut", e.message); }
    await refresh();
  });
  document.querySelectorAll("[data-reject]").forEach(btn => btn.onclick = async () => {
    await api(`/api/approvals/${encodeURIComponent(btn.dataset.reject)}/reject`, {method:"POST", body:"{}"}); await refresh();
  });
}
async function refresh() {
  const [health, cat, inst, appr, audit] = await Promise.all([
    api("/api/health"), api("/api/catalog"), api("/api/instances"), api("/api/approvals"), api("/api/audit")
  ]);
  $("health").textContent = health.ok ? "hub online" : "hub issue"; $("health").classList.toggle("ok", !!health.ok);
  catalog = cat.connectors; instances = inst.instances; approvals = appr.approvals;
  $("statCatalog").textContent = catalog.length;
  const categories = [...new Set(catalog.map(c => c.category))].sort();
  const current = $("category").value;
  $("category").innerHTML = `<option value="">All categories</option>` + categories.map(c=>`<option>${esc(c)}</option>`).join("");
  $("category").value = current;
  renderCatalog(); renderInstances(); renderApprovals();
  $("audit").innerHTML = audit.events.length ? audit.events.slice(0,12).map(e=>`<article class="item"><strong>${esc(e.event)}</strong><small>${esc(e.time)} • ${esc(JSON.stringify(e.details))}</small></article>`).join("") : `<div class="empty">No audit events yet.</div>`;
}
async function ensureDemo() {
  if (!instances.some(i => i.id === "demo")) {
    await api("/api/instances", {method:"POST", body:JSON.stringify({template_id:"demo", instance_id:"demo", name:"Demo Brain", type:"demo"})});
    await refresh();
  }
  $("chatInstance").value = "demo";
  if (!$("chatText").value) $("chatText").value = "Plan a calm evening routine at home, safely.";
  document.querySelector("#chat").scrollIntoView({behavior:"smooth"});
}

$("tokenBtn").onclick = () => {
  const token = prompt("Paste the hub token for this browser session. Leave blank to clear it.", "");
  if (token) sessionStorage.setItem("hubToken", token); else sessionStorage.removeItem("hubToken");
  refresh().catch(e => alert(e.message));
};
$("refresh").onclick = () => refresh().catch(e => alert(e.message));
$("search").oninput = renderCatalog; $("category").onchange = renderCatalog; $("status").onchange = renderCatalog;
$("saveConnector").onclick = saveConnector;
$("quickDemo").onclick = () => ensureDemo().catch(e => alert(e.message));
$("quickOllama").onclick = () => openConnect("ollama");
$("quickHome").onclick = () => openConnect("home-assistant");
$("sendChat").onclick = async () => {
  show("chatOut", "Thinking…");
  try {
    const data = await api("/api/chat", {method:"POST", body:JSON.stringify({instance_id:$("chatInstance").value, model:$("chatModel").value.trim(), messages:[
      {role:"system", content:"You are connected through AI Home Hub. Read first. Never claim an action ran. Propose exact actions for human approval."},
      {role:"user", content:$("chatText").value}
    ]})});
    show("chatOut", data.text || data);
  } catch (e) { show("chatOut", e.message); }
};
$("compareChat").onclick = async () => {
  const ids = instances.filter(i => ["demo","ollama","openai-compatible","anthropic-compatible","gemini"].includes(i.type)).slice(0,3).map(i=>i.id);
  show("chatOut", "Comparing…");
  try { show("chatOut", await api("/api/compare", {method:"POST", body:JSON.stringify({instance_ids:ids, messages:[{role:"user", content:$("chatText").value}]})})); }
  catch (e) { show("chatOut", e.message); }
};
$("loadHome").onclick = async () => {
  try {
    const data = await api("/api/home/entities?instance_id=" + encodeURIComponent($("homeInstance").value));
    $("homeOut").innerHTML = data.entities.slice(0,80).map(e=>`<article class="item"><strong>${esc(e.name)}</strong><small>${esc(e.entity_id)} • ${esc(e.state)} ${esc(e.unit||"")}</small></article>`).join("") || `<div class="empty">No entities returned.</div>`;
  } catch (e) { $("homeOut").innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
};
$("proposeHome").onclick = async () => {
  try {
    const payload = {domain:$("haDomain").value.trim(), service:$("haService").value.trim(), data:{entity_id:$("haEntity").value.trim()}};
    const data = await api("/api/actions/propose", {method:"POST", body:JSON.stringify({kind:"home_service", instance_id:$("homeInstance").value, payload, summary:`Home Assistant ${payload.domain}.${payload.service} ${payload.data.entity_id}`})});
    show("chatOut", {proposed: data.approval, note:"Review it in Approvals. Nothing has run yet."});
    await refresh();
  } catch (e) { show("chatOut", e.message); }
};
$("loadRepos").onclick = async () => {
  try {
    const q = new URLSearchParams({instance_id:$("githubInstance").value, owner:$("githubOwner").value.trim()});
    const data = await api("/api/github/repos?" + q);
    $("repos").innerHTML = data.repos.map(r=>`<article class="item"><strong>${esc(r.name)}</strong><small>${r.private?"private":"public"} • ${esc(r.language||"")} • ★ ${esc(r.stars??0)}</small><p>${esc(r.description||"")}</p></article>`).join("") || `<div class="empty">No repositories returned.</div>`;
  } catch (e) { $("repos").innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
};
$("weatherBtn").onclick = async () => {
  try { show("dataOut", await api(`/api/weather?latitude=${encodeURIComponent($("lat").value)}&longitude=${encodeURIComponent($("lon").value)}`)); }
  catch (e) { show("dataOut", e.message); }
};
$("rssBtn").onclick = async () => {
  try { show("dataOut", await api("/api/rss", {method:"POST", body:JSON.stringify({url:$("rssUrl").value.trim()})})); }
  catch (e) { show("dataOut", e.message); }
};
$("addMcp").onclick = async () => {
  const transport = $("mcpTransport").value, target = $("mcpTarget").value.trim();
  try {
    const data = await api("/api/mcp-servers", {method:"POST", body:JSON.stringify({name:$("mcpName").value.trim(), transport, url:transport==="http"?target:"", command:transport==="stdio"?target:"", args:[]})});
    show("mcpOut", {saved:data.server, warning:"Review before importing into any coding agent."});
  } catch (e) { show("mcpOut", e.message); }
};
$("exportMcp").onclick = async () => {
  try { show("mcpOut", await api("/api/export/mcp")); } catch (e) { show("mcpOut", e.message); }
};

refresh().catch(e => { $("health").textContent = e.message; });


// ---- v2: toast, theme, wizard, palette, home safety summary ----
function toast(message) { const t = $("toast"); t.textContent = message; t.classList.add("show"); setTimeout(() => t.classList.remove("show"), 3200); }
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("hubTheme", theme);
  $("themeBtn").textContent = theme === "light" ? "Dark theme" : "Light theme";
}
applyTheme(localStorage.getItem("hubTheme") || "dark");
$("themeBtn").onclick = () => applyTheme(document.documentElement.dataset.theme === "light" ? "dark" : "light");

function renderWizard() {
  const done = JSON.parse(localStorage.getItem("hubWizard") || "{}");
  const boxes = [...document.querySelectorAll("[data-step]")];
  boxes.forEach(box => { box.checked = !!done[box.dataset.step]; });
  const count = boxes.filter(b => b.checked).length;
  $("wizardProgress").textContent = `${count} / ${boxes.length} done`;
  $("wizardBar").setAttribute("aria-valuenow", count);
  $("wizardBar").querySelector("span").style.width = (boxes.length ? count / boxes.length * 100 : 0) + "%";
  if (count === boxes.length && boxes.length) toast("Setup complete. Everything still waits for your approval before acting.");
}
document.querySelectorAll("[data-step]").forEach(box => box.onchange = () => {
  const done = JSON.parse(localStorage.getItem("hubWizard") || "{}");
  done[box.dataset.step] = box.checked;
  localStorage.setItem("hubWizard", JSON.stringify(done)); renderWizard();
});
$("wizardReset").onclick = () => { localStorage.removeItem("hubWizard"); renderWizard(); };
document.querySelectorAll("[data-goto]").forEach(btn => btn.onclick = (e) => { e.preventDefault(); $(btn.dataset.goto).click(); });
renderWizard();

const COMMANDS = [
  ["Guided setup", () => document.querySelector("#wizard").scrollIntoView({behavior:"smooth"})],
  ["Try Demo Brain", () => $("quickDemo").click()],
  ["Connect something", () => document.querySelector("#connect").scrollIntoView({behavior:"smooth"})],
  ["Ask AI", () => document.querySelector("#chat").scrollIntoView({behavior:"smooth"})],
  ["Home & alarms", () => document.querySelector("#home").scrollIntoView({behavior:"smooth"})],
  ["Approvals", () => document.querySelector("#approvalsPanel").scrollIntoView({behavior:"smooth"})],
  ["GitHub repos", () => document.querySelector("#code").scrollIntoView({behavior:"smooth"})],
  ["MCP servers", () => document.querySelector("#mcp").scrollIntoView({behavior:"smooth"})],
  ["Toggle light/dark theme", () => $("themeBtn").click()],
  ["Refresh everything", () => refresh().then(() => toast("Refreshed."))],
];
function renderPalette() {
  const q = $("paletteInput").value.toLowerCase();
  const rows = COMMANDS.filter(([name]) => name.toLowerCase().includes(q));
  $("paletteList").innerHTML = rows.map(([name], i) => `<button class="secondary" data-cmd="${esc(name)}">${esc(name)}</button>`).join("") || `<div class="empty">No command matches.</div>`;
  document.querySelectorAll("[data-cmd]").forEach(btn => btn.onclick = () => { $("palette").close(); COMMANDS.find(([n]) => n === btn.dataset.cmd)[1](); });
}
$("paletteBtn").onclick = () => { $("paletteInput").value = ""; renderPalette(); $("palette").showModal(); $("paletteInput").focus(); };
$("paletteInput").oninput = renderPalette;
$("paletteInput").onkeydown = (e) => { if (e.key === "Enter") { const first = document.querySelector("[data-cmd]"); if (first) first.click(); } };
document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); $("paletteBtn").click(); } });

$("loadSummary").onclick = async () => {
  const out = $("homeSummary"); out.innerHTML = `<div class="empty">Reading your home…</div>`;
  try {
    const data = await api("/api/home/summary?instance_id=" + encodeURIComponent($("homeInstance").value));
    const alerts = data.alerts.length ? data.alerts.map(a => `<article class="item alert-${esc(a.level)}"><strong>${esc(a.level.toUpperCase())}</strong><small>${esc(a.message)}</small></article>`).join("") : `<div class="empty">No alarm, lock, hazard or low-battery alerts. Calm home.</div>`;
    const domains = Object.entries(data.domains).map(([domain, info]) => `<article class="item"><strong>${esc(domain)}</strong><small>${info.count} entities • ${info.on} active</small></article>`).join("");
    out.innerHTML = `<p class="hint">${data.total} entities read. ${esc(data.note)}</p>${alerts}<div class="domain-grid">${domains}</div>`;
  } catch (e) { out.innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
};
