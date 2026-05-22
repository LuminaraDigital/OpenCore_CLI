# Remote Ollama on a VPS

Luminara talks to [Ollama](https://github.com/ollama/ollama) over HTTP. Your desktop app and backend use **`OLLAMA_HOST`** as the **API root** (no `/v1` suffix).

## Quick setup

### 1. On the VPS (Ubuntu)

```bash
curl -fsSL https://raw.githubusercontent.com/LuminaraDigital/OpenCore_CLI/main/deploy/install_ollama_vps.sh | sudo bash
```

Or from a cloned repo:

```bash
sudo bash deploy/install_ollama_vps.sh
```

This installs Ollama, sets `OLLAMA_HOST=0.0.0.0:11434`, restarts the service, and optionally pulls a tool-capable model.

Open the cloud firewall for **TCP 11434** if clients are not on the same LAN:

```bash
OPEN_FIREWALL=1 sudo -E bash deploy/install_ollama_vps.sh
```

### 2. On your desktop

**Settings → Ollama (local or VPS)** — enter `http://YOUR_VPS_IP:11434`, click **Test connection**, then **Save & restart backend**.

Or edit `~/.luminara/.env`:

```env
OLLAMA_HOST=http://YOUR_VPS_IP:11434
LUMINARA_COPILOT_PREFER_OLLAMA=1
LUMINARA_COPILOT_OLLAMA_MODEL=wesjos/Qwen3-4B-toolcall:q4_k_m
```

### 3. Verify

```bash
curl http://YOUR_VPS_IP:11434/api/tags
```

Backend probe (with API running):

```bash
curl "http://127.0.0.1:8742/diagnostics/ollama-probe?host=http://YOUR_VPS_IP:11434"
```

## Common mistakes (HTTP 405)

| Wrong | Right |
|-------|--------|
| `http://vps:11434/api/chat/completions` | `http://vps:11434` |
| `http://vps:11434/v1` | `http://vps:11434` |
| `OPENAI_ENDPOINT=.../api/chat` in browser-use | `OLLAMA_HOST=http://vps:11434` in Luminara |

Luminara appends `/v1` internally for the Hermes OpenAI-compatible client.

## OLOL cluster (optional)

[OLOL](https://github.com/K2/olol) load-balances multiple Ollama workers behind one HTTP API (often port **8000**).

```bash
pip install "olol[proxy]"
olol proxy --host 0.0.0.0 --port 8000 --discovery
```

Then set:

```env
OLLAMA_HOST=http://YOUR_VPS_IP:8000
```

## Security

- Prefer VPN or SSH tunnel over exposing `11434` on the public internet.
- If you must expose it, restrict source IPs in your cloud security group.
- Do not commit VPS IPs or API keys to git.

## References

- [Ollama](https://github.com/ollama/ollama)
- [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)
- [OLOL](https://github.com/K2/olol)
- [browser-use #1500](https://github.com/browser-use/browser-use/discussions/1500) — wrong `/api/chat/completions` base URL
