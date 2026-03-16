# Ordering Agent — Multi-Agent AI System

A production-ready multi-agent ordering system built with LangGraph, LangChain MCP Adapters, and Spring Boot microservices.

## Architecture

```
User
  ↓
Orchestrator Agent (LangGraph)
  ├── Inventory Agent  → SAP Inventory MCP  → sap-inventory-service  (7073)
  ├── Cart Agent       → Cart MCP           → shopping-cart-service  (7070)
  └── Ordering Agent   → Ordering MCP       → ordering-service       (7071)
                                                    ↓ internally calls
                                              payment-service        (7072)
```

## Prerequisites

- Python 3.11+
- MongoDB running on `localhost:27017`
- All 4 Spring Boot microservices running (see below)
- All 3 MCP servers set up (see below)

## Microservices (start these first)

| Service | Repo | Port |
|---|---|---|
| SAP Inventory | [sap-inventory-service](https://github.com/ndhanushkumar/sap-inventory-service) | 7073 |
| Shopping Cart | [shopping-cart-services](https://github.com/ndhanushkumar/shopping-cart-services) | 7070 |
| Payment | [payment-services](https://github.com/ndhanushkumar/payment-services) | 7072 |
| Ordering | [ordering-services](https://github.com/ndhanushkumar/ordering-services) | 7071 |

## MCP Servers (set up these next)

| MCP Server | Repo |
|---|---|
| SAP Inventory MCP | [sap-inventory-mcp](https://github.com/ndhanushkumar/sap-inventory-mcp) |
| Shopping Cart MCP | [shopping-cart-mcp](https://github.com/ndhanushkumar/shopping-cart-mcp) |
| Ordering MCP | [ordering-mcp](https://github.com/ndhanushkumar/ordering-mcp) |

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/ndhanushkumar/ordering-agent.git
cd ordering-agent
```

### 2. Create virtual environment
```bash
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment
```bash
cp .env.example .env
```
Edit `.env` and fill in your API keys:
```env
GOOGLE_API_KEY=your_gemini_api_key       # from aistudio.google.com
OPEN_ROUTER_KEY=your_openrouter_key      # from openrouter.ai (optional)
GROQ_API_KEY=your_groq_key               # from console.groq.com (optional)
LANGCHAIN_API_KEY=your_langsmith_key     # from smith.langchain.com (optional, for tracing)
ENV=gemini                               # gemini | dev | groq | production
```

### 5. Update MCP server paths
In `tools/inventory_tools.py`, `tools/cart_tools.py`, `tools/ordering_tools.py` — update the `command` paths to point to your local MCP server venvs:
```python
"command": "/your/path/to/sap-inventory-mcp/venv/bin/python"
```

### 6. Run
```bash
# CLI mode
python main.py

# API mode
python api.py  # runs on http://localhost:8000
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/query` | Send a message to the agent |
| POST | `/resume` | Resume after human-in-the-loop approval |
| GET | `/health` | Health check |

### Example
```bash
# Send a query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"message": "What products do you have?"}'

# Resume after approval
curl -X POST http://localhost:8000/resume \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": "abc-123", "decision": "approve"}'
```

## Features

- **Multi-agent routing** — Orchestrator delegates to specialist agents
- **MCP integration** — Connects Python agents to Java microservices
- **Human-in-the-loop** — Approval gates on order placement and payment
- **Conversation memory** — Thread-based persistence via LangGraph checkpointer
- **Multi-turn support** — Pass `conversation_id` to continue conversations
- **Policy RAG** — Local FAISS retrieval over `knowledge/*.md` for shipping/return/refund/payment FAQs

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GOOGLE_API_KEY` | Yes (if ENV=gemini) | Gemini API key |
| `OPEN_ROUTER_KEY` | Yes (if ENV=dev) | OpenRouter API key |
| `GROQ_API_KEY` | Yes (if ENV=groq) | Groq API key |
| `LANGCHAIN_API_KEY` | No | LangSmith tracing |
| `ENV` | Yes | Model to use: `gemini`, `dev`, `groq`, `production` |

## Tech Stack

- **LangGraph** — Agent orchestration and state management
- **LangChain** — LLM integration and tool calling
- **LangChain MCP Adapters** — MCP client for Python agents
- **FastMCP** — MCP server framework
- **FastAPI** — REST API layer
- **Google Gemini / OpenRouter / Groq** — LLM providers
