terraform {
  backend "gcs" {
    bucket  = "portal-tf-state-skbrem-2026"
    prefix  = "terraform/state"
  }
}

provider "google" {
  project = "gcp-autoprovisioner"
  region  = "us-central1"
}

# --- NETWORK ---
resource "google_compute_network" "vpc_network" {
  name                    = "autoprovision-vpc"
  auto_create_subnetworks = true
}

resource "google_compute_firewall" "allow_iap_ttyd" {
  name    = "allow-iap-ttyd"
  network = google_compute_network.vpc_network.name
  allow {
    protocol = "tcp"
    ports    = ["7681"]
  }
  source_ranges = ["35.235.240.0/20"]
}

# --- COMPUTE ---
resource "google_compute_instance" "vm_instance" {
  name         = "gcp-autoprovisioner-host"
  machine_type = "e2-micro"
  zone         = "us-central1-a"
  tags         = ["web-terminal"]

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-11"
      size  = 30
    }
  }

  network_interface {
    network = google_compute_network.vpc_network.name
    access_config {}
  }

  metadata = {
    enable-oslogin   = "TRUE"
    provision-status = "provisioning"
  }

  service_account {
    scopes = ["https://www.googleapis.com/auth/compute", "https://www.googleapis.com/auth/cloud-platform"]
  }

  metadata_startup_script = <<-EOT
    #!/bin/bash
    # 1. FinOps - Auto-shutdown
    shutdown -h +15

    # 2. Dependencies (Added jq here!)
    apt-get update
    apt-get install -y docker.io curl wget jq
    
    # 3. TTYD Setup
    wget -O /usr/local/bin/ttyd https://github.com/tsl0922/ttyd/releases/download/1.7.3/ttyd.x86_64
    chmod +x /usr/local/bin/ttyd
    
    useradd -m -s /bin/bash dev-user || true
    sudo -u dev-user /usr/local/bin/ttyd -p 7681 bash &

    # 4. SIGNAL READY via API
    INSTANCE_NAME=$(curl -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/name)
    PROJECT_ID=$(curl -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/project/project-id)
    ZONE=$(curl -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/zone | awk -F/ '{print $NF}')
    
    # Get OAuth Token
    TOKEN=$(curl -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token | jq -r .access_token)
    
    # Get fingerprint
    FP=$(curl -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/metadata/fingerprint)

    # Final API call to set status to ready
    curl -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
      --data "{\"fingerprint\": \"$FP\", \"items\": [{\"key\": \"provision-status\", \"value\": \"ready\"}, {\"key\": \"enable-oslogin\", \"value\": \"TRUE\"}]}" \
      "https://compute.googleapis.com/compute/v1/projects/$PROJECT_ID/zones/$ZONE/instances/$INSTANCE_NAME/setMetadata"
  EOT
}

output "instance_ip" {
  value = google_compute_instance.vm_instance.network_interface[0].access_config[0].nat_ip
}
