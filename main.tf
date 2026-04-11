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

# --- NETWORK CONFIGURATION ---

resource "google_compute_network" "vpc_network" {
  name                    = "autoprovision-vpc"
  auto_create_subnetworks = true
}

# Allow SSH for your manual management (from the tag in your original)
resource "google_compute_firewall" "allow_ssh" {
  name    = "allow-ssh"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["ssh-allowed"]
}

# Allow Google IAP to reach the VM on the TTYD port
# This is required for the "Cloud Console" style web terminal experience
resource "google_compute_firewall" "allow_iap_ttyd" {
  name    = "allow-iap-ttyd"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["7681"]
  }

  # This specific range is used by Google Cloud Identity-Aware Proxy
  source_ranges = ["35.235.240.0/20"]
  target_tags   = ["web-terminal"]
}

# --- COMPUTE INSTANCE ---

resource "google_compute_instance" "vm_instance" {
  name         = "gcp-autoprovisioner-host"
  machine_type = "e2-micro"
  zone         = "us-central1-a"
  
  # Added the web-terminal tag for the firewall rule
  tags         = ["ssh-allowed", "web-terminal"]

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-11"
      size  = 30
      type  = "pd-standard"
    }
  }

  network_interface {
    network = google_compute_network.vpc_network.name
    access_config {
      # Ephemeral public IP
    }
  }

  metadata = {
    ssh-keys       = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIN+Iw8mTVduJy9K1cZSJtiK1zGMhx0cAp4tJSGuER1RR"
    enable-oslogin = "TRUE"
  }

  # --- STARTUP SCRIPT ---
  metadata_startup_script = <<-EOT
    #!/bin/bash
    # 1. FinOps: The Dead Man's Switch (15-minute TTL)
    shutdown -h +15

    # 2. Update and Install Base Dependencies
    apt-get update
    apt-get install -y git docker.io curl wget

    # 3. Docker Setup
    systemctl start docker
    systemctl enable docker
    useradd -m -s /bin/bash dev-user || true
    usermod -aG docker dev-user

    # 4. Install TTYD (Web Terminal)
    # We download the binary directly for speed and reliability in the script
    wget -O /usr/local/bin/ttyd https://github.com/tsl0922/ttyd/releases/download/1.7.3/ttyd.x86_64
    chmod +x /usr/local/bin/ttyd

    # 5. Run TTYD as a background service
    # -p 7681: Standard ttyd port
    # -W: Allow write access (typing in terminal)
    # Run as 'dev-user' for security instead of root
    sudo -u dev-user ttyd -p 7681 bash &
  EOT
}

# --- OUTPUTS ---

output "instance_ip" {
  value = google_compute_instance.vm_instance.network_interface[0].access_config[0].nat_ip
}

output "terminal_instructions" {
  value = "Terminal is running on port 7681. Access via IAP tunnel or internal IP."
}
