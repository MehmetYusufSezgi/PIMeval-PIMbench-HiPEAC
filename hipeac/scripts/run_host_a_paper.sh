#!/usr/bin/env bash
# =============================================================================
# run_host_a_paper.sh
#
# Runs the PIMbench benchmarks of the TACO 2026 paper ("Characterizing Digital
# DRAM PIM through Modeling and Benchmarking") at the paper's input sizes
# (Table 1), on 10-rank configurations of four memories (DDR4, LPDDR4, GDDR5,
# HBM2) and three PIM architectures (bit-serial, Fulcrum, bank-level), and
# collects the simulator statistics into summary.csv.
#
# Usage:
#   bash hipeac/scripts/run_host_a_paper.sh <PIMeval-PIMbench dir> <output dir>
#
#
# Output:
#   <out>/cfg/                           10-rank configs (derived from the taco Rank8 configs)
#   <out>/<benchmark>/<arch>.log         DDR4
#   <out>/<benchmark>/<MEM>_<arch>.log   LPDDR4, GDDR5, HBM2
#   <out>/summary.csv                    one row per run
#   <out>/run_info.txt                   machine and parameters
#
# Not run: vec-add, prefix-sum, linear-regression, aes, brightness, kmeans and
# filter-by-key do not fit in 15 GB of RAM at paper size; triangle-count has a
# host buffer-size bug; BFS, PageRank and ResNet are not in the
# public repository.
# =============================================================================
set -uo pipefail

if [[ $# -ne 2 ]]; then echo "usage: $0 <PIMeval-PIMbench dir> <output dir>"; exit 1; fi
REPO="$(cd "$1" && pwd)" || exit 1
mkdir -p "$2/cfg" "$2/data"; OUT="$(cd "$2" && pwd)"
CFG="$OUT/cfg"
BMP="$OUT/data/image_21600x21600.bmp"

MEMS=(DDR4 LPDDR4 GDDR5 HBM2)
ARCHS=(BitSerial Fulcrum Bank)
declare -A INI=(
  [DDR4]=configs/taco/DDR4_8Gb_x16_3200.ini
  [LPDDR4]=configs/lpddr/LPDDR4_8Gb_x16_2400.ini
  [GDDR5]=configs/gddr/GDDR5_8Gb_x32.ini
  [HBM2]=configs/taco/HBM2_8Gb_x128.ini
)
# These run with PIMEVAL_ANALYSIS_MODE=1, which skips the functional PIM
# computation (too slow at paper size for these benchmarks)
ANALYSIS=",gemm,vgg13,vgg16,vgg19,random-forest,"

log() { echo "[$(date +%H:%M:%S)] $*"; }
# File names: DDR4 runs are <arch>, the other memories <MEM>_<arch>
tag_of() { if [[ "$1" == DDR4 ]]; then echo "$2"; else echo "${1}_$2"; fi; }

# ------------------------------------------------------------- energy model
# Label written to every log: which of the two energy fixes the PIMeval source
# contains (both are upstream since commit 0b647fa, PR #324).
#   fix1: LPDDR/GDDR getPjActivate uses tRAS instead of tRP
#   fix2: activate/precharge energy is multiplied by tCK
SRC="$REPO/libpimeval/src"
fix1=1; fix2=1
grep -qF '(m_IDD0 * m_tRP) - (m_IDD3N * m_tRAS)' "$SRC/pimParamsLPDDRDram.h" "$SRC/pimParamsGDDRDram.h" && fix1=0
grep -qE 'getPjActPre\(\) const override \{[^}]*m_tCK' "$SRC/pimParamsDDRDram.h" || fix2=0
case "$fix1$fix2" in 00) EM=original ;; 10) EM=fix1 ;; 11) EM=fix1+fix2 ;; 01) EM=fix2-only ;; esac

# ---------------------------------------------------------- 10-rank configs
# The repo has Rank1/4/8/16 configs; the paper uses 10 ranks. LPDDR4 and GDDR5
# reuse the DDR4 geometry with their own .ini. HBM2 uses the taco HBM configs
# (the bank-level one has 2048 rows per subarray).
for mem in "${MEMS[@]}"; do
  cp "$REPO/${INI[$mem]}" "$CFG/"
  prefix=""; [[ "$mem" == HBM2 ]] && prefix=HBM
  for arch in "${ARCHS[@]}"; do
    sed -e 's/^num_ranks *= *8/num_ranks = 10/' \
        -e "s/^memory_config_file *=.*/memory_config_file = $(basename "${INI[$mem]}")/" \
        "$REPO/configs/taco/PIMeval_${prefix}${arch}_Rank8.cfg" \
        > "$CFG/PIMeval_$(tag_of "$mem" "$arch")_Rank10.cfg"
  done
