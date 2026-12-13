# fde-padelup

Base LLM engine of a registration assistant for padel tournaments (PadelUp). It receives a player's WhatsApp message, decides the status of their pair's registration (`confirmed`, `rejected`, `under_review`, `missing_data` or `off_topic`) and returns an answer **validated with Pydantic**, with tokens, cost in USD and latency measured.

Pre-delivery 2 (PE2) of the Forward Deployed Engineer course. It comes from user story H1 of PE1.

## How to run it from a clean clone

Requirements: Python 3.11 or later and an Anthropic API key.

```bash
git clone https://github.com/njaume/fde-padelup.git && cd fde-padelup
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in ANTHROPIC_API_KEY (see variables below)
```

| Command | What it does |
|---|---|
| `python -m pytest` | Tests for the domain, the service and the controller. They do not use the API and cost nothing. |
| `python -m src.motor` | One example query against the real model. |
| `python -m scripts.measure` | The 5 queries in `data/test_queries.json`: prints every result, the measurement table and the averages. Saves `results/measurement.json`. |
| `python -m scripts.demo_errors` | Shows error handling: invalid output with retry, a real API error (invalid key) and invalid input. |

### Environment variables (`.env`)

| Variable | What it is |
|---|---|
| `ANTHROPIC_API_KEY` | Your API key. It is never committed (`.env` is in `.gitignore`). |
| `ANTHROPIC_MODEL` | Model to use. If empty: `claude-haiku-5-5`. |
| `PRICE_INPUT_USD_MTOK` | USD per million input tokens. If empty: `0.10`. |
| `PRICE_OUTPUT_USD_MTOK` | USD per million output tokens. If empty: `0.50`. |

The default prices are the ones Anthropic publishes for Claude Haiku 5.5 (prompts up to 100K tokens). If you change the model, update the prices too.

## Structure

```
fde-padelup/
├── README.md
├── requirements.txt
├── .env.example              variable names, no values
├── .gitignore                includes .env
├── prompts/
│   ├── system.md             model instructions (separate template)
│   └── user.md               per-query data ($variables)
├── data/
│   ├── ranking_mock.json     fictitious players
│   └── test_queries.json     the 5 queries of the measurement
├── src/
│   ├── motor.py              composition root: wires controller -> service -> repositories
│   ├── config.py             .env reading
│   ├── controllers/          registration_controller.py
│   ├── services/             registration_service.py
│   ├── repositories/         ranking (interface + mock) and LLM (interface + Anthropic)
│   └── domain/               models.py (the data contract), prompt_builder, player, pricing, errors, result
├── scripts/                  measure.py and demo_errors.py
└── tests/                    domain, service and controller tests
```

## Architecture

Classic layers: **controller -> service -> repository**, with the **domain** in the middle.
Arrows only go down; the domain depends on nothing.

```
WhatsApp message
      |
      v
CONTROLLER   validates the payload format (Input), calls the service, builds the response
      |
      v
SERVICE      the business process: prompt, model call, validation against Output,
      |      retry once, structured error, tokens / cost / latency
      v
REPOSITORIES RankingRepository (today a JSON mock, PE3: PadelUp) and
             LLMRepository (today the Anthropic API)

DOMAIN       Input, Output, Player, PromptBuilder, Pricing, LLMError, RegistrationResult
```

| Layer | Does | Does not |
|---|---|---|
| Controller | Entry point: checks the payload format and builds the final response | No business logic, never calls the model |
| Service | The registration process, retry and metering | Does not know where the message comes from, nor how the ranking is read or the model is called |
| Repository | Access to external data: the ranking and the language model | No business logic |
| Domain | The data contract, the rules and the prompt builder (what the prompt says is business knowledge; the PE2 contract lives here) | Depends on no other layer |

The service depends on the repository **interfaces** (`Protocol`), not on concrete classes. `src/motor.py` is the only place that chooses the implementations. To connect the real PadelUp (PE3), write a class with `get_player` and `list_players` and swap it there. The same goes for changing the model provider.

The prompt text lives outside the code (`prompts/`) so it can be versioned and compared without touching Python; `src/motor.py` loads the files and injects them into the domain's `PromptBuilder`. Errors are never exceptions for the caller: the response always has `ok` true or false.

## Data contract

`Input`: `message` (5 to 1000 characters), `role` (enum), `player_id` (pattern `J-000`), `tournament_id` (pattern `T-000`), `tournament_category` (enum 8va to 1ra).

`Output`: `status` (enum), `detected_players` (at most 2), `missing_fields` (enum), `player_reply` (10 to 500 characters), `requires_human`, `confidence` (0 to 1) and `reason`. There are also cross-field rules: `missing_data` requires saying what is missing, `under_review` requires `requires_human=true`, etc.

## What happens when the output does not validate

1. The field that failed and why is logged.
2. It retries **once**, telling the model the error.
3. If it fails again, a structured error is returned (`type: invalid_output`, with the failed fields). No made-up answer.
4. API errors (rate limit, connection, timeout, invalid key) are captured and returned as `type: api_error` with their subtype.

## Delivery

The `pe2` tag marks the delivered version:

```bash
git tag pe2 && git push origin main --tags
```
