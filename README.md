# GCP Autoprovisioner

A lightweight, containerized web portal designed to allow the quick provisioning of a GCP instance. This project allows users to provision Google Cloud Platform (GCP) resources via a simple web interface, powered by **Python**, **OpenTofu (Terraform)**, and **Google Cloud Run**.

## Architecture

This tool uses a "Robot-in-the-Middle" security model to ensure that users can create infrastructure without needing direct administrative access to the Google Cloud Console.

- **Frontend/API:** Python (Flask/FastAPI) running in a serverless container.
- **Engine:** OpenTofu (the open-source successor to Terraform) to handle Infrastructure as Code (IaC).
- **Security:** Managed via GCP Service Account Impersonation (Least Privilege).
- **Deployment:** Containerized via Docker and hosted on Google Cloud Run.

## Needed Files

- `app.py`: A Python script that receives user requests and triggers the infrastructure build. Seems to be working okay, took me ages to figure it out.
- `main.tf`: The OpenTofu blueprint defining the GCP resources (VMs, Networks, etc.).
- `Dockerfile`: A custom-built environment that pre-installs the Google Cloud SDK and OpenTofu binaries.

## Getting Started

### Prerequisites
- A Google Cloud Project with Billing enabled.
- Google Cloud SDK (`gcloud`) installed locally.
- Git (for version control via Codeberg).

