import os
import subprocess
from flask import Flask, render_template_string, request

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>GCP Provisioner Portal</title>
    <style>
        body { font-family: sans-serif; text-align: center; padding: 50px; background: #f4f4f9; }
        .card { background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); display: inline-block; }
        button { background: #4285f4; color: white; border: none; padding: 15px 30px; border-radius: 4px; cursor: pointer; font-size: 16px; }
        button:hover { background: #357ae8; }
        .logs { text-align: left; background: #222; color: #0f0; padding: 10px; margin-top: 20px; border-radius: 4px; font-family: monospace; white-space: pre-wrap; overflow-x: auto; }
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
    return render_template_string(HTML_TEMPLATE)

@app.route('/provision', methods=['POST'])
def provision():
    try:
        # 1. Initialize OpenTofu (Downloads providers and connects to GCS backend)
        init_process = subprocess.run(
            ["tofu", "init", "-input=false"],
            capture_output=True,
            text=True
        )
        
        if init_process.returncode != 0:
            return f"<h1>Init Failed</h1><pre class='logs' style='color: #f66;'>{init_process.stderr}</pre><a href='/'>Back</a>"

        # 2. Run the Apply
        apply_process = subprocess.run(
            ["tofu", "apply", "-auto-approve", "-input=false"], 
            capture_output=True, 
            text=True
        )
        
        if apply_process.returncode == 0:
            return f"<h1>Deployment Success!</h1><pre class='logs'>{apply_process.stdout}</pre><a href='/'>Back</a>"
        else:
            return f"<h1>Deployment Failed</h1><pre class='logs' style='color: #f66;'>{apply_process.stderr}</pre><a href='/'>Back</a>"
            
    except Exception as e:
        return f"<h1>System Error</h1><p>{str(e)}</p><a href='/'>Back</a>"

@app.route('/destroy', methods=['POST'])
def destroy():
    try:
        # We still need to init first to refresh the state from GCS
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        
        process = subprocess.run(
            ["tofu", "destroy", "-auto-approve", "-input=false"], 
            capture_output=True, 
            text=True
        )
        
        if process.returncode == 0:
            return f"<h1>Teardown Success!</h1><pre class='logs'>{process.stdout}</pre><a href='/'>Back</a>"
        else:
            return f"<h1>Teardown Failed</h1><pre class='logs' style='color: #f66;'>{process.stderr}</pre><a href='/'>Back</a>"
    except Exception as e:
        return f"<h1>System Error</h1><p>{str(e)}</p><a href='/'>Back</a>"

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
