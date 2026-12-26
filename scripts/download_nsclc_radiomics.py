#!/usr/bin/env python3
"""Download the TCIA NSCLC-Radiomics (Lung1) collection via the public NBIA API.

Resumable: series already extracted (marked by a .done file) are skipped.
Usage: python3 -I download_nsclc_radiomics.py [OUT_DIR] [WORKERS]
"""
import io, json, os, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

API = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
COLLECTION = "NSCLC-Radiomics"
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/data/NSCLC-Radiomics"))
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
EXTRAS = {
    "NSCLC-Radiomics-Lung1.clinical-version3-Oct-2019.csv":
        "https://www.cancerimagingarchive.net/wp-content/uploads/NSCLC-Radiomics-Lung1.clinical-version3-Oct-2019.csv",
}


def fetch(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=600) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))
            print(f"  retry {i+1} for {url[:90]}...: {e}", flush=True)


def safe_extract(data, dest):
    os.makedirs(dest, exist_ok=True)
    root = os.path.realpath(dest)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for m in z.infolist():
            if m.is_dir():
                continue
            name = os.path.basename(m.filename)  # flatten; DICOM files only
            target = os.path.realpath(os.path.join(root, name))
            if not target.startswith(root + os.sep):
                raise ValueError(f"unsafe path in zip: {m.filename}")
            with z.open(m) as src, open(target, "wb") as dst:
                dst.write(src.read())
        return len(z.infolist())


def get_series(s):
    dest = os.path.join(OUT, s["PatientID"], f'{s["Modality"]}_{s["SeriesInstanceUID"]}')
    done = os.path.join(dest, ".done")
    if os.path.exists(done):
        return "skip", s
    data = fetch(f'{API}/getImage?SeriesInstanceUID={s["SeriesInstanceUID"]}')
    n = safe_extract(data, dest)
    open(done, "w").write(str(n))
    return "ok", s


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, url in EXTRAS.items():
        p = os.path.join(OUT, name)
        if not os.path.exists(p):
            open(p, "wb").write(fetch(url))
    series = json.loads(fetch(f"{API}/getSeries?Collection={COLLECTION}&format=json"))
    json.dump(series, open(os.path.join(OUT, "series_metadata.json"), "w"), indent=1)
    total = len(series)
    print(f"{total} series, {len({x['PatientID'] for x in series})} patients -> {OUT}", flush=True)
    failed, n = [], 0
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = {ex.submit(get_series, s): s for s in series}
        for f in as_completed(futs):
            n += 1
            s = futs[f]
            try:
                st, _ = f.result()
                print(f"[{n}/{total}] {st} {s['PatientID']} {s['Modality']}", flush=True)
            except Exception as e:
                failed.append(s["SeriesInstanceUID"])
                print(f"[{n}/{total}] FAIL {s['PatientID']} {s['Modality']}: {e}", flush=True)
    print(f"DONE. failed: {len(failed)}", flush=True)
    if failed:
        open(os.path.join(OUT, "failed_series.txt"), "w").write("\n".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
