**I learnt a lot from this but have decided to shut it down as it was running into persistent issues with Google Cloud that were beyond my control. I will restart a similar and more stable project down the line.**

## GCP Autoprovisioner: Self-Service Cloud Portal | Try it [here](https://terraform-portal-306823518606.us-central1.run.app/)

A production-grade, serverless web portal for on-demand infrastructure provisioning. This project demonstrates a complete DevOps lifecycle, orchestrating secure Compute Engine environments via a Python-based UI and automated Infrastructure-as-Code (IaC). 

**Note**: The provisioning process takes approximately 2–4 minutes. During this time, the system is dynamically creating a VPC, configuring firewall rules, and bootstrapping a Debian environment with Docker pre-installed.

## Key Features

- Zero-Trust Connectivity: No public-facing SSH ports. Access is secured via Identity-Aware Proxy (IAP), creating an encrypted tunnel to internal VM services.
- Automated Lifecycle: One-click deployment and teardown using OpenTofu.
- FinOps & Cost Control: Auto-Shutdown: Built-in "Dead Man's Switch" via Linux shutdown timers (default 15 minutes).
- Serverless Frontend: Hosted on Google Cloud Run, scaling to zero when idle to eliminate fixed costs.
- State Persistence: Remote state management using Google Cloud Storage (GCS) for reliable, concurrent execution.

## Architecture & Tech Stack

- Logic: Python (Flask) orchestrating system-level subprocesses and polling the Google Compute API for real-time status.
- IaC: OpenTofu managing declarative HCL blueprints.
- Frontend: Containerized Flask app served by Gunicorn.
- Compute: Ephemeral e2-micro instances running Debian 11.
- Security: IAP TCP forwarding for secure, private communication without exposing port 22 to the public internet.

## Project Structure

| File | Responsibility |
| --- | --- |
| `app.py` | Flask API handling UI routes and OpenTofu execution. |
| `main.tf` | Declarative HCL blueprint for VPC, Firewall, and VM resources. |
| `Dockerfile` | Custom Debian-slim image pre-loaded with OpenTofu & Python dependencies. |
| `.gitlab-ci.yml` | Automated pipeline using OIDC for keyless GCP deployment. |

## Security & Connectivity

This project moves away from traditional SSH keys in favor of a modern GCP security posture:

- IAP Tunneling: The firewall only allows traffic from the IAP netblock (35.235.240.0/20).
- Metadata Handshake: The VM uses a startup script to signal its "Ready" status back to the portal by updating its own metadata via gcloud.
- OS Login: Enabled by default for centralized IAM-based access control.

## How to use the Demo:

1. Click 🚀 Provision New Environment on the portal.
2. Wait for the progress spinner to reach the Ready state.
3. Copy the generated gcloud command.
4. Paste it into your local terminal to securely tunnel into your new ephemeral instance.

## License
This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.
