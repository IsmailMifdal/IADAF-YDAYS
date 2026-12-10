"""Which prompt change makes an answer go wrong: context budget or length rule.

Runs inside the ai-service container, against the live LLM:
  docker exec iadaf-ai python /tmp/probe_prompt_variants.py

For each variant and question, generates N answers and reports their length,
whether they read as instruction echoes (lines that tell someone how to
answer), and the share of Arabic script for Arabic questions.
"""

import asyncio
import os
import re
import statistics
import sys

from app.services import rag_service as rs
from app.services.llm_service import llm_service
from app.services.output_guard import is_instruction_echo

QUESTIONS = [
    ("AR", "ما هي الوثائق المطلوبة لتجديد بطاقة الإقامة؟"),
    ("AR", "كيف أطلب بطاقة فيتال؟"),
    ("ES", "¿Qué documentos necesito para renovar mi permiso de residencia?"),
    ("FR", "Mon titre de séjour expire bientôt, quelles pièces préparer ?"),
]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
_ORIGINAL_LENGTH = dict(rs._LENGTH_RULE)
_ECHO = re.compile(r"(أجب|Réponds|Answer|Responde)\b")

# name: (context budget, length rule: None | "system" | "user", wording)
_STRICT = {
    "FR": "Réponds en 5 points courts au maximum, sans introduction ni conclusion.",
    "EN": "Answer in at most 5 short points, with no introduction or conclusion.",
    "AR": "أجب في 5 نقاط قصيرة كحد أقصى، دون مقدمة أو خاتمة.",
    "ES": "Responde en 5 puntos cortos como máximo, sin introducción ni conclusión.",
}
_MEDIUM = {
    "FR": "Va droit au but : pas d'introduction, une ligne courte par élément, ne répète jamais un même élément. 250 mots au maximum.",
    "EN": "Get to the point: no introduction, one short line per item, never repeat an item. 250 words at most.",
    "AR": "ادخل في الموضوع مباشرة: بلا مقدمة، سطر قصير لكل عنصر، ولا تكرر أي عنصر. 250 كلمة كحد أقصى.",
    "ES": "Ve al grano: sin introducción, una línea corta por elemento, nunca repitas un elemento. 250 palabras como máximo.",
}
ALL_VARIANTS = {
    "medium_sys": (8000, "system", _MEDIUM),
    "ctx4500+len": (4500, "system", _ORIGINAL_LENGTH),
    "ctx8000": (8000, None, _ORIGINAL_LENGTH),
    "ctx8000+len": (8000, "system", _ORIGINAL_LENGTH),
    "len_user": (8000, "user", _ORIGINAL_LENGTH),
    "strict_sys": (8000, "system", _STRICT),
    "strict_user": (8000, "user", _STRICT),
}
ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else list(ALL_VARIANTS)
LANGS = sys.argv[3].split(",") if len(sys.argv) > 3 else ["AR", "ES", "FR"]
VARIANTS = {k: ALL_VARIANTS[k] for k in ONLY}


def arabic_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum("؀" <= c <= "ۿ" for c in letters) / max(1, len(letters))


async def main() -> None:
    llm_service.initialise()
    rs.rag_service.initialise()
    for name, (budget, where, wording) in VARIANTS.items():
        rs._CONTEXT_CHARS = budget
        rs._LENGTH_RULE.clear()
        rs._LENGTH_RULE.update(wording if where == "system" else {k: "" for k in wording})
        for lang, question in QUESTIONS:
            if lang not in LANGS:
                continue
            lengths, echoes, shares = [], 0, []
            for _ in range(N):
                prompt, _ = await rs.rag_service.prepare(question, lang)
                if where == "user":
                    ask, cue = prompt[-1]["content"].rsplit("\n\n", 1)
                    prompt[-1]["content"] = f"{ask}\n\n{wording[lang]}\n\n{cue}"
                answer = await llm_service.agenerate(prompt)
                if os.environ.get("PROBE_DUMP"):
                    print(f"--- {name} {lang}\n{answer}\n", flush=True)
                lengths.append(len(answer))
                lines = [line for line in answer.splitlines() if line.strip()]
                if sum(bool(_ECHO.match(line.strip())) or is_instruction_echo(line) for line in lines) >= 2:
                    echoes += 1
                if lang == "AR":
                    shares.append(arabic_share(answer))
            extra = f" ar={statistics.mean(shares):.2f}" if shares else ""
            print(f"{name:12s} {lang} len_p50={int(statistics.median(lengths)):5d} "
                  f"max={max(lengths):5d} echo={echoes}/{N}{extra}  {question[:30]}", flush=True)


asyncio.run(main())
