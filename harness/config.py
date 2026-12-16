"""Configuration: .env loading, provider registry, budgets."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# IZGIV_ENV lets a caller point the loader at another .env. It exists so the
# integration suite can run the *real* CLI against a throwaway home instead of
# mutating the developer's config; it is read once at import and never used to
# relax a safety default.
ENV_PATH = os.environ.get("IZGIV_ENV") or os.path.join(HERE, ".env")

DEFAULTS = {
    # channels
    "UNIPILE_BASE": "https://api1.unipile.com:13111/api/v2",
    "UNIPILE_KEY": "",
    # models
    "MODEL_PROVIDERS": "openai,anthropic,groq,deepseek,openrouter,hf,ollama,gemini,custom",
    "MODEL_REPLY": "auto",
    "MODEL_RESEARCH": "auto",
    "CUSTOM_BASE": "", "CUSTOM_MODEL": "", "CUSTOM_KEY": "",
    "LLM_PROVIDER": "anthropic",
    "LLM_BASE": "https://api.anthropic.com/v1",
    "LLM_MODEL": "claude-sonnet-4-5",
    "LLM_KEY": "",
    # budgets / guardrails
    "MAX_STEPS": "8",
    "MAX_SECONDS": "180",
    "MAX_TOOL_CALLS": "16",
    "MODEL_RETRIES": "2",
    "RESULT_CHARS": "4000",
    # behaviour
    "AUTO_SEND": "0",
    "FOLLOWUP_HOURS": "48",
    "WEBHOOK_PORT": "8765",
    "BIND": "127.0.0.1",
    "LOG_LEVEL": "info",
    "CHROME_BIN": "",
    "CHROME_TIMEOUT": "40",
    "IZGIV_MODE": "cli",
    "PORT": "",
    "RENDER_EXTERNAL_URL": "",
    "SELF_PING_URL": "",
    "SELF_PING_INTERVAL_S": "600",
    "DASHBOARD_PASSWORD": "",
    "AUTH_TOKEN": "",
    "SESSION_SECRET": "",
    "TASK_WORKER": "1",
    "WITH_VOICE": "0",
    "LIVEKIT_URL": "",
    "LIVEKIT_API_KEY": "",
    "LIVEKIT_API_SECRET": "",
    "FILE_ROOT": ".",
    "MOCK": "0",
}

PROVIDERS = {
    "anthropic": {"base": "https://api.anthropic.com/v1", "model": "claude-sonnet-4-5", "env": "ANTHROPIC_API_KEY", "kind": "anthropic"},
    "openai": {"base": "https://api.openai.com/v1", "model": "gpt-4o-mini", "env": "OPENAI_API_KEY", "kind": "openai"},
    "groq": {"base": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile", "env": "GROQ_API_KEY", "kind": "openai"},
    "deepseek": {"base": "https://api.deepseek.com/v1", "model": "deepseek-chat", "env": "DEEPSEEK_API_KEY", "kind": "openai"},
    "openrouter": {"base": "https://openrouter.ai/api/v1", "model": "openai/gpt-4o-mini", "env": "OPENROUTER_API_KEY", "kind": "openai"},
    "hf": {"base": "https://router.huggingface.co/v1", "model": "meta-llama/Llama-3.1-8B-Instruct", "env": "HF_TOKEN", "kind": "openai"},
    "ollama": {"base": "http://127.0.0.1:11434/v1", "model": "llama3.2", "env": "", "kind": "openai"},
    "lmstudio": {"base": "http://127.0.0.1:1234/v1", "model": "local-model", "env": "", "kind": "openai"},
    "llamacpp": {"base": "http://127.0.0.1:8080/v1", "model": "local-model", "env": "", "kind": "openai"},
    # Keyless lane: no credential at all. Availability is egress-dependent --
    # a 429 from one IP is a quota wall, not a dead model. Listing is public.
    "opencode": {"base": "https://opencode.ai/inference/v1", "model": "deepseek-v4.1-flash-free", "env": "", "kind": "openai"},
    # Free-tier with a key (account-scoped quota, so independent of egress).
    "nvidia_nim": {"base": "https://integrate.api.nvidia.com/v1", "model": "nvidia/nemotron-3.5-lightning-30b-a3b", "env": "NVIDIA_NIM_API_KEY", "kind": "openai"},
    "kilo": {"base": "https://ai-gateway.kilo.ai/api/v1", "model": "kilo-auto/free", "env": "KILO_API_KEY", "kind": "openai"},
    "cloudflare": {"base": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1", "model": "@cf/meta/llama-3.1-8b-instruct-fp8-fast", "env": "CLOUDFLARE_API_TOKEN", "kind": "openai"},
    "gemini": {"base": "https://generativelanguage.googleapis.com/v1beta", "model": "gemini-2.0-flash", "env": "GOOGLE_API_KEY", "kind": "gemini"},
    "custom": {"base": "", "model": "", "env": "", "kind": "openai"},
}


def load():
    cfg = dict(DEFAULTS)
    if os.path.exists(ENV_PATH):
        for raw in open(ENV_PATH):
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    # explicit env wins (allows one-off overrides and tests)
    known = set(cfg) | set(PROVIDERS)
    known |= {n.upper() + s for n in PROVIDERS for s in ("_BASE", "_MODEL", "_KEY")}
    for k in known:
        if k in os.environ:
            cfg[k] = os.environ[k]
    # map conventional env vars (OPENAI_API_KEY ...) onto provider slots
    for name, p in PROVIDERS.items():
        env = p.get("env")
        if env and os.environ.get(env):
            cfg[name] = os.environ[env]
    return cfg


def provider(cfg, name):
    """Resolve one provider preset with overrides applied."""
    spec = PROVIDERS.get(name)
    if not spec:
        return None
    p = dict(spec)
    p["key"] = cfg.get(name.upper() + "_KEY") or cfg.get(name, "") or ""
    p["base"] = cfg.get(name.upper() + "_BASE", p["base"])
    p["model"] = cfg.get(name.upper() + "_MODEL", p["model"])
    p["name"] = name
    return p


def keyless():
    """Providers that need no credential, so the chain must not drop them.

    Local servers and the keyless lane are real candidates even with no key
    set. Keeping this as a list rather than inlining names in `chain()` means a
    new keyless source cannot be forgotten here and silently disappear.
    """
    return ("ollama", "lmstudio", "llamacpp", "opencode", "custom")


def chain(cfg, role="research"):
    """Ordered provider list for a role. First that answers wins."""
    preferred = cfg.get("MODEL_REPLY" if role == "reply" else "MODEL_RESEARCH", "auto")
    # a caller may pass a partial config (tests, embedded use); never KeyError
    providers = cfg.get("MODEL_PROVIDERS") or DEFAULTS["MODEL_PROVIDERS"]
    order = [x.strip() for x in providers.split(",") if x.strip()]
    if cfg.get("LLM_KEY"):
        return [{"kind": cfg["LLM_PROVIDER"].lower(), "base": cfg["LLM_BASE"],
                 "model": cfg["LLM_MODEL"], "key": cfg["LLM_KEY"], "name": "fixed"}]
    if preferred != "auto" and preferred in order:
        order = [preferred] + [n for n in order if n != preferred]
    out = []
    for name in order:
        p = provider(cfg, name)
        if not p or not p["base"]:
            continue
        if not p["key"] and name not in keyless():
            continue
        out.append(p)
    return out
