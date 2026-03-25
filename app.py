import os
import subprocess
from flask import Flask, render_template_with_string, request

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>GCP Provisioner Portal</title>
    <style>
        body { font-family: sans-serif; text-align: center; padding: 50px; background: #f4f4f9; }
        .card { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); display: inline-block; }
        button { background: #4285f4; color: white; border: none; padding: 15px 30px; border-radius: 4px; cursor: pointer; }
        .logs { text-align: left; background: #222; color: #0f0; padding: 10px; margin-top: 20px; border-radius: 4px; font-family: monospace; }
    </style>
</head>
<body>
    <div class="card">
        <h1>Cloud Lab Provisioner</h1>
        <p>Click below to spin up your 24/7 Debian instance.</p>
        <form method="POST" action="/provision">
            <button type="submit">Provision My Instance</button>
        </form>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return HTML_TEMPLATE

@app.route('/provision', methods=['POST'])
def provision():
    try:
        process = subprocess.run(
            ["tofu", "apply", "-auto-approve"], 
            capture_output=True, 
            text=True
        )
        return f"<h1>Deployment Started!</h1><pre class='logs'>{process.stdout}</pre>"
    except Exception as e:
        return f"<h1>Error</h1><p>{str(e)}</p>"

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
