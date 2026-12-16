variable "public_hostname" {
  type    = string
  default = ""
  validation {
    condition     = var.public_hostname == "" || can(regex("^([a-z0-9][a-z0-9-]*[.])+[a-z]{2,}$", var.public_hostname))
    error_message = "Use a DNS hostname you control, without a port or scheme."
  }
}
variable "gateway_verified" {
  type    = bool
  default = false
}
module "load_balancer" {
  count     = var.public_hostname != "" && var.gateway_verified ? 1 : 0
  source    = "../../modules/load_balancer"
  name      = "${local.name}-demo-https"
  zone      = local.zone
  hostname  = var.public_hostname
  network   = module.network.network
  node_sa   = module.iam.email
  instances = [module.server.self_link, module.agent.self_link]
}
output "public_ipv4" { value = try(module.load_balancer[0].address, null) }
