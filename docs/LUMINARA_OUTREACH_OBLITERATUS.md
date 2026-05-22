# Outreach × OBLITERATUS / Luminara Brain

Luminara does **not** import [OBLITERATUS](https://github.com/elder-plinius/OBLITERATUS) as a library (AGPL). Outreach uses **Luminara Brain** models served via Ollama — often built from OBLITERATUS-tuned weights on [Hugging Face](https://huggingface.co/OBLITERATUS).

## What actually moves reply rates

| Lever | In Luminara |
|-------|-------------|
| Stronger hooks, urgency, social proof, CTA | `services/lead_gen/prompts.py` — `COPY_FRAMEWORK_RULES` + `OBLITERATUS_COPYWRITER_FRAGMENT` on every brain call |
| Deep personalisation | Website crawl + optional **Tavily** (`TAVILY_API_KEY`) for LinkedIn snippets, GMB/review quotes, news — `deep_research.py` |
| Day 1 / 3 / 7 / 14 sequence | Day 1 = first draft; follow-ups at 3, 7, 14 (+ optional breakup 21) — `follow_up_sequencer.py` |
| 3 subject + body variants | **Leads → 3 A/B variants** — `variant_drafter.py`, API `POST /leads/{id}/personalise-email-variants` |
| Reply → smart next step | Gmail IMAP/OAuth watcher stops sequence; auto-scores reply — `record_engagement(..., "reply")` + `ConversationScorer` |

## Setup

1. **Brain model** — `ollama pull` your `luminara-brain-*` tag, or register a Hugging Face GGUF via Modelfile (see `docs/LUMINARA_BRAIN_RL.md`).
2. **Tavily** (recommended) — `TAVILY_API_KEY` in `~/.luminara/.env` for enrichment.
3. **Gmail replies** — app password or OAuth; cron/tick uses `LUMINARA_GMAIL_REPLY_WATCH=1`.

## API quick reference

- `POST /leads/{id}/personalise-email` — single draft
- `POST /leads/{id}/personalise-email-variants` — three angles (pain / opportunity / social_proof)
- `POST /leads/{id}/apply-email-variant` — persist chosen variant + approval
- `POST /leads/{id}/generate-sequence` — day 3/7/14 follow-ups (requires draft first)
- `POST /leads/{id}/score-conversation` — reply scoring + suggested response

## Training path (100× over time)

1. Ship copy with Brain + variants today.
2. Log wins/losses in send log + conversation scores.
3. Run OpenManus-RL + OBLITERATUS pipeline (`training/post_training.py`) to specialise the local model on your best-performing drafts.
