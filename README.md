# CallAudit AI

**Evidence-linked conversation intelligence and quality assurance for sales and support teams.**

[Interactive fictional demo](https://rajachanna.github.io/AI-powered-sales-call-analysis-aur-quality-assurance-platform./) · [NextGen Tech Solutions](https://nextgentechdev.com)

![CallAudit dashboard](docs/dashboard.png)

## What works

- Local FastAPI and SQLite call library: create, review, search, export JSON, delete, exact-transcript deduplication.
- Six transparent quality criteria: opening, discovery, acknowledgement, solution explanation, next steps, closing.
- Evidence excerpts with nonblank-line numbers, customer objection signals, potential risky promises and sensitive-information request flags.
- Coaching suggestions, agent word share (not speaking time), and speaker-label coverage.
- Optional local faster-whisper adapter for WAV/MP3/M4A/OGG/FLAC, disabled by default.
- Responsive dashboard and browser-only fictional preview.

**Important:** The current analysis uses an English phrase-matching rubric, not a validated ML quality model. It can miss synonyms, negation, sarcasm and context. Findings are not proof of regulatory compliance or employee performance. Human reviewers must interpret source evidence. No automated employment decisions. No CRM, telephony or external LLM connection is implemented. Public preview is for fictional transcripts only; edits are stored in browser localStorage. Never upload sensitive client calls to the demo.

## Run locally

Python 3.10+.

    git clone https://github.com/rajachanna/AI-powered-sales-call-analysis-aur-quality-assurance-platform..git
    cd AI-powered-sales-call-analysis-aur-quality-assurance-platform.
    python -m venv .venv

Windows PowerShell: .venv\Scripts\Activate.ps1

Linux/macOS: source .venv/bin/activate

    pip install -r requirements.txt
    python server.py

Open http://127.0.0.1:8060. The backend starts empty. Enter a transcript with one speaker per line, e.g.:

    Agent: Hello, how can I help?
    Customer: The price is too expensive.
    Agent: I understand. We can offer an estimate.
    Agent: Let us schedule the next step. Thank you.

## Optional audio transcription

Install requirements-audio.txt, set CALLAUDIT_ENABLE_AUDIO=1 and restart the server. CALLAUDIT_MODEL defaults to tiny (first use may download model weights). The adapter uses CPU/int8 and temporary audio files. Review and manually add Agent:/Customer: labels before submitting; diarization is not implemented. Audio adapter requires real-model acceptance testing; only disabled-mode behavior is tested here.

## API

- GET /api/health — actual capability state
- GET /api/calls — last 200 saved reviews
- POST /api/calls — title and transcript
- GET /api/calls/{id} — transcript and report
- DELETE /api/calls/{id} — delete saved review
- POST /api/transcribe — optional multipart audio
- /docs — interactive API documentation

## Verification

    python -m unittest discover -s tests -v
    node --check web/app.js

## Production boundaries

Localhost reference MVP only. Requires authorization, consent, data retention controls, encrypted storage, authentication/RBAC, upload and compute limits, validated scoring, reliable speaker attribution and review workflow before production. SQLite stores transcripts and evidence in plaintext. Deletion is logical database deletion, not guaranteed forensic erasure. No external account connection, LLM analysis, automatic compliance determination, or verified sales outcome prediction is included. Use only consented recordings and follow applicable law.

## Contact & Collaboration

**Telegram:** [@Mukhtiarali_99](https://t.me/Mukhtiarali_99)

**Website:** [NextGen Tech Solutions](https://nextgentechdev.com)

MIT license — see LICENSE.
