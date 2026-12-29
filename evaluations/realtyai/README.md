# RealtyAI Evaluation

**Status:** Planned — source audit not yet performed.

## Scope
Evaluate retrieval quality separately from answer-generation quality, including whether the system abstains when evidence is absent.

## Planned metrics
- Retrieval: Recall@K, Precision@K where relevance labels support it, MRR, Hit Rate@K.
- Generation: faithfulness/groundedness, answer relevance, completeness, abstention correctness.
- Operations: retrieval latency, generation latency, end-to-end latency, token usage/cost where available.

## Dataset and protocol
Build a human-verified query set with answerable, multi-hop, comparison, and unanswerable questions. Preserve source-document identifiers and relevance judgments. Freeze corpus snapshot, chunking, embedding model, reranker, prompt, and generation model for each comparison.

## Important distinction
URLs discovered, pages fetched, documents parsed, chunks indexed, and documents actually retrievable are different quantities. Report them separately.

## Results
No metrics have been verified in this repository yet.
