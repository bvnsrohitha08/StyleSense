# AI integration checklist audit

Last checked: 2026-12-07. This audit describes the local AI service and its
checked-in evidence. A passing offline test or local FAISS index does not prove
that a deployed service is live or that generated answers are acceptable to
users.

| # | Checklist item | Status | Evidence and remaining work |
| --- | --- | --- | --- |
| 1 | Populate the seven fashion knowledge datasets | Complete | `data/knowledge/` has seven non-empty manifests and 21 documents; `python -m scripts.validate_knowledge` passes. |
| 2 | Validate dataset accuracy, licensing and source metadata | Complete for the reviewed corpus | `docs/knowledge-source-audit.md` records scope and source checks. The validator accepts only CC BY 4.0, qualifying U.S. federal public-domain works, and project-authored content, with source metadata present. This is a project audit, not independent peer review. |
| 3 | Complete document chunking and metadata preparation | Complete | Ingestion uses the configured overlapping splitter and preserves source metadata; `tests/test_rag.py` covers splitting and metadata round trips. |
| 4 | Ingest the approved corpus into the shared FAISS index | Complete locally; deployment unverified | The active local manifest points to a FAISS index with 21 records, model `BAAI/bge-small-en-v1.5`, dimension 384. The index is gitignored and must be built or ingested in each target environment. |
| 5 | Evaluate RAG retrieval across realistic fashion questions | Complete for the current query set | `data/evaluation/rag_queries.json` has 45 questions/paraphrases. Latest run: Recall@3 0.956, Recall@5 1.000, MRR@5 0.929, zero source misses. These are retrieval metrics, not answer-quality scores. |
| 6 | Improve fashion assistant system prompts | Implemented; live efficacy pending | Assistant and outfit prompts now constrain legal-source scope, body inference, wardrobe grounding, and mobility claims. Rerun live generation after the changes and review its answers. |
| 7 | Verify live GPT-OSS text generation | Proven before latest prompt changes; current behavior pending | The local report `data/evaluation/results/live-20261207T102719Z.json` contains GPT-OSS responses and provider usage. It predates the latest FTC prompt changes. Rerun after rotating the exposed API key and review the new report. |
| 8 | Verify live Qwen vision generation | Proven before latest prompt changes; current behavior pending | The same report contains Qwen outputs for two synthetic illustrations. One confused an olive hoodie with sweatpants. The silhouette guidance changed afterward, so rerun and review it. |
| 9 | Complete personalized outfit recommendation intelligence | Partial | The service uses supplied wardrobe and preferences, RAG, and validates returned IDs. The saved live answer made an unsupported movement claim; a deterministic output filter and regression tests now address that phrase pattern. Human assessment of relevance and usefulness remains pending. |
| 10 | Validate image-to-text and clothing identification quality | Partial | Two synthetic image cases exercise structured output; one known category error was found. There is no consented, representative real-photo cohort, so no general image accuracy claim is supported. |
| 11 | Test body proportion guidance without unsupported assumptions | Guardrails implemented; live review pending | The assistant has deterministic handling for body-trait inference requests and prompts prohibit body classification from images. Offline tests pass. Human review of current live vision behavior is still needed. |
| 12 | Evaluate hallucinations and irrelevant recommendations | Partial | The runner records phrase flags and the review tool captures ratings; saved outputs exposed FTC-scope and mobility-claim failures. All 10 cases in the latest report (7 text, 1 outfit, 2 vision) remain pending human review. |
| 13 | Optimize response latency and token consumption | Partial | Retrieved-context formatting reduced average context from 3,796 to 3,362 characters (11.4%); model settings cap text output at 500 tokens with low reasoning effort. In the pre-fix live report, the two provider-backed text cases took 0.710/1.835 seconds and used 1,549/1,730 total tokens; the single outfit case took 1.370 seconds and used 1,786 tokens; the two vision cases took 0.785/1.387 seconds and used 2,437/2,501 tokens. One call per case is a small, prompt-specific baseline, not a latency distribution or before/after comparison. Repeat the run after current prompt changes before claiming improved live latency or cost. |
| 14 | Document model configuration and AI limitations | Complete | `README.md` documents GPT-OSS and Qwen routing, Groq configuration, RAG setup, security boundaries, evaluation commands, and quality limitations. |

## Required follow-up

1. Revoke the Groq API key pasted into chat. Create a replacement and store it
   only in the local, gitignored `ai-service/.env`; do not paste it into chat
   or commit it.
2. Run `python -m scripts.run_live_evaluations` with the replacement key to
   generate current GPT-OSS and synthetic Qwen results. Use the consented-photo
   manifest workflow in `README.md` only when such a dataset is available.
3. Have a human reviewer complete all applicable cases in the new local report
   using `data/evaluation/human_review_rubric.md`, then validate the report with
   `python -m scripts.validate_human_review <report.json>`.
4. Recheck latency and provider token usage across repeat calls; one request per
   case is not a reliable latency distribution.

The latest pushed branch contains the implementation and offline regression
coverage. The live and human-review steps above remain open; no merge or claim
of full checklist completion should be made until they have evidence.
