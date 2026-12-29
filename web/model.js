// The fixed Lung1 model, as in src/ctbodycomp/model.py: weight x (measurement - Lung1 mean) / Lung1 SD, added up.
export function score(model, values) {
  const parts = model.map(m => {
    const x = m.log ? Math.log1p(values[m.name]) : values[m.name], z = (x - m.mean) / m.sd;
    return { name: m.name, z, value: m.weight * z };
  });
  return { score: parts.reduce((sum, p) => sum + p.value, 0), parts };
}

// Share of a sorted list that lies below x.
export function below(sorted, x) {
  let low = 0, high = sorted.length;
  while (low < high) { const mid = (low + high) >> 1; if (sorted[mid] < x) low = mid + 1; else high = mid; }
  return low / sorted.length;
}

export function quantile(sorted, q) {
  const i = (sorted.length - 1) * q, k = Math.floor(i);
  return sorted[k] + (i - k) * ((sorted[k + 1] ?? sorted[k]) - sorted[k]);
}