done

# --------------------------------------------------------------- input image
# Histogram and downsampling: Table 1 gives 1.4x10^9 (24-bit .bmp), read as
# bytes, so a random 21600 x 21600 x 3 BMP.
if [[ ! -f "$BMP" ]]; then
  log "Generating $BMP"
  python3 -I - "$BMP" 21600 21600 <<'PY'
import os, struct, sys
path, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
row = w * 3
pad = (4 - row % 4) % 4
img = (row + pad) * h
with open(path, "wb") as f:
    f.write(b"BM" + struct.pack("<IHHI", 54 + img, 0, 0, 54))
    f.write(struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, img, 2835, 2835, 0, 0))
    for _ in range(h):
        f.write(os.urandom(row) + b"\0" * pad)
PY
fi

# ---------------------------------------------------------------- benchmarks
# name (= directory) | executable | arguments (Table 1 sizes) | note
BENCHES=(
  "axpy|axpy.out|-l 263435456|"
  "gemv|gemv.out|-r 4096 -d 4096|'1K' in the paper's Table 1 is ambiguous; 4096x4096 used"
  "gemm|gemm.out|-r 16384 -d 4096 -z 16384|"
  "radix-sort|radix-sort.out|-n 134217728|"
  "histogram|hist.out|-i $BMP|"
  "image-downsampling|image-downsampling.out|-i $BMP|"
  "knn|knn.out|-n 6710886 -d 2|number of test points not given in the paper; repo default (20)"
  "random-forest|rf.out|-n 2000|2k trees; depth/size left at repo defaults"
  "vgg13|vgg13.out||single image; the paper uses a batch of 64"
  "vgg16|vgg16.out||single image; the paper uses a batch of 64"
  "vgg19|vgg19.out||single image; the paper uses a batch of 64"
)

{
  echo "Date:    $(LC_ALL=C date)"
  echo "Machine: $(uname -srm), $(nproc) cores, $(LC_ALL=C free -g | awk '/Mem:/{print $2}') GB RAM"
  echo "Repo revision: $(git -C "$REPO" rev-parse HEAD 2>/dev/null || echo 'unknown')"
  echo "Scale:   1/1   Architectures: BitSerial,Fulcrum,Bank   Memories: DDR4,LPDDR4,GDDR5,HBM2"
  echo "Analysis mode: gemm,vgg13,vgg16,vgg19,random-forest"
  echo "Energy model: $EM  (fix1: LPDDR/GDDR tRAS, fix2: act/pre × tCK)"
  echo "Config:  10 ranks × 128 banks × 16 subarrays × 4096×8192 (derived from the Rank8 configs)"
  for mem in "${MEMS[@]}"; do
    extra=""; [[ "$mem" == HBM2 ]] && extra="  (taco HBM configs; bank-level: 2048 rows/subarray)"
    echo "  $mem: ${INI[$mem]}$extra"
  done
  echo "Note:    DDR4/LPDDR4/GDDR5 rank bandwidth is hard-coded as 25.6 GB/s (HBM2: 285);"
  echo "         copy times are therefore identical for the first three by construction."
  echo "Missing: BFS, PageRank, ResNet (not in the public repo)"
} > "$OUT/run_info.txt"
cat "$OUT/run_info.txt"; echo

# ----------------------------------------------------------------------- run
TIMECMD=""; [[ -x /usr/bin/time ]] && TIMECMD="/usr/bin/time -v"   # GNU time, for peak RAM

