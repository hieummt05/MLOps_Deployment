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

variable "zone_suffix" {
  type    = string
  default = "a"
  validation {
    condition     = can(regex("^[a-z]$", var.zone_suffix))
    error_message = "Use a single zone suffix, e.g. a."
  }
}

variable "machine_type" {
  type    = string
  default = "e2-standard-4"
  validation {
    condition     = contains(["e2-standard-2", "e2-standard-4"], var.machine_type)
    error_message = "Choose a demo CPU instance: e2-standard-2 or e2-standard-4."
  }
}
