variable "server" {
  type    = object({ private_ip = string, instance_id = string })
  default = null
}

# The server generation also invalidates the old agent's node credentials
# when the server is replaced, even if GCE reuses the private IP.
output "startup_script" {
  value = templatefile("${path.module}/startup.sh.tftpl", {
    role       = var.server == null ? "server" : "agent"
    server_ip  = var.server == null ? "" : var.server.private_ip
    generation = var.server == null ? "" : var.server.instance_id
  })
}
