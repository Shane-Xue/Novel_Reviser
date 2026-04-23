# Novel Reviser

LLM-first article review web app for article and novel-style drafts.

## Overview

- Runtime config in `config/runtime.json`
- Editable rubric config in `criteria/review_criteria.json`
- Editable prompt template in `criteria/review_prompt.txt`
- Modular server code in `server/`
- Password login backed by `auth/users.json`
- Per-user provider settings backed by `auth/llm_settings.json`
- Browser UI with score bars, radar chart, findings, and revision sheet
- Review output follows the language of the submitted draft

## Run

Initialize local state files first:

```bash
python scripts/init_local_state.py
```

Then start the app:

```bash
python app.py
```

Then open the host and port configured in `config/runtime.json`.

## Runtime Config

Edit local `config/runtime.json` to change deployment-facing values without touching Python code.

Current runtime knobs include:

- server bind host
- server port
- IPv6 dual-stack preference
- IPv4 fallback host
- session secret
- default provider base URL
- default model
- default API key
- heuristic fallback default

Example:

```json
{
  "server": {
    "host": "::",
    "port": 8000,
    "prefer_dual_stack": true,
    "ipv4_fallback_host": "127.0.0.1"
  },
  "auth": {
    "session_secret": "change-this-session-secret"
  },
  "llm": {
    "default_base_url": "https://api.openai.com/v1",
    "default_model": "gpt-4.1-mini",
    "default_api_key": "",
    "allow_heuristic_fallback": false
  }
}
```

Environment variables still override the file when needed:

```bash
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4.1-mini
OPENAI_BASE_URL=https://api.openai.com/v1
SESSION_SECRET=replace-this-with-a-long-random-string
HOST=::
PORT=8000
PREFER_DUAL_STACK=1
ALLOW_HEURISTIC_FALLBACK=1
```

## Local Sensitive Files

The repository now keeps only safe template files:

- `auth/users_template.json`
- `auth/llm_settings_template.json`
- `config/runtime_template.json`

Real local files are generated separately and ignored by `.gitignore`:

- `auth/users.json`
- `auth/llm_settings.json`
- `config/runtime.json`

To create them from the templates:

```bash
python scripts/init_local_state.py
```

To overwrite existing local files from templates:

```bash
python scripts/init_local_state.py --force
```

## Authentication

Users are stored in `auth/users.json` as salted PBKDF2 hashes.

Create or replace a normal user:

```bash
python scripts/create_user.py yourname yourpassword
```

Set a role explicitly:

```bash
python scripts/create_user.py yourname yourpassword owner
```

## Expiring Guest Accounts

You can create time-limited accounts so guest access expires automatically.

Usage:

```bash
python scripts/create_user.py <username> <password> [role] [expiry]
```

Expiry examples:

- `30m`
- `12h`
- `2d`
- `2026-04-24T12:00:00Z`
- `none`

Examples:

```bash
python scripts/create_user.py guest1 temporary-pass guest 1d
python scripts/create_user.py guest2 temporary-pass guest 12h
python scripts/create_user.py guest3 temporary-pass guest 2026-04-24T12:00:00Z
```

How it works:

- expired accounts cannot log in
- already logged-in expired accounts lose access on later requests
- you do not need to manually delete expired guest accounts for them to stop working

## Provider Settings

After logging in, open `Provider Settings` in the app header to set:

- OpenAI-compatible base URL
- model name
- API key

These settings are stored per user in `auth/llm_settings.json`.

Notes:

- the saved API key is not sent back to the browser after it is stored
- leaving the API key field blank keeps the existing saved key
- review requests use the logged-in user’s saved provider settings

## Language Behavior

The app tries to keep review output in the same language as the submitted draft.

Current behavior:

- the LLM prompt explicitly tells the model to answer in the draft’s language
- the heuristic fallback also switches between English and Chinese output
- JSON field names stay fixed in English because the schema depends on them

## Editing Review Logic

Update `criteria/review_criteria.json` to change:

- review workflow
- scoring dimensions
- weights
- expected JSON response shape

Update `criteria/review_prompt.txt` to change the LLM prompt wording without touching server code.

## Connection Logging

The server prints a console line every time a new inbound connection is accepted.

Example:

```text
Inbound connection established from 127.0.0.1:6405
```

## Restart Behavior

This server does not currently support hot reload or in-place restart.

To apply code changes, stop the process and start it again:

```bash
python app.py
```

If you want automatic reload during development, that should be added as a separate dev runner rather than assumed from the current server.
