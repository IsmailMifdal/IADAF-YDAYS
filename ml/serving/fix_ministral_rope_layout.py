#!/usr/bin/env python3
"""Write a copy of an HF Ministral 3 checkpoint with q/k permuted to HF layout.

Mistral's consolidated.safetensors stores wq/wk for interleaved (GPT-J) RoPE.
transformers' Ministral3 applies rotate_half (NeoX) RoPE and expects the
q/k rows permuted, as Mistral's official HF conversion does. The text-only
export (artifacts/base_models/export_ministral_text.py) renamed wq -> q_proj
without that permutation, so the model ran under transformers with a
scrambled RoPE.

  python ml/serving/fix_ministral_rope_layout.py SRC_DIR DST_DIR [--inverse]

Streams tensors (one shard of <= 4 GB in memory at a time) and copies the
other files. --inverse undoes the permutation.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

SHARD_BYTES = 4 * 1024**3


def permute(w, n_heads: int, inverse: bool = False):
    """Interleaved -> NeoX row order (convert_mistral_weights_to_hf)."""
    rows, cols = w.shape
    if inverse:
        return w.view(n_heads, 2, rows // n_heads // 2, cols).transpose(1, 2).reshape(rows, cols)
    return w.view(n_heads, rows // n_heads // 2, 2, cols).transpose(1, 2).reshape(rows, cols)


def main() -> int:
    from safetensors import safe_open
    from safetensors.torch import save_file

    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--inverse", action="store_true")
    a = ap.parse_args()

    cfg = json.loads((a.src / "config.json").read_text(encoding="utf-8"))
    n_q, n_kv = cfg["num_attention_heads"], cfg["num_key_value_heads"]
    a.dst.mkdir(parents=True, exist_ok=True)

    files = sorted(a.src.glob("*.safetensors"))
    shard: dict = {}
    size = 0
    index: dict[str, str] = {}
    n_shard = 0
    done = 0

    def flush() -> None:
        nonlocal shard, size, n_shard
        if not shard:
            return
        n_shard += 1
        name = f"model-{n_shard:05d}.safetensors"
        save_file(shard, str(a.dst / name), metadata={"format": "pt"})
        for k in shard:
            index[k] = name
        print(f"wrote {name} ({size / 1024**3:.1f} GB)", flush=True)
        shard, size = {}, 0

    for f in files:
        with safe_open(str(f), framework="pt") as sf:
            for key in sf.keys():
                t = sf.get_tensor(key)
                if key.endswith("self_attn.q_proj.weight"):
                    t = permute(t, n_q, a.inverse).contiguous()
                    done += 1
                elif key.endswith("self_attn.k_proj.weight"):
                    t = permute(t, n_kv, a.inverse).contiguous()
                    done += 1
                shard[key] = t
                size += t.numel() * t.element_size()
                if size >= SHARD_BYTES:
                    flush()
    flush()
    # Rename to the usual -of- pattern.
    total = n_shard
    final: dict[str, str] = {}
    for i in range(1, total + 1):
        old = a.dst / f"model-{i:05d}.safetensors"
        new = a.dst / f"model-{i:05d}-of-{total:05d}.safetensors"
        old.replace(new)
    for k, v in index.items():
        i = int(v.split("-")[1].split(".")[0])
        final[k] = f"model-{i:05d}-of-{total:05d}.safetensors"
    (a.dst / "model.safetensors.index.json").write_text(
        json.dumps({"metadata": {}, "weight_map": final}, indent=1), encoding="utf-8"
    )
    for p in a.src.iterdir():
        if p.is_file() and not p.name.endswith(".safetensors") and p.name != "model.safetensors.index.json":
            shutil.copy2(p, a.dst / p.name)
    (a.dst / "iadaf_rope_fix.json").write_text(
        json.dumps({"source": str(a.src), "permuted_qk_tensors": done, "inverse": a.inverse}, indent=1),
        encoding="utf-8",
    )
    print(f"ROPE_FIX_OK permuted {done} q/k tensors -> {a.dst}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
