variable "name" { type = string }
variable "zone" { type = string }
variable "network" { type = string }
variable "node_sa" { type = string }
variable "instances" { type = list(string) }
variable "hostname" { type = string }

locals { port = 31243 }

resource "google_compute_instance_group" "nodes" {
  name      = var.name
  zone      = var.zone
  instances = var.instances
  named_port {
    name = "demo-http"
    port = local.port
  }
}
resource "google_compute_firewall" "gateway" {
  name                    = var.name
  network                 = var.network
  target_service_accounts = [var.node_sa]
  source_ranges           = ["35.191.0.0/16", "130.211.0.0/22"]
  allow {
    protocol = "tcp"
    ports    = [tostring(local.port)]
  }
}
resource "google_compute_health_check" "gateway" {
  name = var.name
  http_health_check {
    port         = local.port
    request_path = "/healthz"
  }
}
resource "google_compute_backend_service" "gateway" {
  name                  = var.name
  load_balancing_scheme = "EXTERNAL_MANAGED"
  protocol              = "HTTP"
  port_name             = "demo-http"
  health_checks         = [google_compute_health_check.gateway.id]
  timeout_sec           = 900
  backend {
    group          = google_compute_instance_group.nodes.self_link
    balancing_mode = "UTILIZATION"
  }
}
resource "google_compute_url_map" "gateway" {
  name            = var.name
  default_service = google_compute_backend_service.gateway.id
}
resource "google_compute_managed_ssl_certificate" "demo" {
  name = "${var.name}-${substr(sha256(var.hostname), 0, 8)}"
  managed { domains = [var.hostname] }
  lifecycle { create_before_destroy = true }
}
resource "google_compute_target_https_proxy" "gateway" {
  name             = var.name
  url_map          = google_compute_url_map.gateway.id
  ssl_certificates = [google_compute_managed_ssl_certificate.demo.id]
}
resource "google_compute_global_address" "demo" {
  name = var.name
}
resource "google_compute_global_forwarding_rule" "https" {
  name                  = var.name
  target                = google_compute_target_https_proxy.gateway.id
  ip_address            = google_compute_global_address.demo.id
  port_range            = "443"
  load_balancing_scheme = "EXTERNAL_MANAGED"
}
output "address" { value = google_compute_global_address.demo.address }
