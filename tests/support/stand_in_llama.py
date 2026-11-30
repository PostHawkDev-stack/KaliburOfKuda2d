# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A stand-in for llama-server, for the checks: it takes the same options, listens on this computer only, wants
the same key, and answers the two pages KaliburForge uses. Its answers are fixed: a job sheet when asked for one
(with a tag the rules must take out), boxes when asked to point. Needs nothing but Python.

    --fail      stop at once with a reason, as a model that cannot be loaded does
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

SHEET = {"subject": "1girl", "hair": ["long hair", "brown hair"], "eyes": ["green eyes"], "features": ["cat ears"],
         "outfit": ["blue shirt", "Toddler"], "extras": [], "framing": "upper body", "notes": "The sketch was clear."}
BOXES = [{"bbox_2d": [530, 360, 630, 420], "label": "right eye"}, {"bbox_2d": [370, 360, 470, 420], "label": "left eye"},
         {"bbox_2d": [460, 440, 540, 475], "label": "mouth"}, {"bbox_2d": [0, 0, 1000, 1000], "label": "character"}]


def option(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    if "--fail" in sys.argv:
        print("error: failed to load model (the stand-in was told to fail)")
        return 1
    key, port = option("--api-key", ""), int(option("--port", "0"))
    print("stand-in llama-server: loading", option("-m"), "vision", option("--mmproj"), flush=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _answer(self, code, body):
            data = json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._answer(200, {"status": "ok"}) if self.path == "/health" else self._answer(404, {})

        def do_POST(self):
            if self.headers.get("Authorization") != f"Bearer {key}":
                return self._answer(401, {"error": "wrong key"})
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
            content = body["messages"][-1]["content"]
            text = " ".join(part.get("text", "") for part in content if part.get("type") == "text")
            pictures = sum(1 for part in content if part.get("type") == "image_url")
            if "Locate" in text:
                answer = "```json\n" + json.dumps(BOXES) + "\n```"
            elif "changed" in text:
                sheet = dict(SHEET, hair=["short hair", "brown hair"], notes=f"Mended, having seen {pictures} picture(s).")
                answer = json.dumps(sheet)
            else:
                answer = json.dumps(dict(SHEET, notes=f"Seen {pictures} picture(s). Shape asked: "
                                                      f"{'response_format' in body}."))
            self._answer(200, {"choices": [{"message": {"role": "assistant", "content": answer}}]})

    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    sys.exit(main())
