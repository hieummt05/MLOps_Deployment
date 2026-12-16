variable "create_registry" {
  type        = bool
  description = "Create an empty Docker repository. Does not change CI or node pull credentials."
  default     = false
}
