// The trace graph page of the trace-graph directive (sphinx_needs_trace/graph.py): boxes like a class diagram,
// a list of the trace items by type, and the trace of the chosen item up to the top of the chain and down to the test results.
// The settings say how to read the trace model (graph.py); no type and no link is named here.
const { settings, elements } = JSON.parse(document.querySelector(".trace-graph-data").textContent);

function escapeXml(text) { return text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]); }

// A box like a class diagram: ID and title, a line, then the attributes.
function box(n) {
  const header = [n.id, n.title.length > 48 ? n.title.slice(0, 47) + "…" : n.title];
  const attributes = [`type: ${n.type_name}`];
  if (n.platforms.length) attributes.push(`platforms: ${n.platforms.join(", ")}`);
  if (n.result) attributes.push(`result: ${n.result}`);
  for (const rule of n.findings) attributes.push(`finding: ${rule}`);
  const width = Math.max(150, n.id.length * 8 + 20, ...[...header, ...attributes].map((l) => l.length * 7 + 20)); // the ID is bold, so wider
  const sep = 2 * 16 + 10, height = sep + attributes.length * 16 + 10;
  const red = (l) => l === "result: failed" || l.startsWith("finding:");
  const text = (l, y, bold, fill) => `<text x="10" y="${y}"${bold ? ' font-weight="bold"' : ""} fill="${fill}">${escapeXml(l)}</text>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 3}" height="${height * 3}" viewBox="0 0 ${width} ${height}" font-family="Helvetica Neue, Arial, sans-serif" font-size="12">` +
    `<rect width="${width}" height="${sep}" fill="${settings.colors[n.type] || "#eef0f3"}" fill-opacity="0.6"/>` +
    header.map((l, i) => text(l, 16 + i * 16, i === 0, "#212529")).join("") +
    `<line x1="0" y1="${sep}" x2="${width}" y2="${sep}" stroke="#868e96"/>` +
    attributes.map((l, i) => text(l, sep + 16 + i * 16, false, red(l) ? "#c92a2a" : "#495057")).join("") + "</svg>";
  return { svg: "data:image/svg+xml;utf8," + encodeURIComponent(svg), w: width, h: height };
}

for (const element of elements) {
  if (!("source" in element.data)) Object.assign(element.data, box(element.data), { finding: element.data.findings.length > 0 });
}

const cy = cytoscape({
  container: document.getElementById("cy"), elements, layout: { name: "preset" }, minZoom: 0.1, maxZoom: 3,
  style: [
    { selector: "node", style: { shape: "round-rectangle", width: "data(w)", height: "data(h)", "background-color": "#fff",
      "background-image": "data(svg)", "background-width": "100%", "background-height": "100%", "border-width": 1, "border-color": "#868e96" } },
    { selector: "node[?finding]", style: { "border-width": 2, "border-color": "#c92a2a" } },
    { selector: "edge", style: { "curve-style": "bezier", "target-arrow-shape": "triangle", width: 1.5, "line-color": "#adb5bd",
      "target-arrow-color": "#adb5bd", label: "data(link)", "font-size": 10, color: "#6c757d", "text-background-color": "#fafbfc", "text-background-opacity": 1 } },
    { selector: ".start", style: { "border-width": 3, "border-color": "#0b5ed7", "underlay-color": "#0b5ed7", "underlay-opacity": 0.18, "underlay-padding": 10 } },
    { selector: ".selected", style: { "border-width": 3, "border-color": "#0b5ed7" } },
    { selector: "node[?finding].start, node[?finding].selected", style: { "border-color": "#c92a2a" } },
    { selector: ".faded", style: { opacity: 0.15 } },
  ],
});

// A link points up the chain, except the ones the settings name: those point at what sits below.
const pointsDown = (edge) => settings.down_links.includes(edge.data("link"));
const pointsUp = (edge) => !pointsDown(edge);
const isResult = (n) => n.data("type") === settings.result_type;
const up = (n) => n.outgoers("edge").filter(pointsUp).targets().union(n.incomers("edge").filter(pointsDown).sources());
const down = (n) => n.incomers("edge").filter(pointsUp).sources().union(n.outgoers("edge").filter(pointsDown).targets());
function walk(node, step) {
  let seen = cy.collection(), todo = node;
  while (todo.nonempty()) { seen = seen.union(todo); todo = step(todo).difference(seen); }
  return seen;
}
// Everything an item traces to: all the way up to the top of the chain, and all the way down to the test results.
function chain(node) { return walk(node, up).union(walk(node, down)); }

// A view is a title, the item it starts from (if any) and the boxes it shows. History lets Back return to the one before.
// The start view has every trace item; the test results come with the checkbox, as in every view.
const OVERVIEW = { title: "Start view", start: null, nodes: () => cy.nodes() };
let view = OVERVIEW, history = [], selected = null, showResults = false;
const el = (id) => document.getElementById(id);

function go(next) { history.push(view); view = next; render(); }

function render() {
  let nodes = view.nodes();
  // The checkbox is off in a view without test results.
  el("show-results").disabled = nodes.filter(isResult).empty();
  if (!showResults) nodes = nodes.filter((n) => !isResult(n));
  const edges = nodes.edgesWith(nodes);
  cy.elements().style("display", "none").removeClass("selected faded start");
  nodes.union(edges).style("display", "element");
  layers(nodes);
  cy.fit(nodes, 80);
  // A few boxes would fill the window at a huge size: never start zoomed in past normal size.
  if (cy.zoom() > 1) { cy.zoom(1); cy.center(nodes); }
  if (view.start) cy.getElementById(view.start).addClass("start");
  select(null);
  el("view-title").textContent = view.title;
  el("view-count").textContent = `· ${nodes.length} trace items`;
  el("back").disabled = history.length === 0;
  el("overview").disabled = view === OVERVIEW;
  drawList();
}

