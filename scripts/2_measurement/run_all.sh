#!/bin/bash
# Full run with N parallel workers (GPU mostly idle; bottleneck is CPU resampling).
# Resumable: existing segmentations are reused. Each worker: Lung1 -> Radiogenomics -> Lung3.
N=${N:-2}
DATASETS=${DATASETS:-"lung1 radiogenomics lung3"}
# expandable_segments removed: unsupported by NVIDIA driver 470, caused "CUDA driver error: invalid argument" on every patient after the first failure
L=/mnt/data2/projects/host_biomarkers/logs
rm -f $L/full_status.txt
for k in $(seq 0 $((N-1))); do
  (
    for d in $DATASETS; do
      /mnt/data2/code/host_biomarkers/run.sh --dataset $d --shard $k/$N 2>&1 \
        | grep -E --line-buffered "^(OK|ERR|DONE)|Error|Traceback|^  File" >> $L/full_${d}_w$k.log
    done
  ) &
done
wait
# retry pass (single worker) for anything that failed, e.g. GPU out-of-memory
for d in $DATASETS; do
  /mnt/data2/code/host_biomarkers/run.sh --dataset $d 2>&1 \
    | grep -E --line-buffered "^(OK|ERR|DONE)|Error" >> $L/full_${d}_retry.log
done
echo ALL_FINISHED > $L/full_status.txt
