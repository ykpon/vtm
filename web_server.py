import json
import queue
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>VTM Remote</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: system-ui, sans-serif;
    background: #1a1a2e; color: #eee;
    display: flex; flex-direction: column; align-items: center;
    justify-content: center; min-height: 100vh;
  }
  h1 { margin-bottom: 1rem; font-size: 1.4rem; }
  #app { width: 90%; max-width: 600px; }
  form { display: flex; gap: .5rem; }
  input[type=text] {
    flex: 1; padding: .7rem 1rem; font-size: 1rem;
    border: 1px solid #444; border-radius: 6px;
    background: #16213e; color: #eee; outline: none;
  }
  input[type=text]:focus { border-color: #0f3460; }
  button {
    padding: .7rem 1.4rem; font-size: 1rem;
    border: none; border-radius: 6px; cursor: pointer;
    background: #0f3460; color: #eee;
  }
  button:hover { background: #1a4a8a; }
  #log {
    margin-top: 1rem; padding: .6rem; max-height: 300px;
    overflow-y: auto; font-size: .85rem; color: #aaa;
    background: #0f0f23; border-radius: 6px;
  }
  .entry { padding: .2rem 0; }
  .ok { color: #4ade80; }
  .err { color: #f87171; }
</style>
</head>
<body>
<div id="app">
  <h1>VTM Remote Input</h1>
  <form id="frm">
    <input type="text" id="txt" autocomplete="off" placeholder="Type text to synthesize..." autofocus>
    <button type="submit">Send</button>
  </form>
  <div id="log"></div>
</div>
<script>
const frm = document.getElementById('frm');
const txt = document.getElementById('txt');
const log = document.getElementById('log');

function addLog(msg, cls) {
  const d = document.createElement('div');
  d.className = 'entry ' + (cls || '');
  d.textContent = msg;
  log.prepend(d);
}

frm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const val = txt.value.trim();
  if (!val) return;
  txt.value = '';
  addLog('> ' + val);
  try {
    const res = await fetch('/send', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text: val})
    });
    const data = await res.json();
    if (data.ok) {
      addLog(data.message, 'ok');
    } else {
      addLog('Error: ' + data.message, 'err');
    }
  } catch(err) {
    addLog('Connection error: ' + err, 'err');
  }
});
</script>
</body>
</html>
"""


class WebInputServer:
    def __init__(self, port: int = 5555, host: str = "127.0.0.1"):
        self.host = host
        self.port = port
        self.text_queue: queue.Queue[str] = queue.Queue()
        self._server: HTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self):
        q = self.text_queue

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(HTML_PAGE.encode())

            def do_POST(self):
                if self.path != "/send":
                    self.send_response(404)
                    self.end_headers()
                    return
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                try:
                    data = json.loads(body)
                    text = data.get("text", "").strip()
                except (json.JSONDecodeError, AttributeError):
                    text = ""

                if not text:
                    resp = {"ok": False, "message": "Empty text"}
                else:
                    q.put(text)
                    resp = {"ok": True, "message": "Queued"}

                payload = json.dumps(resp).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format, *args):
                pass  # suppress default stderr logs

        self._server = HTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def get_text(self, timeout: float = 0.5) -> str | None:
        try:
            return self.text_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def stop(self):
        if self._server:
            self._server.shutdown()
