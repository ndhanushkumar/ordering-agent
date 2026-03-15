import os
from dotenv import load_dotenv

load_dotenv()

ENV = os.getenv("ENV", "dev")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPEN_ROUTER_KEY = os.getenv("OPEN_ROUTER_KEY")

# ENV options:
# dev         → meta-llama/llama-3.3-70b-instruct:free via OpenRouter ✅ default
# groq        → gemma2-9b-it (15k TPM free)
# gemini      → gemini-2.0-flash (1M TPM, 1500 RPD free)
# production  → gemini-2.5-flash-lite (requires billing)


def get_llm():
    if ENV == "production":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model="gemini-3.1-flash-lite-preview",
            google_api_key=GOOGLE_API_KEY,
        )
    elif ENV == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "gemma2-9b-it"),
            api_key=GROQ_API_KEY,
        )
    elif ENV == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model="gemini-3.1-flash-lite-preview",
            google_api_key=GOOGLE_API_KEY,
        )
    else:
        # Default dev: Gemini 2.0 Flash — new API key, 1500 RPD, 1M TPM free
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model="gemini-3.1-flash-lite-preview",
            google_api_key=GOOGLE_API_KEY,
        )
