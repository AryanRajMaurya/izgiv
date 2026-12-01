"""Channel bridge: Unipile REST, with a mock that mirrors the same interface."""
import json

from . import store, transport


class Unipile:
    def __init__(self, cfg):
        self.base = cfg.get("UNIPILE_BASE", "").rstrip("/")
        self.key = cfg.get("UNIPILE_KEY", "")

    def _headers(self):
        if not self.key:
            raise RuntimeError("UNIPILE_KEY is not set")
        return {"X-API-KEY": self.key, "Content-Type": "application/json",
                "Accept": "application/json"}

    def call(self, method, path, body=None):
        url = self.base + path
        if method == "GET":
            return transport.get_json(url, headers=self._headers(), timeout=30, retries=2)
        return transport.post_json(url, body or {}, headers=self._headers(), timeout=30, retries=2)

    def accounts(self):
        return self.call("GET", "/accounts")

    def chats(self, limit):
        d = self.call("GET", "/chats?limit=%d" % limit)
        return d.get("items", d if isinstance(d, list) else [])

    def messages(self, chat_id, limit=20):
        d = self.call("GET", "/chats/%s/messages?limit=%d" % (chat_id, limit))
        return d.get("items", d if isinstance(d, list) else [])

    def send(self, chat_id, text):
        return self.call("POST", "/chats/%s/messages" % chat_id, {"text": text})

    def connect_url(self, provider):
        return self.call("POST", "/auth/link", {"provider": provider})


class MockBridge:
    """Local stand-in so the whole harness is testable without credentials."""
    def __init__(self, cfg):
        self.sent = []

    def accounts(self):
        return {"items": [{"provider": "linkedin", "status": "connected", "name": "mock-li"},
                          {"provider": "whatsapp", "status": "connected", "name": "mock-wa"}]}

    def chats(self, limit):
        return [{"id": "c1", "name": "Acme Corp", "provider": "linkedin"},
                {"id": "c2", "name": "Jane (WhatsApp)", "provider": "whatsapp"}]

    def messages(self, chat_id, limit=20):
        return [{"id": "m-%s-1" % chat_id, "text": "Hi, are you available for a call next week?",
                 "sender": "Jane", "timestamp": store.now()}]

    def send(self, chat_id, text):
        self.sent.append((chat_id, text))
        return {"status": "sent", "chat_id": chat_id}

    def connect_url(self, provider):
        return {"url": "https://mock.invalid/auth/%s" % provider}


def bridge(cfg):
    if cfg.get("MOCK") == "1" or not cfg.get("UNIPILE_KEY"):
        return MockBridge(cfg)
    return Unipile(cfg)


def poll(cfg):
    """Pull recent conversations into the store. Returns count of new messages."""
    b = bridge(cfg)
    conn = store.connect()
    new = 0
    for chat in b.chats(25):
        for m in b.messages(chat["id"]):
            mid = str(m.get("id") or (chat["id"] + ":" + str(m.get("timestamp"))))
            cur = conn.execute(
                "INSERT OR IGNORE INTO messages(id,channel,chat_id,sender,text,ts,handled) "
                "VALUES(?,?,?,?,?,?,0)",
                (mid, chat.get("provider", "?"), chat["id"],
                 str(m.get("sender") or m.get("from") or ""),
                 str(m.get("text") or m.get("content") or ""),
                 str(m.get("timestamp") or store.now())))
            new += cur.rowcount
    conn.commit()
    conn.close()
    store.log("poll", "%d new" % new)
    return new


def send(cfg, chat_id, text):
    out = bridge(cfg).send(chat_id, text)
    store.log("send", "%s: %s" % (chat_id, text[:120]))
    return json.dumps(out, ensure_ascii=False)


def list_conversations(cfg, limit=20):
    b = bridge(cfg)
    rows = []
    for chat in b.chats(limit):
        msgs = b.messages(chat["id"], 1)
        last = msgs[0].get("text", "") if msgs else ""
        rows.append("- %s | %s | %s" % (chat["id"], chat.get("name", "?"),
                                        last[:100].replace("\n", " ")))
    return "\n".join(rows) or "no conversations"
