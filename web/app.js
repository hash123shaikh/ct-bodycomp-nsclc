import { score, below, quantile } from "./model.js";

const $ = id => document.getElementById(id);
const COHORT = { lung1: "Lung1", radiogenomics: "Radiogenomics", acrin: "ACRIN 6668" };
const FIELDS = {   // label, unit, digits, slider from and to, color
  emphysema: ["Emphysema", "% of the lung", 1, 0, 45, "lung"], muscle_area: ["Muscle area", "cm²", 0, 55, 275, "muscle"],
  muscle_hu: ["Muscle brightness", "HU", 0, 10, 63, "muscle"], fat: ["Fat area", "cm²", 0, 0, 500, "fat"], bone: ["Bone brightness", "HU", 0, 65, 370, "bone"],
};
const NAMES = Object.keys(FIELDS);
const LAYERS = {
  muscle: "Red is muscle: 182 cm² on this slice. Its area shows how much muscle there is; its brightness shows how much fat lies inside it (darker means more).",
  fat: "Yellow is fat under the skin and on the chest wall: 151 cm² on this slice.",
  bone: "Green is the inside of the vertebra. Its brightness, averaged over the thoracic spine, stands for bone density: 103 HU in this patient.",
  lung: "Blue outline: the lungs. Blue points: very dark lung, below −950 HU, counted as emphysema: 6.3% of this patient's lungs. The tumor and 5 mm around it are left out.",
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

const layerButtons = [...document.querySelectorAll("[data-layer]")];
$("layer-text").textContent = LAYERS.muscle;
for (const b of layerButtons) b.onclick = () => {
  const on = b.getAttribute("aria-pressed") !== "true", name = b.dataset.layer;
  b.setAttribute("aria-pressed", on);
  document.querySelector(`[data-for=${name}]`).hidden = !on;
  const left = on ? b : layerButtons.findLast(x => x.getAttribute("aria-pressed") === "true");
  $("layer-text").textContent = left ? LAYERS[left.dataset.layer] : "The plain scan. Switch on a color to see what the software found.";
};

// ---- the score -----------------------------------------------------------------------------------------------------
let study, people, lung1Scores, now, who, testKey = "score", scanKey = "muscle_hu";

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
    <line x1="${x}" x2="${x}" y1="18" y2="94" stroke="var(--ink)" stroke-width="2.5"/><text class="strong" x="${Math.min(440, Math.max(60, x))}" y="12" text-anchor="middle">this patient</text><text x="490" y="${s > .7 ? 40 : 30}" text-anchor="end">bars: Lung1</text></svg>`;
}

function showWho() {
  $("patient").value = who ? who.id : "";
  $("who").textContent = who ? `${COHORT[who.cohort]}, patient ${who.id}. Scan ${who.dye ? "with" : "without"} contrast dye.${who.cut ? " The body is cut off at the edge of the picture, so muscle and fat may be too low." : ""}`
    : "Your own values, not a patient of the study.";
}

function choose(p) {
  who = p; now = { ...p.values };
  for (const n of NAMES) $(n).value = toSlider(n, now[n]);
  showWho(); showScore(); showScans();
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
  study = await (await fetch("data/study.json")).json();
  people = study.patients.map(([cohort, id, ...v]) => ({ cohort, id, values: Object.fromEntries(study.model.map((m, i) => [m.name, v[i]])), dye: v[5], cut: v[6] }));
  lung1Scores = people.filter(p => p.cohort === "lung1").map(p => score(study.model, p.values).score).sort((a, b) => a - b);
  buildFields();
  $("test-choice").innerHTML = buttons([["score", "The whole score"], ...NAMES.map(n => [n, FIELDS[n][0]])]);
  $("scan-choice").innerHTML = buttons(NAMES.map(n => [n, FIELDS[n][0]]));
  for (const b of $("test-choice").children) b.onclick = () => { testKey = b.dataset.key; showTest(); };
  for (const b of $("scan-choice").children) b.onclick = () => { scanKey = b.dataset.key; showScans(); };
  $("patient").innerHTML = `<option value="" hidden>Your own values</option>` + Object.entries(COHORT).map(([c, name]) => {
    const list = people.filter(p => p.cohort === c);
    return `<optgroup label="${name} (${list.length} patients)">${list.map(p => `<option>${p.id}</option>`).join("")}</optgroup>`; }).join("");
  $("patient").onchange = () => choose(people.find(p => p.id === $("patient").value));
  $("random").onclick = () => { const others = people.filter(p => p !== who); choose(others[Math.floor(Math.random() * others.length)]); };
  $("values").addEventListener("submit", e => e.preventDefault());
  $("values").addEventListener("input", e => { if (e.target.type !== "range") return; now[e.target.id] = fromSlider(e.target.id, Number(e.target.value)); who = null; showWho(); showScore(); showScans(); });
  $("table").innerHTML = `<table><thead><tr><th>Cohort</th><th>Patients</th>${NAMES.map(n => `<th>${FIELDS[n][0]}</th>`).join("")}</tr></thead><tbody>${GROUPS.map(([c, dye]) =>
    `<tr><td>${COHORT[c]}, ${dye ? "with" : "without"} dye</td><td>${valuesOf("fat", c, dye).length}</td>${NAMES.map(n => `<td>${quantile(valuesOf(n, c, dye), .5).toFixed(n === "emphysema" ? 2 : 0)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  choose(people.find(p => p.id === "LUNG1-001"));
  showTest();
  phone.onchange = () => { showTest(); showScans(); };
} catch (error) {
  console.error(error);
  $("total").textContent = "The data could not be loaded. Please reload the page.";
}
