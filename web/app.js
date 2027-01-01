import { score, below, quantile } from "./model.js";

const $ = id => document.getElementById(id);
const COHORT = { lung1: "Lung1", radiogenomics: "Radiogenomics", acrin: "ACRIN 6668" };
const FIELDS = {   // label, unit, digits, slider from and to, color
  emphysema: ["Emphysema", "% of the lung", 1, 0, 45, "lung"], muscle_area: ["Muscle area", "cm²", 0, 55, 275, "muscle"],
  muscle_hu: ["Muscle brightness", "HU", 0, 10, 63, "muscle"], fat: ["Fat area", "cm²", 0, 0, 500, "fat"], bone: ["Bone brightness", "HU", 0, 65, 370, "bone"],
};
const NAMES = Object.keys(FIELDS);
const LAYERS = {   // bit in the picture, color, what it says for a patient
  muscle: [1, [232, 84, 84], .58, v => `Red: muscle, ${show("muscle_area", v.muscle_area)} on this slice. Its brightness, ${show("muscle_hu", v.muscle_hu)}, tells how much fat lies inside it (darker means more).`],
  fat: [2, [244, 196, 48], .58, v => `Yellow: fat under the skin and on the chest wall, ${show("fat", v.fat)} on this slice.`],
  bone: [4, [120, 214, 88], .58, v => `Green: the inside of the vertebra. Averaged over the thoracic spine, its brightness is ${show("bone", v.bone)}, which stands for bone density.`],
  lung: [8, [86, 200, 240], .9, v => `Blue line: the lungs. Blue points: very dark lung, below −950 HU, counted as emphysema: ${show("emphysema", v.emphysema)} (all slices together).`],
};
const EFFECT = {
  emphysema: "Median emphysema was more than six times higher in Radiogenomics than in Lung1. In Radiogenomics it was 12.2% on sharp images and 0.14% on smooth ones: sharp images carry more noise, which can look like emphysema.",
  muscle_area: "Muscle area moves less with the dye. In Radiogenomics the body was cut off at the edge of the picture in 57% of the scans, so some muscle may be missing there.",
  muscle_hu: "Dye in the blood makes muscle brighter, and the score reads brighter muscle as healthier muscle.",
  fat: "Fat area differs little between scans with and without dye, compared with how much it differs between people.",
  bone: "Bone looks brighter in both new cohorts. Dye goes with brighter bone in two cohorts and darker bone in one, so no simple correction fits all.",
};
const signed = (v, d = 2) => { const s = Math.abs(v).toFixed(d); return (Number(s) === 0 ? "" : v < 0 ? "−" : "+") + s; };
const show = (name, v) => `${v.toFixed(FIELDS[name][2])}${name === "emphysema" ? "" : " "}${FIELDS[name][1]}`;
const press = (buttons, on) => { for (const b of buttons) b.setAttribute("aria-pressed", on(b)); };
const phone = matchMedia("(max-width: 700px)");
const buttons = list => list.map(([k, t]) => `<button type="button" data-key="${k}">${t}</button>`).join("");

