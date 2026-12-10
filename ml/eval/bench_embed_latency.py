"""Query-encoding latency of the embedders vs torch CPU threads (run in the ai-service image)."""
import statistics
import time

import torch
from sentence_transformers import SentenceTransformer

Q = "query: Mon titre de séjour expire dans 6 semaines, que dois-je faire pour le renouveler sur l'ANEF ?"
for name in ("intfloat/multilingual-e5-small", "BAAI/bge-m3"):
    model = SentenceTransformer(name, device="cpu")
    for threads in (1, 2, 4, 8, 16):
        torch.set_num_threads(threads)
        model.encode([Q])  # warm-up
        times = []
        for _ in range(15):
            t0 = time.perf_counter()
            model.encode([Q], normalize_embeddings=True)
            times.append((time.perf_counter() - t0) * 1000)
        print(f"{name:34s} threads={threads:2d} p50={statistics.median(times):7.1f} ms", flush=True)
