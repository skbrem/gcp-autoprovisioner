import os
import subprocess
import json
import logging
import threading
import google.cloud.logging
from google.cloud import compute_v1
from flask import Flask, render_template_string, jsonify, request

# Initialize Google Cloud Logging safely
try:
    log_client = google.cloud.logging.Client()
    log_client.setup_logging()
except Exception:
    logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

PROJECT_ID = "gcp-autoprovisioner"
ZONE = "us-central1-a"
INSTANCE_NAME = "gcp-autoprovisioner-host"

# --- SUCCESS TEMPLATE ---
# --- SUCCESS TEMPLATE ---
SUCCESS_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Provisioning...</title>
    <style>
        body { font-family: sans-serif; text-align: center; padding: 4rem; background: #f4f7f9; }
        .card { background: white; padding: 3rem; border-radius: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.05); max-width: 600px; margin: 0 auto; }
        .spinner { border: 5px solid #f3f3f3; border-top: 5px solid #1a73e8; border-radius: 50%; width: 50px; height: 50px; animation: spin 1s linear infinite; margin: 2rem auto; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .hidden { display: none; }
    </style>
</head>
<body>
    <div class="card">
        <div id="status-loading">
            <h1>⚙️ Initializing Environment...</h1>
            <div class="spinner"></div>
            <p>Status: <span id="status-text">Provisioning Infrastructure</span></p>
        </div>

        <div id="status-ready" class="hidden">
            <h1 style="color: #34a853;">✅ System Ready</h1>
            <p>Run this command in your local terminal to connect via IAP:</p>
            <div style="background: #202124; color: #f1f3f4; padding: 15px; border-radius: 8px; font-family: monospace; text-align: left; margin: 1rem 0; word-break: break-all;">
                <code id="ssh-command"></code>
            </div>
            <button onclick="copyCommand()" style="background: #1a73e8; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; font-weight: bold;">📋 Copy Command</button>
        </div>
    </div>

    <script>
        function checkStatus() {
            fetch('/check-status')
                .then(response => response.json())
                .then(data => {
                    if (data.status !== 'ready') {
                        document.getElementById('status-text').innerText = data.status || "Initializing...";
                        setTimeout(checkStatus, 3000);
                    } else {
                        document.getElementById('status-loading').classList.add('hidden');
                        document.getElementById('status-ready').classList.remove('hidden');
                        // Correctly formatted gcloud command
                        const cmd = `gcloud compute ssh """ + INSTANCE_NAME + """ --tunnel-through-iap --project=""" + PROJECT_ID + """ --zone=""" + ZONE + """`;
                        document.getElementById('ssh-command').innerText = cmd;
                    }
                });
        }
        checkStatus();

        function copyCommand() {
            const text = document.getElementById('ssh-command').innerText;
            navigator.clipboard.writeText(text).then(() => {
                alert("Command copied to clipboard!");
            });
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Main landing page with Architecture description"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>GCP Autoprovisioner Portal</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f4f7f9; color: #333; line-height: 1.6; padding: 2rem; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 3rem; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }
            h1 { color: #1a73e8; margin-bottom: 1.5rem; text-align: center; }
            .arch-section { background: #f8f9fa; padding: 1.5rem; border-left: 5px solid #1a73e8; margin: 2rem 0; border-radius: 4px; }
            .step { margin-bottom: 1rem; }
            .btn-provision { display: block; width: 100%; background: #1a73e8; color: white; padding: 18px; font-size: 1.2rem; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; transition: background 0.3s; }
            .btn-provision:hover { background: #1557b0; }
            footer { margin-top: 3rem; text-align: center; font-size: 0.9rem; color: #666; }
            a { color: #1a73e8; text-decoration: none; }
            a:hover { text-decoration: underline; }
            code { background: #e9ecef; padding: 2px 5px; border-radius: 4px; font-family: monospace; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>GCP Autoprovisioner</h1>
            
            <p>This portal allows for the <strong>on-demand deployment</strong> of secure, ephemeral compute environments on Google Cloud Platform.</p>

            <div class="arch-section">
                <h3>🛠️ System Architecture</h3>
                <div class="step"><strong>1. Frontend:</strong> Flask application hosted on <strong>Google Cloud Run</strong> with 100% serverless scaling.</div>
                <div class="step"><strong>2. Infrastructure as Code:</strong> <strong>OpenTofu</strong> manages the GCE lifecycle, using a <strong>GCS backend</strong> for state locking.</div>
                <div class="step"><strong>3. Async Handshake:</strong> Python <code>threading</code> triggers deployments while a JavaScript client polls <strong>Compute API</strong> metadata for real-time status updates.</div>
                <div class="step"><strong>4. Security:</strong> Access is protected by <strong>Identity-Aware Proxy (IAP)</strong>, providing an encrypted tunnel to internal VM services (port 22) without public IP exposure.</div>
            </div>

            <form action="/provision" method="post">
                <button type="submit" class="btn-provision">🚀 Provision New Environment</button>
            </form>

            <footer>
                <p>Built with Python, OpenTofu, and GCP SDKs</p>
                <p>📦 <a href="https://gitlab.com/skbrem/gcp-autoprovisioner" target="_blank">View Source Code on GitLab</a></p>
            </footer>
        </div>
    </body>
    </html>
    """

@app.route('/check-status')
def check_status():
    try:
        client = compute_v1.InstancesClient()
        # Adding a log to see what the app is trying to fetch
        logging.info(f"API_CHECK: Fetching {INSTANCE_NAME} in {PROJECT_ID}")
        
        instance = client.get(project=PROJECT_ID, zone=ZONE, instance=INSTANCE_NAME)
        
        status = "provisioning"
        if instance.metadata and instance.metadata.items:
            for item in instance.metadata.items:
                if item.key == "provision-status":
                    status = item.value
                    break
        
        ip = "Allocating..."
        if instance.network_interfaces and instance.network_interfaces[0].access_configs:
            ip = instance.network_interfaces[0].access_configs[0].nat_i_p or "Allocating..."

        iap_link = f"https://ssh.cloud.google.com/v2/ssh/projects/{PROJECT_ID}/zones/{ZONE}/instances/{INSTANCE_NAME}?interface=INTERNAL_IP"
        
        return jsonify({"status": status, "ip": ip, "iap_link": iap_link})
    except Exception as e:
        logging.error(f"API_FAILURE: {str(e)}")
        return jsonify({"status": "initializing", "error_debug": str(e)})

@app.route('/provision', methods=['POST'])
def provision():
    def run_tofu():
        logging.info("BACKGROUND: Starting Tofu Apply...")
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        subprocess.run(["tofu", "apply", "-auto-approve", "-input=false"])
        logging.info("BACKGROUND: Tofu Apply Finished.")

    thread = threading.Thread(target=run_tofu)
    thread.start()
    return render_template_string(SUCCESS_TEMPLATE, ip="Allocating...")

@app.route('/destroy', methods=['POST'])
def destroy():
    def run_destroy():
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        subprocess.run(["tofu", "destroy", "-auto-approve", "-input=false"])
    
    thread = threading.Thread(target=run_destroy)
    thread.start()
    return "<h1>Teardown Started</h1><p>Resources are being decommissioned.</p><a href='/'>Back</a>"

if __name__ == "__main__":
    # Correctly bind to the Cloud Run port
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
