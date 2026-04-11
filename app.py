import os
import subprocess
import json
import logging
import google.cloud.logging
from google.cloud import compute_v1
from flask import Flask, render_template_string, jsonify, request

# Initialize Google Cloud Logging for Audit Trail
try:
    log_client = google.cloud.logging.Client()
    log_client.setup_logging()
except Exception:
    # Fallback for local testing
    logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

# --- CONFIGURATION ---
PROJECT_ID = "gcp-autoprovisioner"
ZONE = "us-central1-a"
INSTANCE_NAME = "gcp-autoprovisioner-host"

# --- HTML TEMPLATES ---

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>GCP Autoprovisioner</title>
    <style>
        body { font-family: -apple-system, system-ui, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 2rem; background: #f4f7f9; }
        .container { background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        h1 { color: #1a73e8; margin-top: 0; }
        .subtitle { color: #666; font-size: 1.1rem; margin-bottom: 2rem; }
        .btn { padding: 12px 24px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; font-size: 1rem; transition: opacity 0.2s; }
        .btn:hover { opacity: 0.9; }
        .btn-provision { background: #34a853; color: white; margin-right: 10px; }
        .btn-destroy { background: #ea4335; color: white; }
        .action-area { border-top: 1px solid #eee; border-bottom: 1px solid #eee; margin: 2rem 0; padding: 1.5rem 0; }
        .info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; }
        .info-item h3 { color: #1a73e8; font-size: 1rem; margin-bottom: 0.5rem; }
        .info-item p { font-size: 0.9rem; color: #555; margin: 0; }
        .footer { margin-top: 2rem; font-size: 0.85rem; text-align: center; color: #888; }
        .footer a { color: #1a73e8; text-decoration: none; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 GCP Autoprovisioner</h1>
        <p class="subtitle">A DevOps Portfolio Project by Sean Bremner</p>
        
        <div class="action-area">
            <form method="POST" action="/provision" style="display: inline-block;">
                <button type="submit" class="btn btn-provision">🚀 Provision Instance</button>
            </form>
            <form method="POST" action="/destroy" style="display: inline-block;">
                <button type="submit" class="btn btn-destroy">🗑️ Terminate All</button>
            </form>
            <p><small>⏱️ <b>FinOps Safety:</b> Instances self-destruct after 15 minutes automatically.</small></p>
        </div>

        <h2>Project Architecture</h2>
        <div class="info-grid">
            <div class="info-item">
                <h3>Live Status Monitoring</h3>
                <p>Uses Python SDK to poll GCE Metadata, signaling the UI only when the OS and Terminal are fully ready.</p>
            </div>
            <div class="info-item">
                <h3>Audit Logging</h3>
                <p>All provisioning actions are streamed to Cloud Logging for security oversight and usage tracking.</p>
            </div>
            <div class="info-item">
                <h3>Zero-Trust Access</h3>
                <p>Access instances via Identity-Aware Proxy (IAP), removing the need for public SSH ports.</p>
            </div>
            <div class="info-item">
                <h3>Open Source IaC</h3>
                <p>Powered by <b>OpenTofu</b> with remote state locking in a dedicated GCS bucket.</p>
            </div>
        </div>
        
        <div class="footer">
            Check out the source on <a href="https://codeberg.org/skbrem/gcp-autoprovisioner" target="_blank">Codeberg</a>
        </div>
    </div>
</body>
</html>
"""

SUCCESS_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Provisioning Environment...</title>
    <style>
        body { font-family: sans-serif; text-align: center; padding: 4rem; background: #f4f7f9; }
        .card { background: white; padding: 3rem; border-radius: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.05); max-width: 600px; margin: 0 auto; }
        .spinner { border: 5px solid #f3f3f3; border-top: 5px solid #1a73e8; border-radius: 50%; width: 50px; height: 50px; animation: spin 1s linear infinite; margin: 2rem auto; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .hidden { display: none; }
        .btn-terminal { background: #1a73e8; color: white; padding: 18px 30px; text-decoration: none; border-radius: 8px; font-weight: bold; font-size: 1.2rem; display: inline-block; transition: background 0.2s; }
        .btn-terminal:hover { background: #1557b0; }
        .status-text { color: #666; font-style: italic; }
    </style>
</head>
<body>
    <div class="card">
        <div id="status-loading">
            <h1>⚙️ Initializing Compute...</h1>
            <div class="spinner"></div>
            <p class="status-text">Booting Debian and configuring Web Terminal...</p>
            <p><small>This typically takes 30-45 seconds.</small></p>
        </div>

        <div id="status-ready" class="hidden">
            <h1 style="color: #34a853;">✅ Environment Ready</h1>
            <p>Your ephemeral instance is live at <strong>{{ ip }}</strong></p>
            <br>
            <a href="{{ iap_link }}" target="_blank" class="btn-terminal">📟 Launch Web Terminal</a>
            <br><br>
            <p><small><a href="/">Return to Dashboard</a></small></p>
        </div>
    </div>

    <script>
        function checkStatus() {
            fetch('/check-status')
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'ready') {
                        document.getElementById('status-loading').classList.add('hidden');
                        document.getElementById('status-ready').classList.remove('hidden');
                    } else {
                        setTimeout(checkStatus, 3000); // Check every 3 seconds
                    }
                })
                .catch(() => setTimeout(checkStatus, 3000));
        }
        checkStatus();
    </script>
</body>
</html>
"""

# --- ROUTES ---

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/check-status')
def check_status():
    """Polls GCP Metadata to see if the startup script set 'provision-status' to 'ready'"""
    try:
        client = compute_v1.InstancesClient()
        instance = client.get(project=PROJECT_ID, zone=ZONE, instance=INSTANCE_NAME)
        
        status = "provisioning"
        if instance.metadata and instance.metadata.items:
            for item in instance.metadata.items:
                if item.key == "provision-status":
                    status = item.value
                    break
        
        return jsonify({"status": status})
    except Exception:
        # If instance isn't found yet by the API, keep polling
        return jsonify({"status": "initializing"})

@app.route('/provision', methods=['POST'])
def provision():
    logging.info(f"AUDIT_LOG: Deployment triggered for {INSTANCE_NAME}")
    
    try:
        # Run OpenTofu commands
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        process = subprocess.run(["tofu", "apply", "-auto-approve", "-input=false"], capture_output=True, text=True)
        
        if process.returncode == 0:
            # Extract External IP via Tofu Output
            out_res = subprocess.run(["tofu", "output", "-json"], capture_output=True, text=True)
            output_data = json.loads(out_res.stdout)
            ip = output_data.get("instance_ip", {}).get("value", "Pending...")
            
            # Build the secure IAP-SSH URL
            iap_link = f"https://ssh.cloud.google.com/v2/ssh/projects/{PROJECT_ID}/zones/{ZONE}/instances/{INSTANCE_NAME}?interface=INTERNAL_IP"
            
            logging.info(f"AUDIT_LOG: Infrastructure applied successfully. IP: {ip}")
            return render_template_string(SUCCESS_TEMPLATE, ip=ip, iap_link=iap_link)
        
        logging.error(f"AUDIT_LOG: Deployment failed: {process.stderr}")
        return f"<h1>Deployment Failed</h1><pre>{process.stderr}</pre><a href='/'>Back</a>"
    
    except Exception as e:
        logging.exception("AUDIT_LOG: Critical system error during provisioning")
        return f"<h1>System Error</h1><p>{str(e)}</p>"

@app.route('/destroy', methods=['POST'])
def destroy():
    logging.warning(f"AUDIT_LOG: Manual teardown requested for {INSTANCE_NAME}")
    try:
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        subprocess.run(["tofu", "destroy", "-auto-approve", "-input=false"])
        logging.info("AUDIT_LOG: Teardown completed.")
        return "<h1>Teardown Successful</h1><p>Resources have been decommissioned.</p><a href='/'>Back</a>"
    except Exception as e:
        return str(e)

if __name__ == "__main__":
    # Standard Cloud Run port binding
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
