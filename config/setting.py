import os
from dotenv import load_dotenv

load_dotenv()

ENV = os.getenv("ENV", "dev")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPEN_ROUTER_KEY = os.getenv("OPEN_ROUTER_KEY")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/text-embedding-004")

# ENV options:
# dev         → meta-llama/llama-3.3-70b-instruct:free via OpenRouter ✅ default
# groq        → gemma2-9b-it (15k TPM free)
# gemini      → gemini-2.0-flash (1M TPM, 1500 RPD free)
# production  → gemini-2.5-flash-lite (requires billing)


def get_llm():
    from langchain_ollama import ChatOllama
    return ChatOllama(
        model="gpt-oss:120b-cloud"
    )


def get_embeddings():
    """Return embeddings used by the local knowledge RAG index."""
    if not GOOGLE_API_KEY:
        raise EnvironmentError(
            "GOOGLE_API_KEY is required for RAG embeddings. "
            "Set GOOGLE_API_KEY and optionally EMBEDDING_MODEL in .env."
        )

    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001",
        google_api_key=GOOGLE_API_KEY,
    )
