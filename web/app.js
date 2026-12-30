const refreshMs = 5000;
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "—").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function setMetric(id, value, good) {
  const el = $(id);
  el.textContent = value;
  el.className = "metric " + (good === true ? "good" : good === false ? "bad" : "");
}
function detailRows(t) {
  const rows = [
    ["Reference ID",t.reference_id],["Stratum",t.stratum],["Reference time (UTC)",t.ref_time],
    ["System time",t.system_time],["Last offset",t.last_offset],["RMS offset",t.rms_offset],
    ["Root delay",t.root_delay],["Root dispersion",t.root_dispersion],
    ["Leap status",t.leap_status],["Update interval",t.update_interval]
  ];
  $("tracking").innerHTML = rows.map(([k,v]) => `<div class="detail"><span>${esc(k)}</span><strong>${esc(v)}</strong></div>`).join("");
}
function renderSources(items) {
  $("sources").innerHTML = items.length ? items.map(s =>
    `<tr><td>${esc(s.mode + s.state)}</td><td>${esc(s.address)}</td><td>${esc(s.stratum)}</td><td>${esc(s.poll)}</td><td>${esc(s.reach)}</td><td>${esc(s.last_rx)}</td><td>${esc(s.last_sample)}</td></tr>`
  ).join("") : '<tr><td colspan="7" class="empty">No time sources returned</td></tr>';
}
function renderClients(items) {
  $("clients").innerHTML = items.length ? items.map(c =>
    `<tr><td><strong>${esc(c.address)}</strong></td><td>${esc(c.ntp_requests)}</td><td>${esc(c.ntp_dropped)}</td><td>${esc(c.ntp_interval)}</td><td>${esc(c.ntp_last_seen)}</td><td>${esc(c.cmd_requests)}</td></tr>`
  ).join("") : '<tr><td colspan="6" class="empty">No clients currently listed by Chrony</td></tr>';
  $("client-badge").textContent = `${items.length} client${items.length === 1 ? "" : "s"}`;
}
async function update() {
  try {
    const response = await fetch("/api/status", {cache:"no-store"});
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const d = await response.json();
    setMetric("service", d.service.active ? "Active" : "Inactive", d.service.active);
    $("service-detail").textContent = `chrony.service · ${d.service.state}`;
    setMetric("sync", d.synchronized ? "Synced" : "Not synced", d.synchronized);
    $("sync-detail").textContent = `Leap status: ${d.tracking.leap_status}`;
    setMetric("client-count", d.client_count, null);
    setMetric("request-count", Number(d.ntp_requests_total).toLocaleString(), null);
    detailRows(d.tracking);
    renderSources(d.sources);
    renderClients(d.clients);
    $("updated").textContent = "Updated " + new Date().toLocaleTimeString();
    $("polling").textContent = "· Refreshes every 5 seconds";
  } catch (error) {
    $("updated").textContent = "Update failed: " + error.message;
    setMetric("service", "Unavailable", false);
    setMetric("sync", "Unknown", false);
  }
}
update();
setInterval(update, refreshMs);
