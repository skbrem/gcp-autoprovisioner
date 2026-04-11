import os
import subprocess
import json
from flask import Flask, render_template_string, request

app = Flask(__name__)

# Constants for the IAP link
PROJECT_ID = "gcp-autoprovisioner"
ZONE = "us-central1-a"
INSTANCE_NAME = "gcp-autoprovisioner-host"

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>GCP Autoprovisioner</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 2rem; background: #f4f7f9; }
        .container { background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        h1 { color: #1a73e8; }
        .btn { padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; }
        .btn-provision { background: #34a853; color: white; }
        .btn-destroy { background: #ea4335; color: white; }
        .btn-terminal { background: #1a73e8; color: white; margin-top: 10px; }
        .logs { background: #202124; color: #f1f1f1; padding: 1rem; border-radius: 4px; overflow-x: auto; font-family: monospace; font-size: 0.85rem; }
        .action-area { border-top: 1px solid #eee; margin-top: 2rem; padding-top: 1rem; }
        .info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-top: 1rem; }
        .info-item { background: #f8f9fa; padding: 1rem; border-radius: 4px; border-left: 4px solid #1a73e8; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 GCP Autoprovisioner</h1>
        <p class="subtitle">A DevOps Portfolio Project by Sean Bremner</p>
        
        <div class="action-area">
            <form method="POST" action="/provision" style="display: inline-block;">
                <button type="submit" class="btn btn-provision">🚀 Provision Debian Instance</button>
            </form>
            <form method="POST" action="/destroy" style="display: inline-block;">
                <button type="submit" class="btn btn-destroy">🗑️ Terminate Instance</button>
            </form>
            <p><small>⏱️ Safety: Instances automatically self-destruct after 15 minutes.</small></p>
        </div>

        <h2>How it Works</h2>
        <div class="info-grid">
            <div class="info-item">
                <h3>Web Terminal</h3>
                <p>Once provisioned, a <b>ttyd</b> instance is launched. Access it securely via the button provided on success.</p>
            </div>
            <div class="info-item">
                <h3>Infrastructure</h3>
                <p>Uses <b>OpenTofu</b> to define a VPC and E2-Micro instance with GCS-backed state management.</p>
            </div>
        </div>
    </div>
</body>
</html>
"""

SUCCESS_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Provisioning Success</title>
    <style>
        body { font-family: sans-serif; max-width: 800px; margin: 0 auto; padding: 2rem; line-height: 1.6; }
        .card { border: 1px solid #34a853; padding: 2rem; border-radius: 8px; background: #f0fff4; }
        .btn-terminal { background: #1a73e8; color: white; padding: 15px 25px; text-decoration: none; border-radius: 5px; display: inline-block; font-weight: bold; font-size: 1.1rem; }
        pre { background: #202124; color: #00ff00; padding: 1rem; border-radius: 4px; overflow-x: auto; }
    </style>
</head>
<body>
    <div class="card">
        <h1>✅ Instance is Ready!</h1>
        <p>Your Debian instance has been provisioned. The web terminal is starting up (may take 30-60 seconds to be fully ready).</p>
        
        <p><strong>External IP:</strong> {{ ip }}</p>
        
        <a href="{{ iap_link }}" target="_blank" class="btn-terminal">📟 Open Web Terminal</a>
        
        <p><small>Note: This link uses Google IAP for a secure, keyless connection.</small></p>
        <hr>
        <a href="/">Back to Dashboard</a>
    </div>
    <h3>Deployment Logs</h3>
    <pre>{{ logs }}</pre>
</body>
</html>
"""

def get_tofu_output():
    """Extracts the public IP from OpenTofu state"""
    result = subprocess.run(["tofu", "output", "-json"], capture_output=True, text=True)
    if result.returncode == 0:
        outputs = json.loads(result.stdout)
        return outputs.get("instance_ip", {}).get("value", "Unknown")
    return "Unknown"

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/provision', methods=['POST'])
def provision():
    try:
        # Initialize and Apply
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        process = subprocess.run(["tofu", "apply", "-auto-approve", "-input=false"], capture_output=True, text=True)
        
        if process.returncode == 0:
            ip_address = get_tofu_output()
            # Construct the secure IAP SSH link
            iap_link = f"https://ssh.cloud.google.com/v2/ssh/projects/{PROJECT_ID}/zones/{ZONE}/instances/{INSTANCE_NAME}?interface=INTERNAL_IP"
            
            return render_template_string(SUCCESS_TEMPLATE, ip=ip_address, iap_link=iap_link, logs=process.stdout)
        else:
            return f"<h1>Deployment Failed</h1><pre style='color:red;'>{process.stderr}</pre><a href='/'>Back</a>"
    except Exception as e:
        return f"<h1>System Error</h1><p>{str(e)}</p><a href='/'>Back</a>"

@app.route('/destroy', methods=['POST'])
def destroy():
    try:
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        process = subprocess.run(["tofu", "destroy", "-auto-approve", "-input=false"], capture_output=True, text=True)
        if process.returncode == 0:
            return "<h1>Teardown Success!</h1><p>Resources have been decommissioned.</p><a href='/'>Back</a>"
        else:
            return f"<h1>Teardown Failed</h1><pre>{process.stderr}</pre><a href='/'>Back</a>"
    except Exception as e:
        return f"<h1>System Error</h1><p>{str(e)}</p><a href='/'>Back</a>"

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
