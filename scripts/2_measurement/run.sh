#!/bin/bash
# Wrapper: keeps TotalSegmentator weights + config on data2 (root disk is nearly full)
export TOTALSEG_HOME_DIR=/mnt/data2/code/totalseg_weights
export PYTHONNOUSERSITE=1
cd /mnt/data2/code/host_biomarkers
exec /mnt/data2/code/envs/totalseg/bin/python -I extract.py "$@"
