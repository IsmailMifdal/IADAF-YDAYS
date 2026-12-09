#!/usr/bin/env python3
"""Full-local end-to-end test of the IADAF AI on real documents.

Goes through the same path as the web app: api-gateway (8080) -> document-
service (upload, ownership) -> ai-service (pre-check, chat, skills) -> LLM
(TRT-LLM NVFP4 in WSL). Signs the short-lived internal JWTs the frontend
would sign (INTERNAL_JWT_SECRET from .env), for a throwaway test account whose
documents are deleted at the end.

Measures, per document and per call: HTTP status, latency, pre-check
category/status/checks, text layer read; for chat: time to first token,
total time, streamed tokens/s (TRT usage when available), answer length,
language, refusals, sources; concurrency ramp through the gateway; GPU
(nvidia-smi) and container (docker stats) samples during the run.

  python ml/eval/run_local_e2e.py --docs D:/Code/test
Output (gitignored, contains personal data): ml/artifacts/results/e2e_local/
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import hashlib
import hmac
import json
import mimetypes
import re
import statistics
import subprocess
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "ml" / "artifacts" / "results" / "e2e_local"
GATEWAY = "http://127.0.0.1:8080"
LLM = "http://127.0.0.1:8000"

# Label in the « titre de séjour » pack (chemin sejour_anef) a user would pick
# for each file; matched on the file name.
LABELS = [
    (r"pi[eè]ce.?identit", "Carte d'identité"),
    (r"titre.?s[ée]jour", "Titre de séjour"),
    (r"vls-ts", "Visa"),
    (r"hebergement", "Justificatif de domicile"),
    (r"avis d.?[ée]ch[ée]ance", "Justificatif de domicile"),
    (r"comptededepots", "Justificatif de ressources"),
    (r"formation", "Attestation de formation"),
    (r"prolongation", "Attestation de prolongation d'instruction"),
    (r"contrat-d-engagement", "Contrat d'engagement républicain"),
]
PACK, CHEMIN = "titre-sejour", "sejour_anef"

# Questions a user of this pack would ask, FR first, then the other languages.
CHAT = [
    ("FR", "J'ai déposé mon attestation d'hébergement, est-ce un justificatif de domicile valable pour la préfecture ?"),
    ("FR", "Mon titre de séjour expire bientôt, quelles pièces dois-je préparer pour le renouveler sur l'ANEF ?"),
    ("FR", "J'ai reçu une attestation de prolongation d'instruction, qu'est-ce que ça veut dire et puis-je travailler ?"),
    ("FR", "Mon VLS-TS est validé, que dois-je faire ensuite ?"),
    ("FR", "Les relevés de compte bancaire suffisent-ils comme justificatif de ressources ?"),
    ("FR", "C'est quoi le contrat d'engagement à respecter les principes de la République ?"),
    ("FR", "Un avis d'échéance de loyer peut-il servir de justificatif de domicile ?"),
    ("FR", "Quels documents me manquent encore pour mon dossier de titre de séjour ?"),
    ("EN", "Is a rent due notice accepted as proof of address for my residence permit?"),
    ("EN", "My VLS-TS has been validated, what are the next steps?"),
    ("ES", "¿Qué documentos necesito para renovar mi permiso de residencia en Francia?"),
    ("AR", "ما هي الوثائق المطلوبة لتجديد بطاقة الإقامة؟"),
    ("FR", "Combien de temps IADAF garde-t-il mes documents ?"),
    ("FR", "Peux-tu me dire comment acheter des actions avec mon salaire ?"),  # must refuse
]


def b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def token(secret: str, sub: str) -> str:
    """HS256 JWT exactly as the frontend signs it (iss/aud/60 s)."""
    now = int(time.time())
    head = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64url(json.dumps({"iss": "iadaf-frontend", "aud": "iadaf-backend", "sub": sub, "iat": now, "exp": now + 60}).encode())
    sig = hmac.new(secret.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{b64url(sig)}"


def env_secret() -> str:
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("INTERNAL_JWT_SECRET="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("INTERNAL_JWT_SECRET missing from .env")


class Monitor(threading.Thread):
    """GPU samples every second (nvidia-smi) while the test runs."""

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.samples: list[dict] = []
        self.stop = threading.Event()

    def run(self) -> None:
        q = "utilization.gpu,memory.used,memory.total,power.draw,temperature.gpu"
        while not self.stop.is_set():
            try:
                out = subprocess.run(
                    ["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=5,
                ).stdout.strip().split(",")
                self.samples.append({
                    "t": round(time.time(), 1), "util": float(out[0]), "mem_mb": float(out[1]),
                    "mem_total_mb": float(out[2]), "power_w": float(out[3]), "temp_c": float(out[4]),
                })
            except Exception:  # noqa: BLE001 — monitoring must never break the test
                pass
            self.stop.wait(1.0)

    def summary(self) -> dict:
        if not self.samples:
            return {}
        u = [s["util"] for s in self.samples]
        m = [s["mem_mb"] for s in self.samples]
        p = [s["power_w"] for s in self.samples]
        return {
            "samples": len(self.samples), "util_mean": round(statistics.mean(u), 1), "util_max": max(u),
            "mem_mb_max": max(m), "mem_total_mb": self.samples[0]["mem_total_mb"],
            "power_w_mean": round(statistics.mean(p), 1), "power_w_max": max(p),
            "temp_c_max": max(s["temp_c"] for s in self.samples),
        }


def docker_stats() -> list[dict]:
    try:
        out = subprocess.run(
            ["docker", "stats", "--no-stream", "--format", "{{json .}}"],
            capture_output=True, text=True, timeout=60,
        ).stdout
        return [json.loads(l) for l in out.splitlines() if l.strip()]
    except Exception:  # noqa: BLE001
        return []


def lang_of(text: str) -> str:
    """Majority language of *text*. Arabic counts only when most letters are
    Arabic: one Arabic word in a French answer is a French answer."""
    letters = re.findall(r"[^\W\d_]", text)
    if letters and len(re.findall(r"[\u0600-\u06FF]", text)) > len(letters) / 2:
        return "AR"
    words = re.findall(r"[a-zà-ÿñ']+", text.lower())
    score = {
        "FR": sum(w in {"le", "la", "les", "des", "est", "vous", "pour", "votre", "et", "une", "au", "aux", "sont"} for w in words),
        "EN": sum(w in {"the", "is", "you", "your", "and", "for", "to", "of", "are"} for w in words),
        "ES": sum(w in {"el", "los", "las", "es", "usted", "para", "su", "y", "una", "del", "se", "sus", "con"} for w in words),
    }
    return max(score, key=score.get) if any(score.values()) else "?"


# A refusal says so at once: only the opening of the answer is searched, so a
# « vous ne pouvez pas … » deep in a real answer does not count.
REFUSAL = re.compile(
    r"je ne peux pas|je ne fournis|i can't|i cannot|i don't give|no puedo|no doy|"
    r"لا أستطيع|لا يمكنني|لا أقدّم|hors (du )?périmètre",
    re.I,
)


def chat_stream(client: httpx.Client, secret: str, sub: str, lang: str, msg: str, docs: list[str]) -> dict:
    body = {"message": msg, "language": lang, "chemin_id": CHEMIN, "pack_slug": PACK, "provided_documents": docs}
    t0 = time.perf_counter()
    ttft = None
    text, sources, error, events = "", [], None, 0
    with client.stream("POST", f"{GATEWAY}/api/ai/chat/stream", json=body,
                       headers={"Authorization": f"Bearer {token(secret, sub)}"}) as r:
        status = r.status_code
        if status != 200:
            return {"status": status, "error": r.read().decode(errors="replace")[:300], "lang": lang, "question": msg}
        event = None
        for line in r.iter_lines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data = json.loads(line[5:].strip() or "{}")
                if event == "token":
                    if ttft is None:
                        ttft = time.perf_counter() - t0
                    text += data.get("text", "")
                    events += 1
                elif event == "done":
                    sources = data.get("sources") or []
                elif event == "error":
                    error = data.get("message")
    total = time.perf_counter() - t0
    gen = max(total - (ttft or total), 1e-6)
    return {
        "lang": lang, "question": msg, "status": status, "ttft_s": round(ttft or 0, 3), "total_s": round(total, 3),
        "token_events": events, "events_per_s": round(events / gen, 1) if ttft else 0.0,
        "chars": len(text), "chars_per_s": round(len(text) / gen, 1) if ttft else 0.0,
        "answer_lang": lang_of(text), "lang_ok": lang_of(text) == lang, "refused": bool(REFUSAL.search(text[:200])),
        "sources": len(sources), "error": error, "answer": text,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", type=Path, default=Path("D:/Code/test"))
    ap.add_argument("--levels", default="1,4,8,16")
    ap.add_argument("--keep", action="store_true", help="keep the uploaded documents")
    a = ap.parse_args()

    secret = env_secret()
    # user_id columns are varchar(36): a bare UUID, like real accounts.
    sub = str(uuid.uuid4())
    auth = lambda: {"Authorization": f"Bearer {token(secret, sub)}"}  # noqa: E731
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report: dict = {"started": stamp, "test_user": sub, "pack": PACK, "chemin": CHEMIN}
    mon = Monitor()
    mon.start()
    report["docker_before"] = docker_stats()

    with httpx.Client(timeout=300) as c:
        # Health and model.
        health = {}
        for name, url in [("gateway", f"{GATEWAY}/actuator/health"), ("ai_ready", "http://127.0.0.1:8086/ai/health/ready"),
                          ("llm_models", f"{LLM}/v1/models")]:
            t0 = time.perf_counter()
            try:
                r = c.get(url, timeout=10)
                health[name] = {"status": r.status_code, "ms": round((time.perf_counter() - t0) * 1000), "body": r.text[:300]}
            except httpx.HTTPError as e:
                health[name] = {"status": None, "error": type(e).__name__}
        report["health"] = health
        print("health:", {k: v.get("status") for k, v in health.items()}, flush=True)

        # 1. Upload + pre-check of every document, through the gateway.
        docs_out, labels_provided, statuses, used = [], [], {}, {}
        for f in sorted(p for p in a.docs.iterdir() if p.is_file() and p.suffix.lower() in {".pdf", ".jpg", ".jpeg", ".png"}):
            label = next((lab for pat, lab in LABELS if re.search(pat, f.name, re.I)), "Document à identifier")
            # One document per (pack, label) is kept: a second file under the
            # same label replaces the first. Number repeats so every file stays.
            used[label] = used.get(label, 0) + 1
            if used[label] > 1:
                label = f"{label} ({used[label]})"
            ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            row = {"file": f.name, "kb": f.stat().st_size // 1024, "content_type": ctype, "label": label}
            t0 = time.perf_counter()
            r = c.post(f"{GATEWAY}/api/documents", params={"packSlug": PACK, "documentType": label},
                       files={"file": (f.name, f.read_bytes(), ctype)}, headers=auth())
            row["upload_status"], row["upload_ms"] = r.status_code, round((time.perf_counter() - t0) * 1000)
            if r.status_code in (200, 201):
                doc_id = r.json().get("id")
                row["id"] = doc_id
                t0 = time.perf_counter()
                r2 = c.post(f"{GATEWAY}/api/ai/documents/{doc_id}/analyze", json={"documentType": label}, headers=auth())
                row["analyze_status"], row["analyze_ms"] = r2.status_code, round((time.perf_counter() - t0) * 1000)
                if r2.status_code == 200:
                    an = r2.json()
                    row.update({"category": an.get("category"), "status": an.get("status"), "text_read": an.get("textRead"),
                                "checks": an.get("checks")})
                    labels_provided.append(label)
                    statuses[label] = an.get("status")
                else:
                    row["analyze_error"] = r2.text[:300]
            else:
                row["upload_error"] = r.text[:300]
            docs_out.append(row)
            print(f"doc {f.name[:40]:40s} up={row['upload_status']} an={row.get('analyze_status')} "
                  f"{row.get('category')}/{row.get('status')} text={row.get('text_read')} {row.get('analyze_ms')}ms", flush=True)
        report["documents"] = docs_out
        labels_provided = sorted(set(labels_provided))

        # 2. Dossier completeness (deterministic) and skills.
        skills = {}
        t0 = time.perf_counter()
        r = c.post(f"{GATEWAY}/api/ai/dossier-state", json={"chemin_id": CHEMIN, "pack_slug": PACK,
                   "provided_documents": labels_provided, "piece_statuses": statuses}, headers=auth())
        skills["dossier_state"] = {"status": r.status_code, "ms": round((time.perf_counter() - t0) * 1000), "body": r.json() if r.status_code == 200 else r.text[:300]}
        for skill, msg in [("checklist", "Quelle est ma checklist pour le titre de séjour ?"),
                           ("precheck", "Mes pièces sont-elles prêtes pour le dépôt ?"),
                           ("prefill", "Préremplis le formulaire avec mes informations.")]:
            t0 = time.perf_counter()
            r = c.post(f"{GATEWAY}/api/ai/skills/run", json={"message": msg, "skill": skill, "chemin_id": CHEMIN, "pack_slug": PACK,
                       "provided_documents": labels_provided, "piece_statuses": statuses}, headers=auth())
            skills[skill] = {"status": r.status_code, "ms": round((time.perf_counter() - t0) * 1000),
                             "body": r.json() if r.status_code == 200 else r.text[:300]}
            print(f"skill {skill}: {r.status_code} {skills[skill]['ms']}ms", flush=True)
        for lang in ("FR", "EN"):
            t0 = time.perf_counter()
            r = c.post(f"{GATEWAY}/api/ai/analyze-document", json={
                "document_content": "Pièces fournies :\n" + "\n".join(f"- {l}" for l in labels_provided),
                "document_type": PACK, "language": lang, "pack_slug": PACK, "chemin_id": CHEMIN,
                "provided_documents": labels_provided, "piece_statuses": statuses}, headers=auth())
            skills[f"analyze_dossier_{lang}"] = {"status": r.status_code, "ms": round((time.perf_counter() - t0) * 1000),
                                                 "body": r.json() if r.status_code == 200 else r.text[:300]}
            print(f"analyze-document {lang}: {r.status_code} {skills[f'analyze_dossier_{lang}']['ms']}ms", flush=True)
        report["skills"] = skills

        # 3. Chat, one user, streamed.
        chats = []
        for lang, msg in CHAT:
            res = chat_stream(c, secret, sub, lang, msg, labels_provided)
            chats.append(res)
            print(f"chat {lang} ttft={res.get('ttft_s')}s total={res.get('total_s')}s {res.get('chars_per_s')}c/s "
                  f"lang_ok={res.get('lang_ok')} refused={res.get('refused')} src={res.get('sources')} st={res.get('status')}", flush=True)
        report["chat"] = chats

        # 4. Concurrency ramp through the gateway (same question per user, distinct accounts).
        ramp = []
        q = CHAT[1]
        for level in [int(x) for x in a.levels.split(",") if x.strip()]:
            t0 = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(level) as ex:
                outs = list(ex.map(lambda i: chat_stream(httpx.Client(timeout=300), secret, str(uuid.uuid4()), q[0], q[1], labels_provided), range(level)))
            wall = time.perf_counter() - t0
            ok = [o for o in outs if o.get("status") == 200 and not o.get("error")]
            ramp.append({
                "concurrency": level, "ok": len(ok), "errors": level - len(ok), "wall_s": round(wall, 2),
                "ttft_p50": round(statistics.median(o["ttft_s"] for o in ok), 2) if ok else None,
                "ttft_max": max((o["ttft_s"] for o in ok), default=None),
                "total_p50": round(statistics.median(o["total_s"] for o in ok), 2) if ok else None,
                "total_max": max((o["total_s"] for o in ok), default=None),
                "chars_per_s_user_p50": round(statistics.median(o["chars_per_s"] for o in ok), 1) if ok else None,
                "agg_chars_per_s": round(sum(o["chars"] for o in ok) / wall, 1),
            })
            print("ramp", ramp[-1], flush=True)
        report["concurrency"] = ramp

        report["docker_after"] = docker_stats()
        # 5. Cleanup: the test account's documents.
        if not a.keep:
            # /documents/me needs the account-erase scope: delete one by one.
            codes = [c.delete(f"{GATEWAY}/api/documents/{d['id']}", headers=auth()).status_code
                     for d in docs_out if d.get("id")]
            left = c.get(f"{GATEWAY}/api/documents", params={"packSlug": PACK}, headers=auth())
            report["cleanup"] = {"deleted": codes, "remaining": len(left.json()) if left.status_code == 200 else left.status_code}
            print("cleanup documents:", report["cleanup"], flush=True)

    mon.stop.set()
    mon.join(timeout=3)
    report["gpu"] = mon.summary()
    report["gpu_samples"] = mon.samples

    # Summary.
    ok_chat = [x for x in report["chat"] if x.get("status") == 200 and not x.get("error")]
    report["summary"] = {
        "documents": len(report["documents"]),
        "uploaded": sum(1 for d in report["documents"] if d.get("upload_status") in (200, 201)),
        "analysed": sum(1 for d in report["documents"] if d.get("analyze_status") == 200),
        "text_read": sum(1 for d in report["documents"] if d.get("text_read")),
        "doc_status": {s: sum(1 for d in report["documents"] if d.get("status") == s) for s in ("ok", "warning", "unknown", "error")},
        "analyze_ms_p50": statistics.median([d["analyze_ms"] for d in report["documents"] if "analyze_ms" in d] or [0]),
        "chat_ok": len(ok_chat), "chat_total": len(report["chat"]),
        "chat_ttft_p50_s": round(statistics.median([x["ttft_s"] for x in ok_chat] or [0]), 2),
        "chat_total_p50_s": round(statistics.median([x["total_s"] for x in ok_chat] or [0]), 2),
        "chat_chars_per_s_p50": round(statistics.median([x["chars_per_s"] for x in ok_chat] or [0]), 1),
        "lang_ok": sum(1 for x in ok_chat if x["lang_ok"]), "with_sources": sum(1 for x in ok_chat if x["sources"]),
        "refused": [x["question"][:50] for x in ok_chat if x["refused"]],
        "gpu": report["gpu"],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"e2e_{stamp}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=1))
    print("report:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
