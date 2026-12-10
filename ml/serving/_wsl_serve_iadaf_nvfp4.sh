#!/usr/bin/env bash
# Serve IADAF fine-tune NVFP4 (ModelOpt PTQ) with TRT-LLM scale profile.
#
# Security: trtllm-serve has no authentication. It listens on 127.0.0.1
# (reachable from Windows through WSL localhost forwarding); never set
# TRTLLM_HOST=0.0.0.0 unless a firewall or an authenticating proxy is in front.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
# shellcheck disable=SC1091
source "$SCRIPT_DIR/_wsl_trtllm_env.sh"

MODEL="${TRTLLM_MODEL:-$ROOT/ml/artifacts/iadaf_ministral3_14b_v5b_nvfp4_awq}"
PORT="${TRTLLM_PORT:-8000}"
HOST="${TRTLLM_HOST:-127.0.0.1}"
LOG="${TRTLLM_LOG:-$HOME/trtllm-serve-iadaf-nvfp4.log}"
CFG=/tmp/qwen3_iadaf_nvfp4_scale.yml

if [[ ! -f "$MODEL/hf_quant_config.json" && ! -f "$MODEL/config.json" ]]; then
  echo "Missing quantized model: $MODEL" >&2
  exit 1
fi

MAX_BATCH="${TRTLLM_MAX_BATCH:-4096}"
# 8192: RAG prompt (~4.5k chars of context + rules) plus OPENAI_MAX_TOKENS=1000.
# The former 512 truncated every grounded answer. The capacity benches in
# artifacts/results (measured at 512) must be re-run at this length.
MAX_SEQ="${TRTLLM_MAX_SEQ:-8192}"
MAX_NUM_TOKENS="${TRTLLM_MAX_NUM_TOKENS:-16384}"
# Name served on /v1/models (OPENAI_MODEL in ai-service): the folder name.
SERVED_NAME="$(basename "$MODEL")"

# CUDA graphs only up to MAX_BATCH: capturing 2048/4096 for a 14B model costs
# memory the KV cache needs (TRTLLM_MAX_BATCH=256 for Ministral 14B on 16 GB).
GRAPH_SIZES=""
for b in 1 2 4 8 16 32 64 128 256 512 1024 2048 4096; do
  (( b <= MAX_BATCH )) && GRAPH_SIZES="${GRAPH_SIZES:+$GRAPH_SIZES, }$b"
done

# Throughput knobs (measured in PLAN_AMELIORATION_V5B.md):
#   TRTLLM_KV_DTYPE=fp8   (default) KV cache in FP8: twice the tokens in the same memory
#                         (supported with NVFP4 weights on sm_120). auto = BF16.
#   TRTLLM_CHUNKED_PREFILL=1  a 6k-token RAG prefill no longer stalls the
#                         decode of the other users.
#   TRTLLM_SPEC=sa        Suffix Automaton speculative decoding (no draft
#                         model), only while at most TRTLLM_SPEC_MAX_CONC
#                         requests run: it pays at low load only.
KV_DTYPE="${TRTLLM_KV_DTYPE:-fp8}"
KV_FRACTION="${TRTLLM_KV_FRACTION:-0.85}"
CHUNKED="${TRTLLM_CHUNKED_PREFILL:-0}"
SPEC="${TRTLLM_SPEC:-none}"
SPEC_DRAFT="${TRTLLM_SPEC_DRAFT_LEN:-4}"
SPEC_MAX_CONC="${TRTLLM_SPEC_MAX_CONC:-8}"

{
  # SA on FLASHINFER has no KV-length correction: overlap must be off.
  if [[ "$SPEC" == "sa" ]]; then echo "disable_overlap_scheduler: true"; else echo "disable_overlap_scheduler: false"; fi
  echo "attn_backend: FLASHINFER"
  echo "cuda_graph_config:"
  echo "  enable_padding: true"
  echo "  batch_sizes: [$GRAPH_SIZES]"
  echo "kv_cache_config:"
  echo "  free_gpu_memory_fraction: $KV_FRACTION"
  echo "  dtype: $KV_DTYPE"
  if [[ "$CHUNKED" == "1" ]]; then echo "enable_chunked_prefill: true"; fi
  if [[ "$SPEC" == "sa" ]]; then
    echo "speculative_config:"
    echo "  decoding_type: SA"
    echo "  max_draft_len: $SPEC_DRAFT"
    echo "  max_concurrency: $SPEC_MAX_CONC"
  fi
} > "$CFG"

if [[ -f /tmp/trtllm.pid ]]; then kill -9 "$(cat /tmp/trtllm.pid)" 2>/dev/null || true; fi
pkill -9 -f trtllm-serve 2>/dev/null || true
pkill -9 -f 'mpi4py.futures.server' 2>/dev/null || true
sleep 3

echo "Starting IADAF NVFP4: $MODEL ($SERVED_NAME) max_batch=$MAX_BATCH max_seq=$MAX_SEQ kv=$KV_DTYPE chunked=$CHUNKED spec=$SPEC graphs=[$GRAPH_SIZES]"
# Less fragmentation under bursty long prompts (OOM at 370 MiB otherwise).
export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
nohup trtllm-serve serve "$MODEL" --host "$HOST" --port "$PORT" --trust_remote_code \
  --config "$CFG" \
  --max_batch_size "$MAX_BATCH" --max_num_tokens "$MAX_NUM_TOKENS" --max_seq_len "$MAX_SEQ" \
  --kv_cache_free_gpu_memory_fraction "$KV_FRACTION" \
  >"$LOG" 2>&1 &
echo $! >/tmp/trtllm.pid

for i in $(seq 1 240); do
  if curl -sf "http://127.0.0.1:${PORT}/v1/models" >/dev/null 2>&1; then
    echo "IADAF_NVFP4_READY http://127.0.0.1:${PORT}/v1"
    curl -s "http://127.0.0.1:${PORT}/v1/models" | head -c 400; echo
    exit 0
  fi
  if ! kill -0 "$(cat /tmp/trtllm.pid)" 2>/dev/null; then
    echo "server died"; tail -80 "$LOG"; exit 1
  fi
  (( i % 6 == 0 )) && { echo "waiting $i…"; tail -5 "$LOG" || true; }
  sleep 5
done
echo timeout; tail -100 "$LOG"; exit 1