for entry in "${BENCHES[@]}"; do
  IFS='|' read -r name exe args note <<< "$entry"
  mkdir -p "$OUT/$name"
  for mem in "${MEMS[@]}"; do
  for arch in "${ARCHS[@]}"; do
    tag="$(tag_of "$mem" "$arch")"
    logf="$OUT/$name/$tag.log"
    if grep -q '^# EXIT: 0 ' "$logf" 2>/dev/null; then log "DONE    $name / $mem / $arch"; continue; fi
    cmd=("$REPO/PIMbench/$name/PIM/$exe" $args -c "$CFG/PIMeval_${tag}_Rank10.cfg")
    amode=0; [[ "$ANALYSIS" == *",$name,"* ]] && amode=1
    log "RUNNING $name / $mem / $arch: ${cmd[*]}"
    start=$(date +%s)
    # Run in the benchmark's own directory (some read files by relative path)
    ( cd "$REPO/PIMbench/$name/PIM" && export PIMEVAL_ANALYSIS_MODE=$amode && \
      { echo "# CMD: ${cmd[*]}"; echo "# MEM: $mem"; echo "# ENERGY_MODEL: $EM"; echo "# SCALE: 1"; \
        echo "# ANALYSIS_MODE: $amode"; echo "# NOTE: $note"; $TIMECMD "${cmd[@]}"; } ) > "$logf" 2>&1
    rc=$?
    # Even with exit 0, a run fails if the log has an error or no PIM statistics
    if (( rc == 0 )) && { grep -qE "bad_alloc|Abort|Error:" "$logf" || ! grep -q "PIM Command Stats" "$logf"; }; then
      rc=99
    fi
    echo "# EXIT: $rc  WALL_S: $(( $(date +%s) - start ))" >> "$logf"
    if (( rc == 0 )); then log "  finished"; else log "  FAILED (exit $rc) -> $logf"; fi
  done
  done
done

# ------------------------------------------------------------------- summary
python3 -I - "$OUT" <<'PY'
import csv, glob, os, re, sys
out = sys.argv[1]
num = r"([0-9.]+)"
rows = []
for logf in sorted(glob.glob(os.path.join(out, "*", "*.log"))):
    bench = os.path.basename(os.path.dirname(logf))
    tag = os.path.basename(logf)[:-4]
    mem, arch = tag.split("_", 1) if "_" in tag else ("DDR4", tag)
    txt = open(logf, errors="replace").read()
    r = {"benchmark": bench, "memory": mem, "arch": arch}
    m = re.search(r"# ENERGY_MODEL: (\S+)", txt)
    r["energy_model"] = m.group(1) if m else "original?"
    m = re.search(r"# EXIT: (\d+)\s+WALL_S: (\d+)", txt)
    r["exit"], r["wall_s"] = (m.group(1), m.group(2)) if m else ("", "")
    m = re.search(r"Data Copy Stats:.*?TOTAL -+ :\s+\d+ bytes\s+" + num + r" ms Estimated Runtime\s+" + num + r" mj", txt, re.S)
    r["copy_ms"], r["copy_mJ"] = (m.group(1), m.group(2)) if m else ("", "")
    # TOTAL line: CNT, Runtime(ms), Energy(mJ), GOPS/W, %R, %W, %L
    # (the simulator's TOTAL %R/%W/%L is an average weighted by command count)
    m = re.search(r"PIM Command Stats:.*?TOTAL -+ :\s+(\d+)\s+" + num + r"\s+" + num
                  + r"(?:[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+))?", txt, re.S)
    (r["kernel_cmds"], r["kernel_ms"], r["kernel_mJ"], r["gops_per_w"],
     r["pct_read"], r["pct_write"], r["pct_logic"]) = (
        tuple(g or "" for g in m.groups()) if m else ("",) * 7)
    m = re.search(r"# SCALE: (\d+)", txt)
    r["scale"] = m.group(1) if m else ""
    host = [float(x) for x in re.findall(r"Host[^\n:]*time[^\n:]*:\s*" + num + r" ms", txt)]
    r["host_ms"] = f"{sum(host):.3f}" if host else ""
    m = re.search(r"Maximum resident set size \(kbytes\): (\d+)", txt)
    r["peak_rss_GB"] = f"{int(m.group(1))/1048576:.2f}" if m else ""
    m = re.search(r"# NOTE: (.*)", txt)
    r["note"] = m.group(1).strip() if m else ""
    m = re.search(r"# ANALYSIS_MODE: (\d)", txt)
    r["analysis"] = m.group(1) if m else ""
    rows.append(r)
cols = ["benchmark","memory","arch","energy_model","scale","exit","wall_s","copy_ms","copy_mJ",
        "kernel_cmds","kernel_ms","kernel_mJ","gops_per_w","pct_read","pct_write","pct_logic",
        "host_ms","peak_rss_GB","analysis","note"]
with open(os.path.join(out, "summary.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
print(f"Summary: {os.path.join(out, 'summary.csv')} ({len(rows)} rows)")
PY
