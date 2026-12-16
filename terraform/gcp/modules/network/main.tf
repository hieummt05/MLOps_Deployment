variable "name" { type = string }
variable "region" { type = string }

resource "google_compute_network" "this" {
  name                    = var.name
  auto_create_subnetworks = false
}
resource "google_compute_subnetwork" "nodes" {
  name          = "${var.name}-nodes"
  network       = google_compute_network.this.id
  region        = var.region
  ip_cidr_range = "10.60.0.0/24"
}
output "network" { value = google_compute_network.this.id }
output "subnet" { value = google_compute_subnetwork.nodes.id }
