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
    ports    = ["22"]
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
    # CRITICAL: Allows the VM to update its own metadata
    scopes = ["https://www.googleapis.com/auth/cloud-platform"]
  }

metadata_startup_script = <<-EOT
    #!/bin/bash
    exec > >(tee /var/log/user-data.log|logger -t user-data -s 2>/dev/console) 2>&1
    
    # 1. FinOps
    shutdown -h +60  # Bumped to 60 for easier debugging

    # 2. Dependencies
    apt-get update
    apt-get install -y docker.io curl wget jq
   
    systemctl stop ssh
    systemctl disable ssh

    # 4. TTYD Setup
    wget -O /usr/local/bin/ttyd https://github.com/tsl0922/ttyd/releases/download/1.7.3/ttyd.x86_64
    chmod +x /usr/local/bin/ttyd
    
    useradd -m -s /bin/bash dev-user || true
    # Bind to 0.0.0.0 to ensure IAP can reach it
    sudo -u dev-user /usr/local/bin/ttyd -i 0.0.0.0 -p 22 bash &

    # 5. SIGNAL READY via GCLOUD
    for i in {1..10}; do
      gcloud compute instances add-metadata gcp-autoprovisioner-host \
        --metadata=provision-status=ready \
        --zone=us-central1-a && break || sleep 10
    done
  EOT
}

output "instance_ip" {
  value = google_compute_instance.vm_instance.network_interface[0].access_config[0].nat_ip
}
