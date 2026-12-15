"""Thin wrapper around a local Ollama model."""
import os

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")


def call_llm(prompt: str, system: str = "") -> str:
    """Invoke the Ollama model and return its text response."""
    import ollama  # imported lazily so tests can run without Ollama installed

    client = ollama.Client(host=OLLAMA_HOST)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    response = client.chat(model=OLLAMA_MODEL, messages=messages)
    return response["message"]["content"].strip()
