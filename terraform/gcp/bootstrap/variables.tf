variable "project_id" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "Supply the GCP project ID, not its name or project number."
  }
}

variable "region" {
  type    = string
  default = "asia-southeast1"
}