// ---- theme and scan layers -----------------------------------------------------------------------------------------
const root = document.documentElement, themeButton = $("theme");
const nameTheme = () => { themeButton.textContent = root.dataset.theme === "dark" ? "Light mode" : "Dark mode"; };
nameTheme();
themeButton.onclick = () => { localStorage.setItem("theme", root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark"); nameTheme(); };

// ---- the list of patients ------------------------------------------------------------------------------------------
let study, people, lung1Scores, scales, who, now, visible = [], testKey = "score", scanKey = "muscle_hu";

function showList() {
  const cohort = $("cohort").value, text = $("find").value.trim().toLowerCase(), order = $("sort").value;
  visible = people.filter(p => (!cohort || p.cohort === cohort) && p.id.toLowerCase().includes(text));
  if (order !== "id") visible.sort((a, b) => (order === "up" ? 1 : -1) * (a.score - b.score));
  $("count").textContent = visible.length ? `${visible.length} patient${visible.length > 1 ? "s" : ""}, with their score` : "No patient has this number. Clear the search or choose another group.";
  $("list").innerHTML = visible.map(p => `<li><button type="button" style="--c:var(--${p.cohort})" data-id="${p.id}"${p === who ? ' aria-current="true"' : ""}><span>${p.id}</span>${signed(p.score)}</button></li>`).join("");
  mark();
}

function mark() {   // the chosen patient, kept in view inside the list (never moving the page)
  const list = $("list");
  list.querySelector("[aria-current]")?.removeAttribute("aria-current");
  const b = who && list.querySelector(`[data-id="${who.id}"]`);
  if (b) {
    b.setAttribute("aria-current", "true");
    const y = b.offsetTop - list.offsetTop;
    if (y < list.scrollTop || y + b.offsetHeight > list.scrollTop + list.clientHeight) list.scrollTop = y - list.clientHeight / 2;
  }
  const i = visible.indexOf(who);
  $("previous").disabled = !visible.length || i === 0;
  $("next").disabled = !visible.length || i === visible.length - 1;
  $("random").disabled = !visible.some(p => p !== who);
}

addEventListener("step", () => { if (visible.length) mark(); });   // steps.js: the list is on screen again

function step(by) {
  const i = visible.indexOf(who);
  choose(visible[i < 0 ? 0 : Math.min(visible.length - 1, Math.max(0, i + by))]);
}

// ---- the scan ------------------------------------------------------------------------------------------------------
const canvas = $("ct"), pen = canvas.getContext("2d", { willReadFrequently: true }), { width: W0, height: H0 } = canvas;
const layerButtons = [...document.querySelectorAll("[data-layer]")], isOn = b => b.getAttribute("aria-pressed") === "true";
let scan = null, lastLayer = "muscle";

function pixels(image) { pen.clearRect(0, 0, W0, H0); pen.drawImage(image, 0, 0); return pen.getImageData(0, 0, W0, H0); }
async function picture(src) { const i = new Image(); i.src = src; await i.decode(); return i; }

async function showScan() {
  const p = who;
  $("wait").textContent = "Loading the scan"; $("wait").hidden = false;
  try {
    const [gray, found] = await Promise.all([picture(`ct/${p.id}.webp`), picture(`ct/${p.id}.png`)]);
    if (p !== who) return;                 // another patient was chosen in the meantime
    scan = { found: pixels(found).data, gray: pixels(gray) };
    paint();
    $("wait").hidden = true;
    $("scale").style.width = `${10000 / scales[p.id]}%`;
    $("scale").textContent = "10 cm";
    const after = visible[visible.indexOf(p) + 1];
    if (after) for (const end of ["webp", "png"]) new Image().src = `ct/${after.id}.${end}`;
  } catch {
    if (p !== who) return;
    scan = null; pen.clearRect(0, 0, W0, H0);
    $("wait").textContent = "This scan could not be loaded. Choose the patient again.";
  }
}

function paint() {
  if (!scan) return;
  const out = new ImageData(new Uint8ClampedArray(scan.gray.data), W0, H0), d = out.data;
  const on = layerButtons.filter(isOn).map(b => LAYERS[b.dataset.layer]);
  for (let i = 0; i < d.length; i += 4) {
    const bits = Math.round(scan.found[i] / 16);
    if (bits) for (const [bit, color, strength] of on) if (bits & bit) for (let k = 0; k < 3; k++) d[i + k] += (color[k] - d[i + k]) * strength;
  }
  pen.putImageData(out, 0, 0);
}

function showLayerText() {
  $("layer-text").textContent = lastLayer ? LAYERS[lastLayer][3](who.values) : "The plain scan, as the software received it. Switch on a color to see what was found.";
  $("plain").setAttribute("aria-pressed", !layerButtons.some(isOn));
  canvas.setAttribute("aria-label", `CT slice through the upper chest of patient ${who.id}. Shown in color: ${layerButtons.filter(isOn).map(b => b.textContent.toLowerCase()).join(", ") || "nothing"}.`);
}
for (const b of layerButtons) b.onclick = () => {
  b.setAttribute("aria-pressed", !isOn(b));
  lastLayer = isOn(b) ? b.dataset.layer : layerButtons.findLast(isOn)?.dataset.layer;
  showLayerText(); paint();
};
$("plain").onclick = () => {
  const show = !layerButtons.some(isOn);           // a second click brings the colors back
  for (const b of layerButtons) b.setAttribute("aria-pressed", show);
  lastLayer = show ? "muscle" : null;
  showLayerText(); paint();
};

// ---- the score -----------------------------------------------------------------------------------------------------
const toSlider = (name, v) => name === "emphysema" ? Math.log1p(v) : v;      // emphysema: finer steps for low values
const fromSlider = (name, v) => name === "emphysema" ? Math.expm1(v) : v;

function buildFields() {
  $("fields").innerHTML = study.model.map(m => {
    const [label, , , low, high, color] = FIELDS[m.name], a = toSlider(m.name, low), b = toSlider(m.name, high), at = (m.mean - a) / (b - a);
    return `<div class="field" style="--c:var(--${color})"><label for="${m.name}">${label}</label><output for="${m.name}"></output>
      <div class="track"><input type="range" id="${m.name}" min="${a}" max="${b}" step="${(b - a) / 200}"><i style="left:calc(8px + (100% - 16px) * ${at})"></i></div></div>`;
  }).join("");
}

function showScore() {
  const r = score(study.model, now), s = r.score, share = Math.round(100 * below(lung1Scores, s));
  for (const n of NAMES) {
    document.querySelector(`output[for=${n}]`).textContent = show(n, now[n]);
    $(n).setAttribute("aria-valuetext", show(n, now[n]));
  }
  $("total").textContent = signed(s);
  $("meaning").textContent = `Higher than ${share}% of the 406 Lung1 patients. ${s > .1 ? "In Lung1, a score above 0 went with a higher risk of death." : s < -.1 ? "In Lung1, a score below 0 went with a lower risk of death." : "This is close to the Lung1 average."} At other hospitals, this could not be confirmed.`;
  $("mini").textContent = `Score ${signed(s)}, higher than ${share}% of Lung1`;
  const widest = Math.max(.25, ...r.parts.map(p => Math.abs(p.value)));
  $("parts").innerHTML = r.parts.map(p => `<div class="part"><span>${FIELDS[p.name][0]}</span>
    <span class="bar"><i class="${p.value > 0 ? "up" : "down"}" style="width:${50 * Math.abs(p.value) / widest}%"></i></span><b>${signed(p.value)}</b></div>`).join("");
  // where it lies among the Lung1 patients
  const low = -1.6, high = 1.2, bins = 28, counts = Array(bins).fill(0), X = v => 10 + 480 * (Math.min(high, Math.max(low, v)) - low) / (high - low);
  for (const v of lung1Scores) counts[Math.floor((v - low) / (high - low) * bins)]++;
  const top = Math.max(...counts), x = X(s);
  $("place").innerHTML = `<svg viewBox="0 0 500 126" role="img" aria-label="The score among the 406 Lung1 patients">
    ${counts.map((c, i) => c ? `<rect x="${10 + 480 / bins * i + 1}" width="${480 / bins - 2}" y="${94 - 70 * c / top}" height="${70 * c / top}" rx="1.5" fill="var(--lung1)" opacity=".45"/>` : "").join("")}
    <line x1="10" x2="490" y1="94" y2="94" stroke="var(--rest)"/>${[-1.5, -1, -.5, 0, .5, 1].map(v => `<text x="${X(v)}" y="113" text-anchor="middle">${String(v).replace("-", "−")}</text>`).join("")}
    <line x1="${x}" x2="${x}" y1="18" y2="94" stroke="var(--ink)" stroke-width="2.5"/><text class="strong" x="${Math.min(440, Math.max(60, x))}" y="12" text-anchor="middle">${NAMES.every(n => now[n] === who.values[n]) ? "this patient" : "your values"}</text><text x="490" y="${s > .7 ? 40 : 30}" text-anchor="end">bars: Lung1</text></svg>`;
}

function showWho() {
  const changed = NAMES.some(n => now[n] !== who.values[n]);
  $("who").textContent = `${who.id}, ${COHORT[who.cohort]}. Scan ${who.dye ? "with" : "without"} contrast dye.${who.cut ? " The body is cut off at the edge, so muscle and fat may be too low." : ""}`;
  $("mine").textContent = changed ? `Values changed by you, starting from ${who.id}` : `Measured on the CT of ${who.id}`;
  $("reset").disabled = !changed;
}

function setValues() {
  now = { ...who.values };
  for (const n of NAMES) $(n).value = toSlider(n, now[n]);
  showWho(); showScore(); showScans();
}

function choose(p) {
  who = p;
  history.replaceState(null, "", `?patient=${p.id}${location.hash}`);
  setValues(); mark(); showLayerText(); showScan();
}

// ---- the test ------------------------------------------------------------------------------------------------------
function showTest() {
  const t = study.tests, whole = testKey === "score";
  press($("test-choice").children, b => b.dataset.key === testKey);
  const rows = whole ? ["radiogenomics", "acrin"].map(c => [c, t[c].score])
    : [["lung1", study.lung1.markers[testKey]], ...["radiogenomics", "acrin"].map(c => [c, t[c].markers[testKey]])];
  const label = whole ? "" : FIELDS[testKey][0], away = v => v < 1 ? "below" : "above";
  $("test-text").textContent = whole
    ? `Not passed, twice. In Radiogenomics the ratio is ${t.radiogenomics.score[0]}, but very uncertain (p = ${t.radiogenomics.p.toFixed(2)}). In ACRIN 6668, the blind test, it is ${t.acrin.score[0]}, on the wrong side of 1 (p = ${t.acrin.p}). One full point of score is a big step: nine in ten Lung1 patients lie between −0.5 and +0.5.`
    : (() => { const same = rows.slice(1).filter(([, v]) => away(v[0]) === away(rows[0][1][0])).length;
        return `${label}: ${rows[0][1][0].toFixed(2)} in Lung1, ${rows[1][1][0].toFixed(2)} in Radiogenomics and ${rows[2][1][0].toFixed(2)} in ACRIN 6668. ` +
          (same === 2 ? "All three point the same way." : same === 1 ? "One new cohort points the other way." : "Both new cohorts point the other way.") +
          " Below 1 means that more of it goes with a lower risk of death."; })();
  const small = phone.matches, W = small ? 480 : 860, left = small ? 14 : 250, right = W - (small ? 14 : 150), low = Math.log(whole ? .3 : .45), high = Math.log(whole ? 8 : 1.6);
  const X = v => left + (Math.log(v) - low) / (high - low) * (right - left), step = small ? 82 : 58, H = rows.length * step + 34;
  const n = { lung1: study.lung1, ...t };
  $("test-chart").innerHTML = `<svg viewBox="0 0 ${W} ${H + 44}" role="img" aria-label="Hazard ratios by cohort">
    <line x1="${X(1)}" x2="${X(1)}" y1="22" y2="${H}" stroke="var(--rest)" stroke-dasharray="5 4"/><text x="${X(1) - 8}" y="14" text-anchor="end">lower risk</text><text x="${X(1) + 8}" y="14">higher risk</text>
    ${rows.map(([c, [hr, a, b]], i) => { const y = 34 + i * step + (small ? 42 : 24), text = `${COHORT[c]}${c === "acrin" ? " (blind test)" : c === "lung1" ? " (where it was built)" : ""}`, info = `${n[c].n} patients, ${n[c].deaths} deaths`;
      return (small ? `<text x="${left}" y="${y - 20}"><tspan class="strong">${text}</tspan> ${info}</text>` : `<text class="strong" x="0" y="${y - 3}">${text}</text><text x="0" y="${y + 15}">${info}</text><text class="strong" x="${right + 14}" y="${y + 5}">${hr.toFixed(2)}</text><text x="${right + 48}" y="${y + 5}">${a.toFixed(2)} to ${b.toFixed(2)}</text>`) +
        `<line x1="${X(a)}" x2="${X(b)}" y1="${y}" y2="${y}" stroke="var(--${c})" stroke-width="3" stroke-linecap="round"/><circle cx="${X(hr)}" cy="${y}" r="7" fill="var(--${c})" stroke="var(--page)" stroke-width="2"/>` +
        (small ? `<text class="strong" x="${X(hr)}" y="${y + 24}" text-anchor="middle">${hr.toFixed(2)} (${a.toFixed(2)} to ${b.toFixed(2)})</text>` : ""); }).join("")}
    <line x1="${left}" x2="${right}" y1="${H}" y2="${H}" stroke="var(--rest)"/>${(whole ? [.5, 1, 2, 4] : [.5, .7, 1, 1.4]).map(v => `<text x="${X(v)}" y="${H + 18}" text-anchor="middle">${v}</text>`).join("")}
    <text x="${(left + right) / 2}" y="${H + 38}" text-anchor="middle">hazard ratio ${whole ? "for one point of score" : "for one Lung1 standard deviation more"}</text></svg>`;
}

// ---- the scans -----------------------------------------------------------------------------------------------------
const GROUPS = Object.keys(COHORT).flatMap(c => [[c, 0], [c, 1]]);
const valuesOf = (key, cohort, dye) => people.filter(p => p.cohort === cohort && p.dye === dye).map(p => p.values[key]).sort((a, b) => a - b);

function showScans() {
  const key = scanKey, m = study.model.find(x => x.name === key), [label, unit, digits, , , color] = FIELDS[key], log = key === "emphysema";
  press($("scan-choice").children, b => b.dataset.key === key);
  const groups = GROUPS.map(([c, dye]) => ({ c, dye, v: valuesOf(key, c, dye) })), med = groups.map(g => quantile(g.v, .5));
  const f = v => log ? Math.log1p(v) : v, moves = (f(med[1]) - f(med[0])) / m.sd * m.weight;
  const shown = v => v.toFixed(log ? 2 : digits);
  $("scan-text").textContent = `Lung1: median ${shown(med[0])}${log ? "" : " "}${unit} without dye, ${shown(med[1])} with dye. That gap alone would move the score by ${signed(moves)}. ${EFFECT[key]}`;
  const small = phone.matches, W = small ? 480 : 860, left = small ? 14 : 210, right = W - (small ? 60 : 80), row = small ? 66 : 42, H = groups.length * row + 24;
  const T = v => log ? Math.log10(v + .1) : v, all = groups.flatMap(g => g.v), low = T(Math.min(...all)), high = T(Math.max(...all)), X = v => left + Math.min(1, Math.max(0, (T(v) - low) / (high - low))) * (right - left);
  const ticks = { emphysema: [0, .3, 1, 3, 10, 30], muscle_area: [75, 125, 175, 225], muscle_hu: [10, 20, 30, 40, 50, 60], fat: [0, 150, 300, 450, 600], bone: [100, 150, 200, 250, 300, 350] }[key];
  $("scan-chart").innerHTML = `<svg viewBox="0 0 ${W} ${H + 42}" role="img" aria-label="${label} of all patients by cohort and contrast dye">
    <line x1="${X(now[key])}" x2="${X(now[key])}" y1="10" y2="${H}" stroke="var(--${color})" stroke-width="2" stroke-dasharray="6 4"/>
    ${groups.map((g, i) => { const y = 20 + i * row + (small ? 40 : 18), name = `${COHORT[g.c]}, ${g.dye ? "with" : "without"} dye`;
      return (small ? `<text x="${left}" y="${y - 21}"><tspan class="strong">${name}</tspan> (${g.v.length})</text>` : `<text x="0" y="${y + 5}"><tspan class="strong">${name}</tspan> (${g.v.length})</text>`) +
        `<g fill="var(--${g.c})" opacity=".42">${g.v.map((v, j) => `<circle cx="${X(v).toFixed(1)}" cy="${(y - 9 + (j * 7919 % 19)).toFixed(0)}" r="2.6"/>`).join("")}</g>
        <rect x="${X(med[i]) - 2.5}" y="${y - 14}" width="5" height="28" rx="2" fill="var(--ink)" stroke="var(--page)" stroke-width="1.5"/><text class="strong" x="${right + 14}" y="${y + 5}">${shown(med[i])}</text>`; }).join("")}
    <line x1="${left}" x2="${right}" y1="${H}" y2="${H}" stroke="var(--rest)"/>${ticks.map(v => `<text x="${X(v)}" y="${H + 18}" text-anchor="middle">${v}</text>`).join("")}
    <text x="${(left + right) / 2}" y="${H + 38}" text-anchor="middle">${label.toLowerCase()}, ${unit}</text><text x="${right + 14}" y="12">median</text></svg>`;
}

// ---- start ---------------------------------------------------------------------------------------------------------
try {
  [study, scales] = await Promise.all(["data/study.json", "ct/index.json"].map(async f => (await fetch(f)).json()));
  people = study.patients.map(([cohort, id, ...v]) => ({ cohort, id, values: Object.fromEntries(study.model.map((m, i) => [m.name, v[i]])), dye: v[5], cut: v[6] }));
  for (const p of people) p.score = score(study.model, p.values).score;
  lung1Scores = people.filter(p => p.cohort === "lung1").map(p => p.score).sort((a, b) => a - b);
  buildFields();
  $("test-choice").innerHTML = buttons([["score", "The whole score"], ...NAMES.map(n => [n, FIELDS[n][0]])]);
  $("scan-choice").innerHTML = buttons(NAMES.map(n => [n, FIELDS[n][0]]));
  for (const b of $("test-choice").children) b.onclick = () => { testKey = b.dataset.key; showTest(); };
  for (const b of $("scan-choice").children) b.onclick = () => { scanKey = b.dataset.key; showScans(); };
  $("cohort").innerHTML = `<option value="">All ${people.length} patients</option>` + Object.entries(COHORT).map(([c, name]) => `<option value="${c}">${name} (${people.filter(p => p.cohort === c).length})</option>`).join("");
  for (const id of ["cohort", "sort"]) $(id).onchange = showList;
  $("find").oninput = showList;
  $("find").onkeydown = e => { if (e.key === "Enter" && visible.length) choose(visible[0]); };
  $("list").onclick = e => { const b = e.target.closest("button"); if (b) choose(people.find(p => p.id === b.dataset.id)); };
  $("list").onkeydown = e => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault(); step(e.key === "ArrowDown" ? 1 : -1);
    $("list").querySelector("[aria-current]")?.focus({ preventScroll: true });
  };
  $("previous").onclick = () => step(-1);
  $("next").onclick = () => step(1);
  $("random").onclick = () => { const others = visible.filter(p => p !== who); choose(others[Math.floor(Math.random() * others.length)]); };
  $("reset").onclick = setValues;
  $("values").addEventListener("submit", e => e.preventDefault());
  $("values").addEventListener("input", e => { now[e.target.id] = fromSlider(e.target.id, Number(e.target.value)); showWho(); showScore(); showScans(); });
  $("table").innerHTML = `<table><thead><tr><th>Cohort</th><th>Patients</th>${NAMES.map(n => `<th>${FIELDS[n][0]}</th>`).join("")}</tr></thead><tbody>${GROUPS.map(([c, dye]) =>
    `<tr><td>${COHORT[c]}, ${dye ? "with" : "without"} dye</td><td>${valuesOf("fat", c, dye).length}</td>${NAMES.map(n => `<td>${quantile(valuesOf(n, c, dye), .5).toFixed(n === "emphysema" ? 2 : 0)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  const asked = new URLSearchParams(location.search).get("patient");
  who = people.find(p => p.id === asked) || people.find(p => p.id === "LUNG1-001");
  showList(); choose(who);
  showTest();
  phone.onchange = () => { showTest(); showScans(); };
} catch (error) {
  console.error(error);
  $("total").textContent = "The data could not be loaded. Please reload the page.";
}
