#!/usr/bin/env python3
"""Merge IADAF LoRA v3.1 → HF, then ModelOpt PTQ NVFP4 → HF checkpoint for TRT-LLM.

Run inside WSL with _wsl_trtllm_env.sh sourced (needs GPU + modelopt).

Steps:
  1) merge LoRA into Qwen/Qwen3-8B (CPU or GPU)
  2) calibrate + quantize NVFP4 (Blackwell)
  3) export_hf_checkpoint for trtllm-serve

Env:
  IADAF_ADAPTER   default ml/artifacts/lora_v5b
  IADAF_MERGED    default ml/artifacts/merged_v5b_stage3b
  IADAF_NVFP4     default ml/artifacts/iadaf_ministral3_14b_v5b_nvfp4_awq
  NVFP4_CFG       default NVFP4_AWQ_CLIP_CFG  (or NVFP4_DEFAULT_CFG / MLP_ONLY)
  CALIB_SIZE      default 128
  CALIB_FILE      JSONL conversations (serving/build_calib_rag.py), else gold
                  and multilang questions
  CALIB_MAX_LEN   default 512 (3072 with CALIB_FILE)
  SKIP_MERGE=1    skip merge if merged already exists
  SKIP_QUANT=1    only merge
  MAX_GPU_MEM     default 13GiB — beyond, layers are offloaded to CPU RAM
                  (14B BF16 = 28 GB does not fit a 16 GB GPU)
  MAX_CPU_MEM     default 26GiB
  TRT_ARCH        rewrite config "architectures" after export, for a model
                  TRT-LLM registers under another name. Ministral 3 text-only:
                  TRT_ARCH=MistralForCausalLM (Mistral3VLM builds its text
                  model with that class; YaRN is supported).

v5B (Ministral 3 14B) — merge with serving/merge_lora_streaming.py first, then:
  SKIP_MERGE=1 python ml/serving/export_iadaf_nvfp4.py
  # (defaults already point at lora_v5b / merged_v5b_stage3b / …_nvfp4_awq)
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = Path(os.environ.get("IADAF_ADAPTER", ROOT / "artifacts" / "lora_v5b"))
MERGED = Path(os.environ.get("IADAF_MERGED", ROOT / "artifacts" / "merged_v5b_stage3b"))
OUT = Path(os.environ.get("IADAF_NVFP4", ROOT / "artifacts" / "iadaf_ministral3_14b_v5b_nvfp4_awq"))
BASE = os.environ.get("IADAF_BASE", str(ROOT / "artifacts" / "base_models" / "Ministral-3-14B-Instruct-2512-BF16-text-hf"))
CFG_NAME = os.environ.get("NVFP4_CFG", "NVFP4_AWQ_CLIP_CFG")
CALIB_SIZE = int(os.environ.get("CALIB_SIZE", "128"))
MAX_LENGTH = int(os.environ.get("CALIB_MAX_LEN", "512"))
MAX_GPU_MEM = os.environ.get("MAX_GPU_MEM", "13GiB")
MAX_CPU_MEM = os.environ.get("MAX_CPU_MEM", "26GiB")
TRT_ARCH = os.environ.get("TRT_ARCH", "MistralForCausalLM").strip()
CALIB_FILE = os.environ.get("CALIB_FILE", "").strip()


def merge() -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not (ADAPTER / "adapter_model.safetensors").is_file() and not (
        ADAPTER / "adapter_model.bin"
    ).is_file():
        # allow adapter at root
        if not ADAPTER.is_dir():
            raise SystemExit(f"adapter missing: {ADAPTER}")

    print(f"Loading base {BASE} (CPU bf16) …", flush=True)
    base = AutoModelForCausalLM.from_pretrained(
        BASE,
        torch_dtype=torch.bfloat16,
        device_map="cpu",
        trust_remote_code=True,
    )
    print(f"Merging {ADAPTER} …", flush=True)
    model = PeftModel.from_pretrained(base, str(ADAPTER))
    model = model.merge_and_unload()
    MERGED.mkdir(parents=True, exist_ok=True)
    print(f"Saving merged → {MERGED}", flush=True)
    model.save_pretrained(str(MERGED), safe_serialization=True)
    tok = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
    tok.save_pretrained(str(MERGED))
    meta = {
        "base_model": BASE,
        "adapter": str(ADAPTER),
        "note": "IADAF v3.1 LoRA merged for NVFP4 PTQ",
    }
    (MERGED / "iadaf_merge.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("MERGE_OK", flush=True)


CALIB_SYSTEM = (
    "Tu es l'assistant IADAF pour les démarches administratives françaises "
    "(séjour/ANEF, CAF, Ameli, impôts, permis, carte grise ANTS) en FR/EN/AR/ES. "
    "Réponds dans la langue de la question."
)


def calib_questions() -> list[str]:
    """Questions in the languages and domains served (calibration only: the
    activation ranges NVFP4 needs, nothing is learnt from them)."""
    questions: list[str] = []
    gold = ROOT / "eval" / "gold" / "questions_v1.jsonl"
    if gold.is_file():
        for line in gold.read_text(encoding="utf-8").splitlines():
            if line.strip() and json.loads(line).get("question"):
                questions.append(json.loads(line)["question"])
    matrix = ROOT / "eval" / "gold" / "multilang_matrix.json"
    if matrix.is_file():
        for element in json.loads(matrix.read_text(encoding="utf-8")):
            for variant in (element.get("variants") or {}).values():
                if (variant or {}).get("question"):
                    questions.append(variant["question"])
    extras = [
        "Explique la différence entre CAF et CPAM.",
        "Comment renouveler un titre de séjour ANEF ?",
        "Qu'est-ce que l'AME ?",
        "Pièces pour une demande d'APL.",
        "How do I get a carte Vitale after arriving in France?",
    ]
    while len(questions) < CALIB_SIZE:
        questions.extend(extras)
    # Interleave languages rather than taking the first N (all French).
    step = max(1, len(questions) // CALIB_SIZE)
    return questions[::step][:CALIB_SIZE]


def calib_texts(tok) -> list[str]:
    """Prompts in the model's own chat format, as served.

    CALIB_FILE (JSONL of {"messages": [...]}, see build_calib_rag.py) gives
    full production-shaped conversations instead: RAG context, question and
    answer. Use it with CALIB_MAX_LEN=3072 so the context is not cut.
    """
    if CALIB_FILE:
        texts = []
        for line in Path(CALIB_FILE).read_text(encoding="utf-8").splitlines():
            if line.strip():
                msgs = json.loads(line)["messages"]
                texts.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False))
        return texts[:CALIB_SIZE]
    texts = []
    for q in calib_questions():
        messages = [{"role": "system", "content": CALIB_SYSTEM}, {"role": "user", "content": q}]
        try:
            texts.append(tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True))
        except Exception:  # noqa: BLE001 — tokenizer without a template
            texts.append(f"{CALIB_SYSTEM}\nUser: {q}\nAssistant:")
    return texts


def _align_offloaded_quantizers(model) -> None:
    """Make an offloaded model exportable.

    export_hf_checkpoint removes accelerate's hooks, which puts each
    offloaded layer's weights back on the CPU while the quantizers created
    during calibration stay on the GPU: the NVFP4 scale computation then mixes
    devices and fails. Remove the hooks here, then move every quantizer next
    to the weight it belongs to. Layers on the CPU are packed on the CPU
    (same bits as on the GPU, checked), the others stay on the GPU.
    """
    from accelerate.hooks import remove_hook_from_module

    remove_hook_from_module(model, recurse=True)
    moved = 0
    for module in model.modules():
        weight = getattr(module, "weight", None)
        if not hasattr(weight, "device") or weight.device.type == "meta":
            continue
        for name, child in module.named_children():
            if name.endswith("_quantizer"):
                child.to(weight.device)
                moved += 1
    meta = [n for n, p in model.named_parameters() if p.device.type == "meta"]
    if meta:
        raise SystemExit(f"{len(meta)} parameters still on meta after removing hooks, e.g. {meta[:3]}")
    print(f"offload hooks removed, {moved} quantizers aligned with their weights", flush=True)


def _offloaded(model) -> bool:
    devices = set((getattr(model, "hf_device_map", None) or {}).values())
    return any(str(d) in {"cpu", "disk"} for d in devices)


def quantize_nvfp4() -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    import modelopt.torch.opt as mto
    import modelopt.torch.quantization as mtq
    from modelopt.torch.export import export_hf_checkpoint

    if not (MERGED / "config.json").is_file():
        raise SystemExit(f"merged model missing: {MERGED}")

    cfg = getattr(mtq, CFG_NAME, None)
    if cfg is None:
        raise SystemExit(f"unknown NVFP4_CFG={CFG_NAME}")

    mto.enable_huggingface_checkpointing()

    # As much as fits on the GPU, the rest in CPU RAM (accelerate moves each
    # offloaded layer in for its forward pass; ModelOpt's accelerate plugin
    # handles calibration and export of such layers). An 8B model ends up
    # entirely on the GPU, as before.
    print(f"Loading merged for PTQ: {MERGED} (GPU {MAX_GPU_MEM}, CPU {MAX_CPU_MEM})", flush=True)
    model = AutoModelForCausalLM.from_pretrained(
        str(MERGED),
        dtype=torch.bfloat16,
        device_map="auto",
        max_memory={0: MAX_GPU_MEM, "cpu": MAX_CPU_MEM},
        trust_remote_code=True,
    )
    print(f"offloaded to CPU: {_offloaded(model)}", flush=True)
    tok = AutoTokenizer.from_pretrained(str(MERGED), trust_remote_code=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    texts = calib_texts(tok)
    print(f"Calib samples={len(texts)} cfg={CFG_NAME}", flush=True)

    def forward_loop(m):
        m.eval()
        # Inputs go where the embeddings live (cuda:0 with device_map=auto).
        dev = m.get_input_embeddings().weight.device
        if dev.type == "meta":
            dev = torch.device("cuda:0")
        with torch.no_grad():
            for i, text in enumerate(texts):
                batch = tok(
                    text,
                    return_tensors="pt",
                    truncation=True,
                    max_length=MAX_LENGTH,
                    padding=False,
                    add_special_tokens=False,  # the chat template already has BOS
                )
                batch = {k: v.to(dev) for k, v in batch.items()}
                m(**batch)
                if (i + 1) % 16 == 0:
                    print(f"  calib {i+1}/{len(texts)}", flush=True)
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()

    print("mtq.quantize …", flush=True)
    model = mtq.quantize(model, cfg, forward_loop)
    if os.environ.get("QUANT_SUMMARY") == "1":
        mtq.print_quant_summary(model)

    if not _offloaded(model):
        print("gather weights to cuda:0 for export …", flush=True)
        model = model.to("cuda:0")
    else:
        # Export first runs a forward pass to find fused layers (q/k/v share an
        # input): it needs accelerate's hooks to move offloaded layers in. Only
        # then are the hooks removed — align the quantizers right there.
        import modelopt.torch.export.unified_export_hf as unified_export

        requantize = unified_export.requantize_resmooth_fused_llm_layers

        def requantize_then_align(m):
            requantize(m)
            _align_offloaded_quantizers(m)

        unified_export.requantize_resmooth_fused_llm_layers = requantize_then_align

    OUT.mkdir(parents=True, exist_ok=True)
    print(f"export_hf_checkpoint → {OUT}", flush=True)
    # No fallback to save_pretrained: it would write BF16 weights carrying
    # fake-quant state, which TRT-LLM would load as a broken NVFP4 model.
    export_hf_checkpoint(model, export_dir=str(OUT))
    tok.save_pretrained(str(OUT))
    for extra in ("chat_template.jinja", "tekken.json"):
        if (MERGED / extra).is_file() and not (OUT / extra).is_file():
            (OUT / extra).write_bytes((MERGED / extra).read_bytes())

    if TRT_ARCH:
        cfg_path = OUT / "config.json"
        config = json.loads(cfg_path.read_text(encoding="utf-8"))
        print(f"architectures {config.get('architectures')} → [{TRT_ARCH}]", flush=True)
        config["architectures"] = [TRT_ARCH]
        cfg_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    meta = {
        "source_merged": str(MERGED),
        "quant": "NVFP4",
        "cfg": CFG_NAME,
        "calib_size": len(texts),
        "calib_file": CALIB_FILE or None,
        "calib_max_len": MAX_LENGTH,
        "trt_arch": TRT_ARCH or None,
        "serve": f"TRTLLM_MODEL={OUT} bash ml/serving/_wsl_serve_iadaf_nvfp4.sh",
    }
    (OUT / "iadaf_nvfp4.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("NVFP4_OK", OUT, flush=True)


def main() -> int:
    skip_merge = os.environ.get("SKIP_MERGE", "0") == "1"
    skip_quant = os.environ.get("SKIP_QUANT", "0") == "1"
    if not skip_merge:
        if (MERGED / "config.json").is_file() and os.environ.get("FORCE_MERGE", "0") != "1":
            print(f"merged exists, skip ({MERGED}) — set FORCE_MERGE=1 to redo", flush=True)
        else:
            merge()
    else:
        print("SKIP_MERGE=1", flush=True)
    if skip_quant:
        print("SKIP_QUANT=1", flush=True)
        return 0
    quantize_nvfp4()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
