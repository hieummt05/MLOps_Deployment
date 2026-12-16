variable "project_id" { type = string }
variable "region" { type = string }

resource "google_storage_bucket" "persistent" {
  for_each                    = { state = "tfstate", models = "models" }
  name                        = "${var.project_id}-k3s-${each.value}"
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false

  versioning { enabled = true }
  lifecycle_rule {
    action { type = "Delete" }
    condition {
      with_state         = "ARCHIVED"
      num_newer_versions = 5
    }
  }
  lifecycle { prevent_destroy = true }
}

output "buckets" {
  value = { for key, bucket in google_storage_bucket.persistent : key => bucket.name }
}