// Layers from the top of the chain down, each row centred; a long row wraps, so the boxes stay readable.
const PER_ROW = 6;
function layers(nodes) {
  // What a box hangs under: what it is linked up to, among the boxes shown.
  const above = (n) => up(n).intersection(nodes);
  const depth = new Map();
  const depthOf = (n) => {
    if (!depth.has(n.id())) {
      depth.set(n.id(), 0); // also stops a cycle
      depth.set(n.id(), above(n).reduce((max, parent) => Math.max(max, depthOf(parent) + 1), 0));
    }
    return depth.get(n.id());
  };
  const rows = [];
  nodes.sort((a, b) => a.id().localeCompare(b.id())).forEach((n) => (rows[depthOf(n)] ||= []).push(n));
  let y = 0;
  for (const layer of rows.filter(Boolean)) {
    for (let i = 0; i < layer.length; i += PER_ROW) {
      const row = layer.slice(i, i + PER_ROW);
      const width = row.reduce((sum, n) => sum + n.data("w") + 40, -40);
      const height = Math.max(...row.map((n) => n.data("h")));
      let x = -width / 2;
      for (const n of row) { n.position({ x: x + n.data("w") / 2, y: y + height / 2 }); x += n.data("w") + 40; }
      y += height + (i + PER_ROW < layer.length ? 30 : 90);
    }
  }
}

function traceOf(node) {
  return { title: `Trace of ${node.id()}: ${node.data("title")}`, start: node.id(), nodes: () => chain(node) };
}

// A click highlights the box and its direct links, and offers what to do with it.
function select(node) {
  selected = node;
  cy.elements().removeClass("selected faded");
  el("selection").style.display = node ? "flex" : "none";
  if (!node) return;
  cy.elements(":visible").not(node.closedNeighborhood()).addClass("faded");
  node.addClass("selected");
  el("open").disabled = !node.data("url");
  el("selection").querySelector(".name").innerHTML = `<b>${escapeXml(node.id())}</b> <span>${escapeXml(node.data("title"))}</span>`;
}
cy.on("tap", (event) => select(event.target !== cy && event.target.isNode() ? event.target : null));
cy.on("dbltap", "node", (event) => go(traceOf(event.target)));

el("trace").onclick = () => go(traceOf(selected));
el("only").onclick = () => {
  const node = selected, shown = node.closedNeighborhood().nodes(":visible");
  go({ title: `${node.id()} and its direct links`, start: node.id(), nodes: () => shown });
};
el("open").onclick = () => window.open(selected.data("url"), "_blank");
el("back").onclick = () => { view = history.pop(); render(); };
el("overview").onclick = () => go(OVERVIEW);
el("show-results").onchange = (event) => { showResults = event.target.checked; render(); };

const zoomBy = (factor) => cy.zoom({ level: cy.zoom() * factor, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
el("zoom-in").onclick = () => zoomBy(1.3);
el("zoom-out").onclick = () => zoomBy(1 / 1.3);
el("fit").onclick = () => cy.fit(cy.elements(":visible"), 80);

// The list: the trace items under a heading per type, or the matches of the search.
function row(n) {
  const warn = n.data("findings").length ? ' <span class="warn" title="Has a finding">⚠</span>' : "";
  const current = view.start === n.id() ? ' class="current"' : "";
  return `<div data-id="${escapeXml(n.id())}"${current}><b>${escapeXml(n.data("title"))}${warn}</b><span>${escapeXml(n.id())} · ${escapeXml(n.data("type_name"))}</span></div>`;
}
function drawList() {
  const q = el("search").value.trim().toLowerCase();
  if (q) {
    const matches = cy.nodes().filter((n) => (showResults || !isResult(n)) && (n.id().toLowerCase().includes(q) || n.data("title").toLowerCase().includes(q)));
    el("list").innerHTML = `<h2>${matches.length} matches</h2>` + matches.slice(0, 60).map(row).join("");
  } else {
    el("list").innerHTML = settings.types.map(([type, title]) => {
      const rows = cy.nodes().filter((n) => n.data("type") === type && (showResults || !isResult(n)));
      return rows.empty() ? "" : `<h2>${escapeXml(title)}</h2>` + rows.map(row).join("");
    }).join("");
  }
}
el("search").addEventListener("input", drawList);
el("list").addEventListener("click", (event) => {
  const item = event.target.closest("[data-id]");
  if (item) go(traceOf(cy.getElementById(item.dataset.id)));
});

// "#start=<ID>" in the address opens the page on the trace of that item; a title works too, the first type of the list wins.
const wanted = new URLSearchParams(location.hash.slice(1)).get("start") || "";
const byId = cy.getElementById(wanted);
const typeOrder = settings.types.map(([type]) => type);
const titled = cy.nodes().filter((n) => wanted && n.data("title") === wanted).sort((a, b) => typeOrder.indexOf(a.data("type")) - typeOrder.indexOf(b.data("type")));
const start = byId.nonempty() ? byId : titled.first();
if (start.nonempty()) go(traceOf(start));
else render();
