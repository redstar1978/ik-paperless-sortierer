"""Minimaler OpenRouter-Client (nur Standardbibliothek)."""
import json, os, time, urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))


def _cfg():
    return json.load(open(os.environ.get("SORTIERER_CONFIG", os.path.join(HIER, "config.json")), encoding="utf-8"))


def _schluessel():
    return os.environ.get("OPENROUTER_KEY") or _cfg()["openrouter_key"]


def endpunkt():
    """OpenRouter oder jede andere OpenAI-kompatible Schnittstelle (config.json -> ki_endpunkt)."""
    try:
        return _cfg().get("ki_endpunkt") or "https://openrouter.ai/api/v1"
    except Exception:  # noqa: BLE001
        return "https://openrouter.ai/api/v1"


def chat(model, messages, schema=None, temperature=0, max_tokens=4000, timeout=300, retries=3, tools=None):
    """Schickt eine Anfrage an OpenRouter. Gibt (Text, Usage) zurück; mit tools die komplette Nachricht."""
    body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens, "usage": {"include": True}}
    if schema:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "result", "strict": True, "schema": schema}}
    if tools:
        body["tools"] = tools
    err = None
    for i in range(retries):
        try:
            r = urllib.request.Request(endpunkt().rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                       headers={"Authorization": "Bearer " + _schluessel(), "Content-Type": "application/json",
                                                "X-Title": "IK Sortierer"})
            d = json.load(urllib.request.urlopen(r, timeout=timeout))
            m = d["choices"][0]["message"]
            return (m if tools else m.get("content")), d.get("usage", {})
        except Exception as e:  # noqa: BLE001
            err = e
            try:
                err = e.read().decode()[:500]
            except Exception:  # noqa: BLE001
                pass
            time.sleep(3 * (i + 1))
    raise RuntimeError(str(err))
