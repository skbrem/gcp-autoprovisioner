## 🚀 GCP Autoprovisioner: Self-Service Cloud Portal

A production-grade, serverless web portal for on-demand infrastructure provisioning. This project demonstrates a complete DevOps Lifecycle, from a Python-based UI to automated Infrastructure-as-Code (IaC) deployments via a secure CI/CD pipeline.

## 🌟 Key Features

- Zero-Trust Security: No permanent IAM keys. Uses Workload Identity Federation (OIDC) for keyless GitLab-to-GCP authentication.
- FinOps & Cost Control: Built-in "Dead Man's Switch" via Linux shutdown timers and a manual "Teardown" feature to prevent cloud waste.
- Serverless Architecture: Hosted on Google Cloud Run, scaling to zero when not in use to ensure $0 idle costs.
- Open Source Engine: Powered by OpenTofu, the community-driven fork of Terraform.

## 🏗️ Architecture & Tech Stack

This project follows the "Robot-in-the-Middle" security pattern, abstracting cloud complexity away from the end-user.

- Logic: Python (Flask) orchestrating system-level subprocesses.
- IaC: OpenTofu (Terraform) managing GCS-backed state files.
- CI/CD: GitLab CI/CD with Codeberg mirroring.
- Compute: Google Cloud Run (Frontend) & Compute Engine (Provisioned Resources).
- Containerization: Multi-stage Docker builds.

## 🛡️ Security Model

The deployment pipeline uses Workload Identity Federation.

- GitLab generates a short-lived OIDC token.
- Google Cloud validates the token against a specific repository path.
- A Service Account with Least Privilege (Project Editor) is impersonated to execute the tofu apply.

## 📂 Project Structure

| File | Responsibility |
| --- | --- |
| `app.py` | Flask API handling UI routes and OpenTofu execution. |
| `main.tf` | Declarative HCL blueprint for VPC, Firewall, and VM resources. |
| `Dockerfile` | Custom Debian-slim image pre-loaded with OpenTofu & Python dependencies. |
| `.gitlab-ci.yml` | Automated pipeline using OIDC for keyless GCP deployment. |
