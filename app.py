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
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; background: #f0f2f5; padding: 40px; }
        .container { max-width: 800px; margin: 0 auto; }
        .card { background: white; padding: 40px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); text-align: center; margin-bottom: 30px; }
        
        h1 { color: #1a73e8; margin-bottom: 10px; }
        .subtitle { color: #5f6368; font-size: 1.1em; margin-bottom: 30px; }
        
        .action-area { border-top: 1px solid #eee; border-bottom: 1px solid #eee; padding: 30px 0; margin-bottom: 30px; }
        
        button { border: none; padding: 16px 32px; border-radius: 6px; cursor: pointer; font-size: 16px; font-weight: 600; width: 280px; margin: 10px; transition: all 0.2s ease; }
        .btn-provision { background: #1a73e8; color: white; }
        .btn-provision:hover { background: #1765cc; transform: translateY(-1px); }
        .btn-destroy { background: #d93025; color: white; }
        .btn-destroy:hover { background: #b9281e; transform: translateY(-1px); }
        
        .info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; text-align: left; margin-top: 30px; }
        .info-item { background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #1a73e8; }
        .info-item h3 { margin-top: 0; font-size: 1em; color: #1a73e8; }
        .info-item p { margin-bottom: 0; font-size: 0.9em; color: #555; }
        
        .logs { text-align: left; background: #202124; color: #34a853; padding: 15px; border-radius: 6px; font-family: 'Consolas', monospace; font-size: 13px; white-space: pre-wrap; margin-top: 20px; border: 1px solid #3c4043; }
        .footer { font-size: 0.85em; color: #70757a; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <h1>Cloud Lab Provisioner</h1>
            <p class="subtitle">A DevOps Portfolio Project by Sean King-Brem</p>
            
            <div class="action-area">
                <form method="POST" action="/provision" style="display: inline-block;">
                    <button type="submit" class="btn-provision">🚀 Provision Debian Instance</button>
                </form>
                <form method="POST" action="/destroy" style="display: inline-block;">
                    <button type="submit" class="btn-destroy">🗑️ Terminate Instance</button>
                </form>
                <p><small>⏱️ Safety: Instances automatically self-destruct after 15 minutes.</small></p>
            </div>

            <h2>How it Works</h2>
            <div class="info-grid">
                <div class="info-item">
                    <h3>Infrastructure as Code</h3>
                    <p>Uses <b>OpenTofu</b> to declaratively define a VPC, Firewall, and E2-Micro instance. State is managed via a Google Cloud Storage backend.</p>
                </div>
                <div class="info-item">
                    <h3>Serverless Orchestration</h3>
                    <p>The UI is a <b>Python/Flask</b> app hosted on <b>Cloud Run</b>. It handles the lifecycle commands via system subprocesses in a containerized environment.</p>
                </div>
                <div class="info-item">
                    <h3>Zero-Trust Pipeline</h3>
                    <p>Deployed via <b>GitLab CI/CD</b> using <b>OIDC Workload Identity Federation</b>, eliminating the need for static service account keys.</p>
                </div>
                <div class="info-item">
                    <h3>Automated Lifecycle</h3>
                    <p>A <b>Bash startup script</b> installs Docker and schedules a Linux <code>shutdown</code> task to ensure cost-efficiency and FinOps compliance.</p>
                </div>
            </div>
            
            <div class="footer">
                Check out the source on <a href="https://codeberg.org/skbrem/gcp-autoprovisioner" target="_blank">Codeberg</a>
            </div>
        </div>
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
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        process = subprocess.run(["tofu", "apply", "-auto-approve", "-input=false"], capture_output=True, text=True)
        if process.returncode == 0:
            return f"<h1>Deployment Success!</h1><pre class='logs'>{process.stdout}</pre><a href='/'>Back</a>"
        else:
            return f"<h1>Deployment Failed</h1><pre class='logs' style='color: #f66;'>{process.stderr}</pre><a href='/'>Back</a>"
    except Exception as e:
        return f"<h1>System Error</h1><p>{str(e)}</p><a href='/'>Back</a>"

@app.route('/destroy', methods=['POST'])
def destroy():
    try:
        subprocess.run(["tofu", "init", "-input=false"], capture_output=True)
        process = subprocess.run(["tofu", "destroy", "-auto-approve", "-input=false"], capture_output=True, text=True)
        if process.returncode == 0:
            return f"<h1>Teardown Success!</h1><pre class='logs'>{process.stdout}</pre><a href='/'>Back</a>"
        else:
            return f"<h1>Teardown Failed</h1><pre class='logs' style='color: #f66;'>{process.stderr}</pre><a href='/'>Back</a>"
    except Exception as e:
        return f"<h1>System Error</h1><p>{str(e)}</p><a href='/'>Back</a>"

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
