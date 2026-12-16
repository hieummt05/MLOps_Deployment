variable "network" { type = string }
variable "name" { type = string }
variable "node_sa" { type = string }

resource "google_compute_firewall" "iap" {
  name                    = "${var.name}-iap-ssh"
  network                 = var.network
  source_ranges           = ["35.235.240.0/20"]
  target_service_accounts = [var.node_sa]
  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
}

# Only the two VM interfaces on this VPC use the dedicated service account.
resource "google_compute_firewall" "cluster" {
  name                    = "${var.name}-nodes"
  network                 = var.network
  source_service_accounts = [var.node_sa]
  target_service_accounts = [var.node_sa]
  allow {
    protocol = "tcp"
    ports    = ["6443", "10250"]
  }
  allow {
    protocol = "udp"
    ports    = ["8472"]
  }
}
