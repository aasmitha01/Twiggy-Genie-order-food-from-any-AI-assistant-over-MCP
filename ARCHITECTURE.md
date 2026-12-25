# Twiggy Genie — System Architecture

## 1. High-Level Architecture


+-----------------------+       +------------------------------------------+
|  Bean & Bloom Web UI  |       |  External MCP Client                     |
|  (Chat, Live Cart,    |       |  (MCP Inspector / Claude Desktop / Test) |
|   Tool Call Traces)   |       +--------------------+---------------------+
+-----------+-----------+                            |
            | HTTP (Bearer twg_...)                  | Streamable HTTP (/mcp)
            v                                        v
+--------------------------------------------------------------------------+
|                     FastAPI Backend (app/main.py)                        |
|  - REST API: /api/eval/token, /api/restaurants, /api/cart, /api/orders   |
|  - Agent Endpoint: /api/chat  --->  app/agent.py (gemini-3.5-flash-lite) |
|  - FastMCP Mount: /mcp        --->  app/mcp_server.py (8 typed tools)    |
+-------------------------------------+------------------------------------+
                                      |
                                      v
+--------------------------------------------------------------------------+
|              Commerce & Guardrail Services (app/services.py)             |
|  - Diet filtering (veg, jain, eggetarian, nonveg)                        |
|  - Allergen blocking (peanut, dairy, soy, etc.)                          |
|  - Closed-restaurant check & high-value (> INR 2,000) confirmation       |
|  - Confirmation-gated checkout: preview_order (CONF-...) -> place_order  |
|  - Order lifecycle simulator (PLACED -> ... -> DELIVERED)                |
+-------------------------------------+------------------------------------+
                                      |
                                      v
+--------------------------------------------------------------------------+
|                  SQLite Database (SQLAlchemy ORM)                        |
|  Users | Restaurants | Dishes | CartItems | OrderPreviews | Orders       |
+--------------------------------------------------------------------------+
