import os

import requests

import config


def ask_llm(system, prompt):
    """Send a prompt to the chosen LLM and return its text reply."""
    if config.LLM_PROVIDER == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        msg = client.messages.create(
            model=config.ANTHROPIC_MODEL, max_tokens=1500, system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        return msg.content[0].text

    # default: Ollama running on your own computer
    resp = requests.post("http://localhost:11434/api/chat", timeout=300, json={
        "model": config.OLLAMA_MODEL, "stream": False,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
    })
    resp.raise_for_status()
    return resp.json()["message"]["content"]
