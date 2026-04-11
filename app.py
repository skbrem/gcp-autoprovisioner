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

# --- SUCCESS TEMPLATE (HTML unchanged as requested) ---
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
        .btn-terminal { background: #1a73e8; color: white; padding: 18px 30px; text-decoration: none; border-radius: 8px; font-weight: bold; }
    </style>
</head>
<body>
    <div class="card">
        <div id="status-loading">
            <h1>⚙️ Initializing Environment...</h1>
            <div class="spinner"></div>
            <p>Status: <span id="status-text">Provisioning Infrastructure</span></p>
            <p>IP: <strong id="display-ip">Allocating...</strong></p>
        </div>

        <div id="status-ready" class="hidden">
            <h1 style="color: #34a853;">✅ System Ready</h1>
            <p>Your instance is live at <strong id="ready-ip"></strong></p>
            <br><a id="terminal-link" href="#" target="_blank" class="btn-terminal">📟 Open Web Terminal</a>
        </div>
    </div>

    <script>
        function checkStatus() {
            fetch('/check-status')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('display-ip').innerText = data.ip;
                    document.getElementById('status-text').innerText = data.status;

                    if (data.status === 'ready') {
                        document.getElementById('status-loading').classList.add('hidden');
                        document.getElementById('status-ready').classList.remove('hidden');
                        document.getElementById('ready-ip').innerText = data.ip;
                        document.getElementById('terminal-link').href = data.iap_link;
                    } else {
                        setTimeout(checkStatus, 3000);
                    }
                });
        }
        checkStatus();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Main landing page"""
    return """
    <div style="font-family:sans-serif; text-align:center; padding:50px;">
        <h1>GCP Autoprovisioner Portal</h1>
        <form action="/provision" method="post">
            <button type="submit" style="padding:15px 30px; font-size:18px; cursor:pointer; background:#1a73e8; color:white; border:none; border-radius:5px;">
                Provision Web Terminal
            </button>
        </form>
    </div>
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
