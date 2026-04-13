## 🚀 GCP Autoprovisioner: Self-Service Cloud Portal | Try it [here](https://terraform-portal-306823518606.us-central1.run.app/)

A production-grade, serverless web portal for on-demand infrastructure provisioning. This project demonstrates a complete DevOps lifecycle, orchestrating secure Compute Engine environments via a Python-based UI and automated Infrastructure-as-Code (IaC). The provisioning process can take up to 5 minutes before the instance is ready, as it has to create a new instance from scratch every time, while also creating an environment complete with Docker preinstalled.

## 🌟 Key Features

- Zero-Trust Connectivity: No public-facing SSH ports. Access is secured via Identity-Aware Proxy (IAP), creating an encrypted tunnel to internal VM services.
- Automated Lifecycle: One-click deployment and teardown using OpenTofu, the open-source Terraform fork.
- Web-Native Terminal: Integrated web terminal via ttyd, allowing instant shell access directly from the browser over port 7681.
- FinOps & Cost Control: Auto-Shutdown: Built-in "Dead Man's Switch" via Linux shutdown timers (default 15 minutes).
- Serverless Frontend: Hosted on Google Cloud Run, scaling to zero when idle to eliminate fixed costs.
- State Persistence: Remote state management using Google Cloud Storage (GCS) for reliable, concurrent execution.

## 🏗️ Architecture & Tech Stack

- Logic: Python (Flask) orchestrating system-level subprocesses and polling the Google Compute API for real-time status.
- IaC: OpenTofu managing declarative HCL blueprints.
- Frontend: Containerized Flask app served by Gunicorn.
- Compute: Ephemeral e2-micro instances running Debian 11.
- Security: IAP TCP forwarding for secure, private communication.

## 📂 Project Structure

| File | Responsibility |
| --- | --- |
| `app.py` | Flask API handling UI routes and OpenTofu execution. |
| `main.tf` | Declarative HCL blueprint for VPC, Firewall, and VM resources. |
| `Dockerfile` | Custom Debian-slim image pre-loaded with OpenTofu & Python dependencies. |
| `.gitlab-ci.yml` | Automated pipeline using OIDC for keyless GCP deployment. |

## 🛠️ Security & Connectivity

This project moves away from traditional SSH keys in favor of a modern GCP security posture:

- IAP Tunneling: The firewall only allows traffic from the IAP netblock (35.235.240.0/20).
- Metadata Handshake: The VM uses a startup script to signal its "Ready" status back to the portal by updating its own metadata via gcloud.
- OS Login: Enabled by default for centralized IAM-based access control.
