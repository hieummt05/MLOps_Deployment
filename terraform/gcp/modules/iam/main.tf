variable "name" { type = string }

# No project roles, service account keys or implicit Compute default SA.
resource "google_service_account" "node" {
  account_id   = "${var.name}-node"
  display_name = "K3s demo node identity"
}
output "email" { value = google_service_account.node.email }
