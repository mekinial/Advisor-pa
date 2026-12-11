"""A pretend Telegram for the automatic Mac test (tests/mac_test.sh). Never used by a real PA.

It answers the Bot API calls the PA makes (getChat, getChatMember, createForumTopic, sendMessage, sendDocument…)
as if the adviser's private HQ group were set up correctly, and writes every call to a log so the test can check
what the PA tried to send. Nothing leaves the test machine.

  python tests/fake_telegram.py <port> <log.jsonl> [--members N] [--no-topics]
      --members N   pretend the HQ group has N members (the PA must refuse to post when N != 2)
      --no-topics   pretend Topics is off in HQ (the PA must refuse to post)
"""
import json, sys, re
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT, LOG = int(sys.argv[1]), sys.argv[2]
MEMBERS = int(sys.argv[sys.argv.index("--members") + 1]) if "--members" in sys.argv else 2
FORUM = "--no-topics" not in sys.argv
_next = {"topic": 100, "msg": 1}


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):  # keep the test output clean
        pass

    def do_POST(self):
        m = re.match(r"/bot[^/]+/(\w+)", self.path)
        method = m.group(1) if m else "?"
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        ctype = self.headers.get("Content-Type", "")
        params = {}
        if ctype.startswith("application/json"):
            try:
                params = json.loads(body or b"{}")
            except Exception:
                pass
        else:  # multipart upload: note the form field names and the size, not the file itself
            params = {"multipart_bytes": len(body), "fields": re.findall(rb'name="([^"]+)"', body)[:10]}
            params["fields"] = [x.decode() for x in params["fields"]]
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"method": method, "params": params}, ensure_ascii=False) + "\n")
        result = True
        if method == "getChatMemberCount":
            result = MEMBERS
        elif method == "getChatMember":
            result = {"status": "creator", "user": {"id": params.get("user_id")}}
        elif method == "getChat":
            result = {"id": params.get("chat_id"), "type": "supergroup", "is_forum": FORUM, "title": "HQ (test)"}
        elif method == "createForumTopic":
            _next["topic"] += 1
            result = {"message_thread_id": _next["topic"], "name": params.get("name")}
        elif method in ("sendMessage", "sendDocument", "sendPhoto", "editMessageText", "editMessageReplyMarkup"):
            _next["msg"] += 1
            result = {"message_id": _next["msg"], "chat": {"id": params.get("chat_id")}}
        elif method == "getMe":
            result = {"id": 999, "is_bot": True, "username": "pa_test_bot"}
        out = json.dumps({"ok": True, "result": result}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", PORT), Fake).serve_forever()
