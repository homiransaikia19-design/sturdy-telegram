import threading
import queue
import sys
import os
import time
from flask import Flask, Response, request, render_template_string

# Check if running on Android to load Kivy/WebView
IS_ANDROID = 'ANDROID_ARGUMENT' in os.environ or 'ANDROID_ROOT' in os.environ

if IS_ANDROID:
    from kivy.app import App
    from kivy.uix.widget import Widget
    from jnius import autoclass
    from android.runnable import run_on_ui_thread

import nuker

app = Flask(__name__)
log_queue = queue.Queue()
input_queue = queue.Queue()

class StreamToQueue:
    def write(self, text):
        if text:
            log_queue.put(text)
    def flush(self):
        pass

# Override standard output to push to xterm.js
sys.stdout = StreamToQueue()
sys.stderr = StreamToQueue()

def custom_input(prompt=""):
    if prompt:
        log_queue.put(prompt)
    return input_queue.get()

import builtins
builtins.input = custom_input

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>GLOBAL XITER</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/xterm@5.3.0/css/xterm.css" />
    <script src="https://cdn.jsdelivr.net/npm/xterm@5.3.0/lib/xterm.js"></script>
    <style>
        body { background-color: #000; margin: 0; padding: 0; overflow: hidden; }
        #terminal { width: 100vw; height: 100vh; }
    </style>
</head>
<body>
    <div id="terminal"></div>
    <script>
        var term = new Terminal({
            theme: {
                background: '#000000',
                foreground: '#ff0000',
                cursor: '#ff0000',
                selection: '#ff000033'
            },
            cursorBlink: true,
            convertEol: true,
            fontFamily: 'monospace',
            fontSize: 12
        });
        term.open(document.getElementById('terminal'));

        var es = new EventSource('/stream');
        es.onmessage = function(e) {
            term.write(e.data);
        };

        var currentLine = "";
        term.onKey(e => {
            const ev = e.domEvent;
            if (ev.key === 'Enter') {
                fetch('/input', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({text: currentLine})
                });
                currentLine = "";
                term.write('\\r\\n');
            } else if (ev.key === 'Backspace') {
                if (currentLine.length > 0) {
                    currentLine = currentLine.slice(0, -1);
                    term.write('\\b \\b');
                }
            } else if (ev.key.length === 1) {
                currentLine += ev.key;
                term.write(ev.key);
            }
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/stream')
def stream():
    def generate():
        while True:
            msg = log_queue.get()
            yield f"data: {msg.replace(chr(10), '\\n\\n')}\n\n"
    return Response(generate(), mimetype='text/event-stream')

@app.route('/input', methods=['POST'])
def handle_input():
    data = request.json.get('text', '')
    input_queue.put(data)
    return {"status": "ok"}

def start_flask():
    app.run(host='127.0.0.1', port=5000, threaded=True)

def start_bot():
    try:
        nuker.draw_loading()
        nuker.bot.run(nuker.TOKEN, log_handler=None)
    except Exception as e:
        print(f"Bot crashed: {e}")

if IS_ANDROID:
    WebView = autoclass('android.webkit.WebView')
    WebViewClient = autoclass('android.webkit.WebViewClient')
    Activity = autoclass('org.kivy.android.PythonActivity').mActivity

    class AndroidApp(App):
        def build(self):
            threading.Thread(target=start_flask, daemon=True).start()
            threading.Thread(target=start_bot, daemon=True).start()
            return Widget()

        def on_start(self):
            self.launch_webview()

        @run_on_ui_thread
        def launch_webview(self):
            webview = WebView(Activity)
            webview.getSettings().setJavaScriptEnabled(True)
            webview.getSettings().setDomStorageEnabled(True)
            webview.setWebViewClient(WebViewClient())
            
            time.sleep(1.5)
            webview.loadUrl("http://127.0.0.1:5000")
            
            Activity.setContentView(webview)

    if __name__ == '__main__':
        AndroidApp().run()
else:
    if __name__ == '__main__':
        print("Running locally in PC mode. Open http://127.0.0.1:5000")
        threading.Thread(target=start_bot, daemon=True).start()
        start_flask()
