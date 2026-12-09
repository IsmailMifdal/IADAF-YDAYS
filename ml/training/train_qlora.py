#!/usr/bin/env python3
"""QLoRA fine-tune for IADAF chat (v2: Qwen3-8B on RTX 5080 16 GB).

Config: ml/configs/model.yaml (v1 snapshot: model_v1.yaml).
Prefers Unsloth when installed; falls back to transformers+peft+trl.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Anaconda + torch: duplicate OpenMP runtimes abort the process otherwise
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datasets"))
from gold_guard import filter_rows  # noqa: E402 — after the path setup

DEFAULT_CONFIG = ROOT / "configs" / "model.yaml"
DEFAULT_DATA = ROOT / "datasets" / "processed" / "instruct_train.jsonl"
DEFAULT_OUT = ROOT / "artifacts" / "lora"


def load_config(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    # Resolve local base_model paths relative to repo root (ml/) or CWD.
    base = cfg.get("base_model")
    if isinstance(base, str) and not base.startswith(("http://", "https://")):
        candidates = [
            Path(base),
            ROOT.parent / base,  # repo root / ml/artifacts/...
            ROOT / base,  # ml/ / ml/artifacts/... (if path omits ml/)
            Path.cwd() / base,
        ]
        # Strip optional leading "ml/"
        if base.replace("\\", "/").startswith("ml/"):
            candidates.append(ROOT.parent / base)
            candidates.append(ROOT / base[3:].lstrip("/\\"))
        for c in candidates:
            if c.is_dir() or c.is_file():
                cfg["base_model"] = str(c.resolve())
                break
    # resume_adapter: same "ml/..." convention, whatever the working directory.
    resume = (cfg.get("resume_adapter") or "").strip()
    if resume and not Path(resume).is_dir():
        rel = resume.replace("\\", "/")
        rel = rel[3:] if rel.startswith("ml/") else rel
        if (ROOT / rel).is_dir():
            cfg["resume_adapter"] = str((ROOT / rel).resolve())
    return cfg


def load_jsonl_messages(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    if not rows:
        raise SystemExit(f"Empty dataset: {path}. Run datasets/build_instruct.py first.")
    # Evaluation questions never reach training (datasets/gold_guard.py).
    if os.environ.get("IADAF_ALLOW_GOLD_OVERLAP") != "1":
        rows, dropped = filter_rows(rows)
        print(f"gold_guard: {dropped} example(s) repeating an eval/gold question dropped")
        if not rows:
            raise SystemExit(f"Nothing left to train on in {path} once gold questions are removed.")
    return rows


def format_chat(tokenizer, messages: list[dict]) -> str:
    if hasattr(tokenizer, "apply_chat_template"):
        return tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=False
        )
    # Fallback plain concat
    parts = []
    for m in messages:
        parts.append(f"{m['role'].upper()}: {m['content']}")
    return "\n".join(parts)


def build_sft_config(SFTConfig, *, out_dir: Path, max_seq: int, n_examples: int, t: dict):
    """Build SFTConfig compatible with TRL 0.x and 1.x (field names drift a lot)."""
    import inspect
    import math

    params = set(inspect.signature(SFTConfig.__init__).parameters)
    batch = int(t["per_device_train_batch_size"])
    accum = int(t["gradient_accumulation_steps"])
    epochs = float(t["epochs"])
    steps_per_epoch = max(1, math.ceil(n_examples / max(batch * accum, 1)))
    total_steps = max(1, int(steps_per_epoch * epochs))
    warmup_ratio = float(t.get("warmup_ratio", 0.03))
    warmup_steps = max(1, int(total_steps * warmup_ratio))

    import torch

    want_bf16 = bool(t.get("bf16", True)) and torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    want_fp16 = (not want_bf16) and torch.cuda.is_available()
    raw = {
        "output_dir": str(out_dir),
        "num_train_epochs": epochs,
        "per_device_train_batch_size": batch,
        "gradient_accumulation_steps": accum,
        "learning_rate": float(t["learning_rate"]),
        "weight_decay": float(t.get("weight_decay", 0.01)),
        "logging_steps": int(t.get("logging_steps", 10)),
        "save_steps": int(t.get("save_steps", 200)),
        # Keep only N latest intermediate ckpts (~350 Mo each) — final adapter always saved.
        "save_total_limit": int(t.get("save_total_limit", 2)),
        "seed": int(t.get("seed", 42)),
        "bf16": want_bf16,
        "fp16": want_fp16,
        "optim": str(t.get("optim", "paged_adamw_8bit")),
        "dataset_text_field": "text",
        "packing": False,
        "report_to": "none",
        "max_seq_length": max_seq,
        "max_length": max_seq,
        "warmup_ratio": warmup_ratio,
        "warmup_steps": warmup_steps,
        # Windows + VRAM edge: less host pin pressure during 14B QLoRA
        "dataloader_pin_memory": False,
        "dataloader_num_workers": 0,
    }
    # Optional cap for smoke / curriculum runs
    max_steps_env = os.environ.get("IADAF_MAX_STEPS", "").strip()
    if max_steps_env.isdigit() and int(max_steps_env) > 0:
        raw["max_steps"] = int(max_steps_env)
        raw.pop("num_train_epochs", None)
        print(
            f"WARNING: IADAF_MAX_STEPS={max_steps_env} → training capped "
            f"(expected full run ≈ {total_steps} steps)",
            flush=True,
        )
    else:
        print(
            f"Training plan: {n_examples} examples → ≈ {total_steps} steps "
            f"(epochs={epochs}, batch={batch}, accum={accum})",
            flush=True,
        )
    filtered = {k: v for k, v in raw.items() if k in params}
    # Prefer one length field only
    if "max_seq_length" in filtered and "max_length" in filtered:
        del filtered["max_seq_length"]
    if "warmup_ratio" in filtered and "warmup_steps" in filtered:
        # TRL 1.16: warmup_ratio removed → keep steps only
        del filtered["warmup_ratio"]
    return SFTConfig(**filtered)


def tokenize_assistant_only(tokenizer, rows: list[dict], max_seq: int):
    """input_ids / labels where only the last assistant turn is learnt.

    Training on the whole chat text (the default SFT path) also teaches the
    model to reproduce the system prompt and the RAG context. Here prompt
    tokens get label -100; the boundary is found by character offsets, so it
    does not depend on how the template tokenises at the junction.
    """
    from datasets import Dataset

    ids_all, labels_all = [], []
    skipped = {"no_assistant": 0, "template_prefix": 0, "prompt_too_long": 0}
    for r in rows:
        msgs = r["messages"]
        last = max((i for i, m in enumerate(msgs) if m["role"] == "assistant"), default=-1)
        if last < 1:
            skipped["no_assistant"] += 1
            continue
        prompt = tokenizer.apply_chat_template(msgs[:last], tokenize=False, add_generation_prompt=True)
        full = tokenizer.apply_chat_template(msgs[: last + 1], tokenize=False, add_generation_prompt=False)
        if not full.startswith(prompt):
            skipped["template_prefix"] += 1
            continue
        enc = tokenizer(
            full, add_special_tokens=False, return_offsets_mapping=True, truncation=True, max_length=max_seq
        )
        labels = [
            -100 if start < len(prompt) else tok
            for tok, (start, _end) in zip(enc["input_ids"], enc["offset_mapping"])
        ]
        if all(x == -100 for x in labels):
            skipped["prompt_too_long"] += 1
            continue
        ids_all.append(enc["input_ids"])
        labels_all.append(labels)
    print(f"assistant-only loss: {len(ids_all)} examples kept, skipped {skipped}", flush=True)
    if not ids_all:
        raise SystemExit("assistant-only loss: no usable example (check the chat template)")
    return Dataset.from_dict(
        {"input_ids": ids_all, "attention_mask": [[1] * len(x) for x in ids_all], "labels": labels_all}
    )


def make_masked_trainer(*, model, tokenizer, train_dataset, out_dir: Path, max_seq: int, t: dict):
    """Plain transformers Trainer on pre-tokenised, label-masked examples
    (independent of TRL's completion-only options, which changed across
    versions)."""
    from transformers import DataCollatorForSeq2Seq, Trainer, TrainingArguments

    args = build_sft_config(TrainingArguments, out_dir=out_dir, max_seq=max_seq, n_examples=len(train_dataset), t=t)
    args.remove_unused_columns = False
    collator = DataCollatorForSeq2Seq(tokenizer, padding=True, label_pad_token_id=-100, pad_to_multiple_of=8)
    return Trainer(model=model, args=args, train_dataset=train_dataset, data_collator=collator)


def make_sft_trainer(SFTTrainer, *, model, tokenizer, train_dataset, args):
    import inspect

    params = set(inspect.signature(SFTTrainer.__init__).parameters)
    kwargs = {"model": model, "train_dataset": train_dataset, "args": args}
    if "processing_class" in params:
        kwargs["processing_class"] = tokenizer
    elif "tokenizer" in params:
        kwargs["tokenizer"] = tokenizer
    return SFTTrainer(**kwargs)


def train_unsloth(cfg: dict, data_path: Path, out_dir: Path) -> None:
    from unsloth import FastLanguageModel
    from datasets import Dataset
    from trl import SFTTrainer, SFTConfig

    max_seq = int(cfg["max_seq_length"])
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=cfg["base_model"],
        max_seq_length=max_seq,
        load_in_4bit=bool(cfg.get("load_in_4bit", True)),
        dtype=None,
    )
    lora = cfg["lora"]
    model = FastLanguageModel.get_peft_model(
        model,
        r=int(lora["r"]),
        lora_alpha=int(lora["alpha"]),
        lora_dropout=float(lora.get("dropout", 0.0)),
        target_modules=list(lora["target_modules"]),
        bias="none",
        use_gradient_checkpointing="unsloth",
    )

    raw = load_jsonl_messages(data_path)
    texts = [format_chat(tokenizer, r["messages"]) for r in raw]
    ds = Dataset.from_dict({"text": texts})

    t = cfg["training"]
    args = build_sft_config(
        SFTConfig, out_dir=out_dir, max_seq=max_seq, n_examples=len(texts), t=t
    )
    trainer = make_sft_trainer(
        SFTTrainer, model=model, tokenizer=tokenizer, train_dataset=ds, args=args
    )
    trainer.train()
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    tokenizer.save_pretrained(str(out_dir))
    print(f"Saved LoRA adapter -> {out_dir}")


def _require_cuda() -> "torch":  # noqa: F821 — annotated at runtime
    import torch

    if not torch.cuda.is_available():
        raise SystemExit(
            "CUDA indisponible — PyTorch CPU détecté "
            f"({torch.__version__}, cuda_built={torch.version.cuda}).\n"
            "Installe un wheel CUDA, par ex. (PowerShell) :\n"
            "  pip uninstall -y torch torchvision torchaudio\n"
            "  pip install torch torchvision torchaudio "
            "--index-url https://download.pytorch.org/whl/cu128\n"
            "Puis vérifie : python -c \"import torch; print(torch.cuda.is_available(), "
            "torch.cuda.get_device_name(0))\""
        )
    return torch


def train_transformers(cfg: dict, data_path: Path, out_dir: Path) -> None:
    torch = _require_cuda()
    from datasets import Dataset
    from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTTrainer, SFTConfig

    use_bf16 = bool(torch.cuda.is_bf16_supported())
    compute_dtype = torch.bfloat16 if use_bf16 else torch.float16
    print(f"GPU={torch.cuda.get_device_name(0)} bf16={use_bf16}")

    max_seq = int(cfg["max_seq_length"])
    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=compute_dtype,
    )
    tok_kwargs = {"trust_remote_code": True}
    # Ministral-3 tokenizers often need the Mistral regex fix on transformers≥4.x
    try:
        tokenizer = AutoTokenizer.from_pretrained(
            cfg["base_model"], fix_mistral_regex=True, **tok_kwargs
        )
    except TypeError:
        tokenizer = AutoTokenizer.from_pretrained(cfg["base_model"], **tok_kwargs)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # Single-GPU: pin to cuda:0 (device_map=auto can fragment / leave CPU leftovers).
    # SDPA + use_cache=False: lower activation VRAM with gradient checkpointing.
    from_pretrained_kwargs = {
        "quantization_config": bnb,
        "device_map": {"": 0},
        "trust_remote_code": True,
        "torch_dtype": compute_dtype,
    }
    try:
        model = AutoModelForCausalLM.from_pretrained(
            cfg["base_model"],
            attn_implementation="sdpa",
            **from_pretrained_kwargs,
        )
    except (TypeError, ValueError):
        model = AutoModelForCausalLM.from_pretrained(
            cfg["base_model"], **from_pretrained_kwargs
        )
    if hasattr(model, "config"):
        model.config.use_cache = False
    model = prepare_model_for_kbit_training(model)
    if cfg.get("gradient_checkpointing", True):
        model.gradient_checkpointing_enable()
        if hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()
    lora = cfg["lora"]
    resume = (cfg.get("resume_adapter") or "").strip()
    if resume:
        resume_path = Path(resume)
        if not resume_path.is_dir():
            raise SystemExit(f"resume_adapter introuvable: {resume_path}")
        print(f"Continual SFT from adapter → {resume_path}")
        model = PeftModel.from_pretrained(model, str(resume_path), is_trainable=True)
    else:
        model = get_peft_model(
            model,
            LoraConfig(
                r=int(lora["r"]),
                lora_alpha=int(lora["alpha"]),
                lora_dropout=float(lora.get("dropout", 0.05)),
                target_modules=list(lora["target_modules"]),
                bias="none",
                task_type="CAUSAL_LM",
            ),
        )

    raw = load_jsonl_messages(data_path)
    t = cfg["training"]
    if t.get("assistant_only_loss"):
        ds = tokenize_assistant_only(tokenizer, raw, max_seq)
        trainer = make_masked_trainer(
            model=model, tokenizer=tokenizer, train_dataset=ds, out_dir=out_dir, max_seq=max_seq, t=t
        )
    else:
        texts = [format_chat(tokenizer, r["messages"]) for r in raw]
        ds = Dataset.from_dict({"text": texts})
        args = build_sft_config(
            SFTConfig, out_dir=out_dir, max_seq=max_seq, n_examples=len(texts), t=t
        )
        trainer = make_sft_trainer(
            SFTTrainer, model=model, tokenizer=tokenizer, train_dataset=ds, args=args
        )
    trainer.train()
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    tokenizer.save_pretrained(str(out_dir))
    print(f"Saved LoRA adapter -> {out_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--backend",
        choices=("auto", "unsloth", "transformers"),
        default="auto",
    )
    args = parser.parse_args()
    cfg = load_config(args.config)

    backend = args.backend
    if backend == "auto":
        try:
            import unsloth  # noqa: F401

            backend = "unsloth"
        except ImportError:
            backend = "transformers"
            print("Unsloth not installed — using transformers+peft fallback", file=sys.stderr)

    if backend == "unsloth" and (cfg.get("training") or {}).get("assistant_only_loss"):
        print("assistant_only_loss is implemented on the transformers backend: using it", file=sys.stderr)
        backend = "transformers"
    print(f"Backend={backend} base={cfg['base_model']} data={args.data}")
    if backend == "unsloth":
        train_unsloth(cfg, args.data, args.out)
    else:
        train_transformers(cfg, args.data, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
