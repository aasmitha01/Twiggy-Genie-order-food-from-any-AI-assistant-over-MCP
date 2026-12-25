# Twiggy Genie — AI-Powered Food Concierge & Ordering Platform

Twiggy Genie is an AI-powered food-ordering assistant that lets users discover restaurants, browse menus, manage carts, and place orders through natural conversation. Built with **Gemini (`gemini-3.5-flash-lite`)**, **FastAPI**, **SQLite / SQLAlchemy**, and **FastMCP**, it exposes all commerce operations as typed MCP tools at `/mcp` and pairs them with a custom **Bean & Bloom** web interface.

## Key Features
- **Smart AI Assistant:** Uses `gemini-3.5-flash-lite` with tool calling, multi-turn conversation handling, clarifying questions for ambiguous requests, and automatic retries for transient service errors.
- **MCP Tool Integration (`/mcp`):** Exposes 8 typed tools over Streamable HTTP via `FastMCP` (`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`), verified live with **MCP Inspector v2.13.0** (`134ms` tool execution).
- **Dietary & Allergen Safety (In Code):** Deterministically enforces vegetarian, Jain, and eggetarian diets, blocks allergen conflicts (peanuts, dairy, soy, etc.), rejects closed-restaurant orders, requires re-confirmation above ₹2,000, handles unavailable menu items, and resists prompt injection embedded in restaurant descriptions.
- **Confirmation-Gated Checkout:** Requires `preview_order` to generate a unique, unexpired `CONF-XXXXXXXX` confirmation ID before `place_order` can execute.
- **Isolated Multi-User Support:** Secures every user session with Bearer tokens (`twg_...`) issued through `POST /api/eval/token`, keeping carts, previews, and orders strictly isolated per user.
- **Bean & Bloom Frontend:** Custom nature-inspired web UI (cream, forest green, caramel) with live cart updates, session controls, clean plain-text replies, and expandable tool-call traces.

## Bonus Features
- **Hinglish Support:** Automatically detects Hinglish (Hindi in Latin script) and responds naturally while keeping dish names, prices (`₹`), allergens, and `CONF-...` IDs exact.
- **Time-of-Day & Weather-Aware Suggestions:** Uses `backend/app/context_helper.py` with IST time and the free Open-Meteo API to suggest meal-appropriate and weather-matched dishes without overriding diet or allergen guardrails.
- **Voice Ordering (Speech In & Out):** Hands-free ordering via the browser's Web Speech API (`SpeechRecognition` mic input + `speechSynthesis` voice replies with a toggle button).
- **Group Orders (Shared Link):** Create a shared `GRP-XXXXXX` link (`POST /api/group/create`) so friends opening `?group=GRP-XXXXXX` can add/remove their own items into a shared group cart with live total calculation.

## Project Architecture
```text
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, REST APIs, group router, and FastMCP mount (/mcp)
│   │   ├── agent.py           # Gemini agent loop, Hinglish/context prompts, retries & tool dispatch
│   │   ├── context_helper.py  # IST time-of-day and Open-Meteo live weather context
│   │   ├── group_orders.py    # Shared-link group order API (/api/group/*)
│   │   ├── mcp_server.py      # 8 typed MCP tools over Streamable HTTP
│   │   ├── services.py        # Ordering logic, ETA, lifecycle & safety guardrails
│   │   ├── models.py          # SQLAlchemy ORM database models
│   │   └── database.py        # SQLite connection and session handling
│   └── requirements.txt
├── data/                      # Seed dataset (120 restaurants, 3,000 dishes, 40 intents)
├── evals/
│   ├── run_evals.py           # End-to-end evaluation harness across 25 user intents
│   └── eval_results.json      # Saved evaluation traces and benchmark metrics
├── frontend/                  # Bean & Bloom web interface (with Voice & Group Orders UI)
├── .env.example               # Environment variable template (no secrets)
├── .gitignore
├── ARCHITECTURE.md            # System diagram, data model, and design trade-offs
└── README.md
