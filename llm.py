import json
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


def parse_text_tool_calls(text, tool_names):
    """Find tool calls written as JSON inside the text, e.g. {"name": "cpu_scheduling", "parameters": {...}}."""
    calls, decoder, i = [], json.JSONDecoder(), 0
    while (i := text.find("{", i)) != -1:
        try:
            obj, end = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(obj, dict) and obj.get("name") in tool_names:
            args = obj.get("parameters", obj.get("arguments", {}))
            if isinstance(args, dict):
                calls.append({"id": f"text-{len(calls)}", "name": obj["name"], "args": args})
        i = end
    return calls


class ChatSession:
    """A conversation in which the LLM may call tools (used by the agent).

    step() returns (text, tool_calls); each call is {"id", "name", "args"}.
    Works with Ollama (models with tool support, e.g. llama3.1, qwen2.5) and Claude.
    """

    def __init__(self, system, tools):
        self.system, self.tools, self.messages = system, tools, []

    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})

    def add_assistant(self, text):
        self.messages.append({"role": "assistant", "content": text})

    def step(self, use_tools=True):
        if config.LLM_PROVIDER == "anthropic":
            import anthropic
            client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            kwargs = {"tools": [{"name": t["name"], "description": t["description"],
                                 "input_schema": t["parameters"]} for t in self.tools]} if use_tools else {}
            msg = client.messages.create(model=config.ANTHROPIC_MODEL, max_tokens=2000,
                                         system=self.system, messages=self.messages, **kwargs)
            self.messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in msg.content]})
            text = "".join(b.text for b in msg.content if b.type == "text")
            calls = [{"id": b.id, "name": b.name, "args": b.input} for b in msg.content if b.type == "tool_use"]
            return text, calls

        body = {"model": config.OLLAMA_MODEL, "stream": False,
                "messages": [{"role": "system", "content": self.system}] + self.messages}
        if use_tools:
            body["tools"] = [{"type": "function", "function": t} for t in self.tools]
        resp = requests.post("http://localhost:11434/api/chat", timeout=300, json=body)
        resp.raise_for_status()
        msg = resp.json()["message"]
        self.messages.append(msg)
        calls = []
        for i, c in enumerate(msg.get("tool_calls") or []):
            args = c["function"].get("arguments") or {}
            if isinstance(args, str):             # some models send arguments as a JSON string
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            calls.append({"id": str(i), "name": c["function"]["name"], "args": args})
        text = msg.get("content") or ""
        if use_tools and not calls:                   # small models sometimes WRITE the call as text instead
            calls = parse_text_tool_calls(text, {t["name"] for t in self.tools})
            if calls:
                msg["tool_calls"] = [{"function": {"name": c["name"], "arguments": c["args"]}} for c in calls]
                msg["content"] = ""                   # drop any results the model made up after the call
                text = ""
        return text, calls

    def add_tool_results(self, results):
        """results: [(call, text), ...] for the calls returned by the last step()."""
        if config.LLM_PROVIDER == "anthropic":
            self.messages.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": c["id"], "content": text} for c, text in results]})
        else:
            for c, text in results:
                self.messages.append({"role": "tool", "content": text, "tool_name": c["name"]})