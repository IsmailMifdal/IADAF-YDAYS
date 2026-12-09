#!/usr/bin/env python3
"""Merge a PEFT LoRA into a Hugging Face safetensors checkpoint, one tensor at a time.

Loading a 14B model to call ``merge_and_unload`` needs ~28 GB of RAM in BF16
(more than WSL has by default). A LoRA merge is only ``W += (B @ A) * alpha/r``
for each targeted weight, so this script streams the base shards, adds the
delta (computed in float32) where an adapter pair exists, and writes new
shards: peak memory is one weight matrix.

    python ml/serving/merge_lora_streaming.py \
        --base ml/artifacts/base_models/Ministral-3-14B-Instruct-2512-BF16-text \
        --adapter ml/artifacts/lora_v5b \
        --out ml/artifacts/merged_v5b_stage3b

Supports plain LoRA (no DoRA, no rsLoRA, no fan_in_fan_out, no
modules_to_save): anything else is refused rather than merged wrongly.
The chat template of the adapter (the one used in training) is kept.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import torch
from safetensors import safe_open
from safetensors.torch import save_file

SHARD_BYTES = 4_000_000_000
COPY_FILES = (
    "config.json",
    "generation_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "tekken.json",
    "chat_template.jinja",
    "SYSTEM_PROMPT.txt",
)


def load_adapter(adapter: Path) -> tuple[dict[str, tuple[torch.Tensor, torch.Tensor]], float, dict]:
    cfg = json.loads((adapter / "adapter_config.json").read_text(encoding="utf-8"))
    unsupported = {
        k: cfg.get(k)
        for k in ("use_dora", "use_rslora", "fan_in_fan_out", "modules_to_save")
        if cfg.get(k)
    }
    if unsupported or cfg.get("peft_type", "LORA") != "LORA":
        raise SystemExit(f"Unsupported adapter options for a streaming merge: {unsupported or cfg.get('peft_type')}")
    scale = float(cfg["lora_alpha"]) / float(cfg["r"])

    pairs: dict[str, dict[str, torch.Tensor]] = {}
    with safe_open(str(adapter / "adapter_model.safetensors"), framework="pt") as f:
        for key in f.keys():
            # base_model.model.<module path>.lora_A.weight → <module path>.weight
            if ".lora_A." in key:
                part = "A"
            elif ".lora_B." in key:
                part = "B"
            else:
                raise SystemExit(f"Unexpected adapter tensor: {key}")
            module = key.split(".lora_")[0].removeprefix("base_model.model.")
            pairs.setdefault(f"{module}.weight", {})[part] = f.get_tensor(key)
    incomplete = [k for k, v in pairs.items() if set(v) != {"A", "B"}]
    if incomplete:
        raise SystemExit(f"Adapter pairs missing A or B: {incomplete[:5]}")
    return {k: (v["A"], v["B"]) for k, v in pairs.items()}, scale, cfg


def base_shards(base: Path) -> list[Path]:
    index = base / "model.safetensors.index.json"
    if index.is_file():
        names = sorted(set(json.loads(index.read_text(encoding="utf-8"))["weight_map"].values()))
        return [base / n for n in names]
    single = base / "model.safetensors"
    if single.is_file():
        return [single]
    raise SystemExit(f"No safetensors weights in {base}")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--adapter", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()

    if args.out.exists() and any(args.out.iterdir()):
        raise SystemExit(f"{args.out} is not empty: remove it or choose another --out")
    args.out.mkdir(parents=True, exist_ok=True)

    lora, scale, adapter_cfg = load_adapter(args.adapter)
    print(f"adapter: {len(lora)} weights, scale={scale}", flush=True)

    merged_keys: set[str] = set()
    weight_map: dict[str, str] = {}
    shard: dict[str, torch.Tensor] = {}
    shard_bytes = 0
    shard_files: list[str] = []

    def flush() -> None:
        nonlocal shard, shard_bytes
        if not shard:
            return
        name = f"model-{len(shard_files) + 1:05d}.safetensors"
        save_file(shard, str(args.out / name), metadata={"format": "pt"})
        for k in shard:
            weight_map[k] = name
        shard_files.append(name)
        print(f"  wrote {name} ({shard_bytes / 1e9:.1f} GB)", flush=True)
        shard, shard_bytes = {}, 0

    for path in base_shards(args.base):
        print(f"base shard {path.name}", flush=True)
        with safe_open(str(path), framework="pt") as f:
            for key in f.keys():
                tensor = f.get_tensor(key)
                if key in lora:
                    a, b = lora[key]
                    if (b.shape[0], a.shape[1]) != tuple(tensor.shape):
                        raise SystemExit(f"Shape mismatch on {key}: base {tuple(tensor.shape)} vs LoRA {(b.shape[0], a.shape[1])}")
                    delta = (b.float() @ a.float()) * scale
                    tensor = (tensor.float() + delta).to(tensor.dtype)
                    merged_keys.add(key)
                size = tensor.numel() * tensor.element_size()
                if shard and shard_bytes + size > SHARD_BYTES:
                    flush()
                shard[key] = tensor.contiguous()
                shard_bytes += size
    flush()

    missing = sorted(set(lora) - merged_keys)
    if missing:
        raise SystemExit(f"{len(missing)} adapter weights have no base tensor, e.g. {missing[:3]}")

    # Remap shard names to the HF "-of-N" convention.
    total = len(shard_files)
    renames = {old: f"model-{i:05d}-of-{total:05d}.safetensors" for i, old in enumerate(shard_files, 1)}
    for old, new in renames.items():
        (args.out / old).rename(args.out / new)
    weight_map = {k: renames[v] for k, v in weight_map.items()}
    (args.out / "model.safetensors.index.json").write_text(
        json.dumps({"metadata": {}, "weight_map": dict(sorted(weight_map.items()))}, indent=2),
        encoding="utf-8",
    )

    for name in COPY_FILES:
        # Training files win: the adapter's chat template is the one the model learnt.
        src = args.adapter / name if (args.adapter / name).is_file() else args.base / name
        if src.is_file():
            shutil.copy2(src, args.out / name)

    (args.out / "iadaf_merge.json").write_text(
        json.dumps(
            {
                "base": str(args.base),
                "adapter": str(args.adapter),
                "adapter_base_model": adapter_cfg.get("base_model_name_or_path"),
                "merged_weights": len(merged_keys),
                "scale": scale,
                "method": "streaming W += (B @ A) * alpha / r (float32, cast back)",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"MERGE_OK {args.out} ({len(merged_keys)} weights merged, {total} shards)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
