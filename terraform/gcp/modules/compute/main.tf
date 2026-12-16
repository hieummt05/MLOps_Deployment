variable "name" { type = string }
variable "zone" { type = string }
variable "subnet" { type = string }
variable "node_sa" { type = string }
variable "machine_type" { type = string }
variable "startup_script" { type = string }

resource "google_compute_instance" "node" {
  name         = var.name
  zone         = var.zone
  machine_type = var.machine_type
  labels       = { environment = "demo", stack = "mlops-k3s" }
  boot_disk {
    auto_delete = true
    initialize_params {
      image = "debian-cloud/debian-12"
      size  = 50
      type  = "pd-balanced"
    }
  }

  network_interface {
    subnetwork = var.subnet
    # Ephemeral IPv4 for outbound downloads. No public ingress rule.
    access_config {}
  }

  service_account {
    email  = var.node_sa
    scopes = ["https://www.googleapis.com/auth/cloud-platform"]
  }

  metadata = {
    enable-oslogin         = "TRUE"
    block-project-ssh-keys = "TRUE"
  }
  metadata_startup_script = var.startup_script

  shielded_instance_config {
    enable_secure_boot          = true
    enable_vtpm                 = true
    enable_integrity_monitoring = true
  }
}

output "name" { value = google_compute_instance.node.name }
output "private_ip" { value = google_compute_instance.node.network_interface[0].network_ip }
output "instance_id" { value = google_compute_instance.node.instance_id }
output "self_link" { value = google_compute_instance.node.self_link }
