#!/usr/bin/env python3
"""Download a public TCIA collection straight into a clean analysis layout.

Layout:  DST/patients/<PatientID>/<Modality>/               (one series of that modality)
         DST/patients/<PatientID>/<Modality>/<date>_S<num>_<desc>/   (several series)
         DST/clinical/  DST/metadata/{series_index.csv, series_metadata.json, LICENSE}

Resumable (.done marker per series). File counts are checked against TCIA's ImageCount.
Usage: python3 -I tcia_download_clean.py "<Collection>" DST [extra_url ...]
Optional: TCIA_SERIES_LIST=/path/uids.txt  -> download only the SeriesInstanceUIDs listed (one per line).
"""
import collections, csv, io, json, os, re, sys, time, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

API = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
COLL, DST = sys.argv[1], os.path.abspath(sys.argv[2])
EXTRAS = sys.argv[3:]
WORKERS = 4


def fetch(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=900) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  retry {i+1}: {e}", flush=True)
            time.sleep(15 * (i + 1))


def safe(s):
    return re.sub(r"[^A-Za-z0-9.-]+", "_", (s or "").strip()).strip("_")[:40] or "series"


def extract(data, dest, single_name=None):
    os.makedirs(dest, exist_ok=True)
    root = os.path.realpath(dest)
    n, lic = 0, None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members = [m for m in z.infolist() if not m.is_dir()]
        dcms = [m for m in members if m.filename.lower().endswith(".dcm")]
        for m in members:
            base = os.path.basename(m.filename)
            if not base.lower().endswith(".dcm"):
                if base == "LICENSE":
                    lic = z.read(m)
                continue
            name = single_name if (single_name and len(dcms) == 1) else base
            target = os.path.realpath(os.path.join(root, name))
            if not target.startswith(root + os.sep):
                raise ValueError(f"unsafe path in zip: {m.filename}")
            with open(target, "wb") as fh:
                fh.write(z.read(m))
            n += 1
    return n, lic


def main():
    for d in ("clinical", "metadata", "patients"):
        os.makedirs(os.path.join(DST, d), exist_ok=True)
    for url in EXTRAS:
        p = os.path.join(DST, "clinical", os.path.basename(urllib.parse.urlparse(url).path))
        if not os.path.exists(p):
            open(p, "wb").write(fetch(url))
    q = urllib.parse.quote(COLL)
    series = json.loads(fetch(f"{API}/getSeries?Collection={q}&format=json"))
    keep = os.environ.get("TCIA_SERIES_LIST")
    if keep:
        uids = {l.strip() for l in open(keep) if l.strip()}
        series = [s for s in series if s["SeriesInstanceUID"] in uids]
        print(f"series list {keep}: {len(uids)} requested, {len(series)} found in collection", flush=True)
    json.dump(series, open(os.path.join(DST, "metadata", "series_metadata.json"), "w"), indent=1)

    count = collections.Counter((s["PatientID"], s["Modality"]) for s in series)
    for s in series:
        pid, mod = s["PatientID"], s["Modality"]
        rel = os.path.join("patients", pid, mod)
        if count[(pid, mod)] > 1:
            date = (s.get("SeriesDate") or s.get("StudyDate") or "nodate")[:10].replace("-", "")
            rel = os.path.join(rel, f'{date}_S{s.get("SeriesNumber", "x")}_{safe(s.get("SeriesDescription"))}_{s["SeriesInstanceUID"][-6:]}')
        s["_rel"] = rel

    def job(s):
        dest = os.path.join(DST, s["_rel"])
        done = os.path.join(dest, ".done")
        if os.path.exists(done):
            return int(open(done).read()), None
        single = f'{s["Modality"].lower()}.dcm' if s["Modality"] in ("SEG", "RTSTRUCT") else None
        n, lic = extract(fetch(f'{API}/getImage?SeriesInstanceUID={s["SeriesInstanceUID"]}'), dest, single)
        open(done, "w").write(str(n))
        return n, lic

    print(f"{COLL}: {len(series)} series, {len({s['PatientID'] for s in series})} patients -> {DST}", flush=True)
    bad, k = [], 0
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = {ex.submit(job, s): s for s in series}
        for f in as_completed(futs):
            s, k = futs[f], k + 1
            try:
                n, lic = f.result()
                s["_n"] = n
                if lic and not os.path.exists(os.path.join(DST, "metadata", "LICENSE")):
                    open(os.path.join(DST, "metadata", "LICENSE"), "wb").write(lic)
                exp = int(s.get("ImageCount") or n)
                flag = "" if n == exp else f"  COUNT MISMATCH (expected {exp})"
                if flag:
                    bad.append(s["SeriesInstanceUID"])
                print(f"[{k}/{len(series)}] ok {s['PatientID']} {s['_rel'].split('/',2)[2]} n={n}{flag}", flush=True)
            except Exception as e:
                bad.append(s["SeriesInstanceUID"])
                print(f"[{k}/{len(series)}] FAIL {s['PatientID']} {s['Modality']}: {e}", flush=True)

    cols = ["patient_id", "modality", "path", "n_files", "series_description", "series_number",
            "series_date", "study_date", "manufacturer", "model", "study_uid", "series_uid"]
    with open(os.path.join(DST, "metadata", "series_index.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for s in sorted(series, key=lambda x: (x["PatientID"], x["Modality"], x["_rel"])):
            w.writerow([s["PatientID"], s["Modality"], s["_rel"], s.get("_n", ""), s.get("SeriesDescription", ""),
                        s.get("SeriesNumber", ""), s.get("SeriesDate", ""), s.get("StudyDate", ""),
                        s.get("Manufacturer", ""), s.get("ManufacturerModelName", ""),
                        s["StudyInstanceUID"], s["SeriesInstanceUID"]])
    print(f"DONE {COLL}. problems: {len(bad)}", flush=True)
    if bad:
        open(os.path.join(DST, "metadata", "problem_series.txt"), "w").write("\n".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
