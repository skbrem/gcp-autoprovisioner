terraform {
  backend "gcs" {
    bucket  = "portal-tf-state-skbrem-2026"
    prefix  = "terraform/state"
  }
}

# The provisioner
provider "google" {
  project = "gcp-autoprovisioner"
  region = "us-central1"
}

# Creating the VPC network
resource "google_compute_network" "vpc_network" {
  name                    = "autoprovision-vpc"
  auto_create_subnetworks = true
}

# Creating an always-free VM instance
resource "google_compute_instance" "vm_instance" {
  name = "gcp-autoprovisioner-host"
  machine_type = "e2-micro"
  zone = "us-central1-a"
  tags = ["ssh-allowed"]

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-11"  # Lightweight and stable
      size = 30                         # Max free disk size
      type = "pd-standard"
    }
  }

  network_interface {
    network = google_compute_network.vpc_network.name
    access_config {

    }
  }

  metadata = {
    ssh-keys = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIN+Iw8mTVduJy9K1cZSJtiK1zGMhx0cAp4tJSGuER1RR"
}


  # --- STARTUP SCRIPT ---
  # Runs as root during the first boot
  metadata_startup_script = <<-EOT
    #!/bin/bash
    shutdown -h +15
    apt-get update
    apt-get install -y git docker.io
    systemctl start docker
    systemctl enable docker
    useradd -m -s /bin/bash dev-user || true
    usermod -aG docker dev-user

  EOT
}

# Firewall: Allow SSH from anywhere (or limit to your IP for security)
resource "google_compute_firewall" "allow_ssh" {
  name    = "allow-ssh"
  network = google_compute_network.vpc_network.name

  allow {
    protocol = "tcp"
    ports    = ["22", "80"]
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["ssh-allowed", "http-server"]
}

# 4. The Output
output "instance_ip" {
  value = google_compute_instance.vm_instance.network_interface[0].access_config[0].nat_ip
}
