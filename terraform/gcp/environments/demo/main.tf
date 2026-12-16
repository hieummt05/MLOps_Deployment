locals {
  name = "mlops-k3s-demo"
  zone = "${var.region}-${var.zone_suffix}"
}

module "network" {
  source = "../../modules/network"
  name   = local.name
  region = var.region
}

module "iam" {
  source = "../../modules/iam"
  name   = local.name
}

module "firewall" {
  source  = "../../modules/firewall"
  name    = local.name
  network = module.network.network
  node_sa = module.iam.email
}

module "server_init" {
  source = "../../modules/k3s"
}

module "server" {
  source         = "../../modules/compute"
  name           = "${local.name}-server"
  zone           = local.zone
  subnet         = module.network.subnet
  node_sa        = module.iam.email
  machine_type   = var.machine_type
  startup_script = module.server_init.startup_script
  depends_on     = [module.firewall]
}

module "agent_init" {
  source = "../../modules/k3s"
  server = { private_ip = module.server.private_ip, instance_id = module.server.instance_id }
}

module "agent" {
  source         = "../../modules/compute"
  name           = "${local.name}-agent"
  zone           = local.zone
  subnet         = module.network.subnet
  node_sa        = module.iam.email
  machine_type   = var.machine_type
  startup_script = module.agent_init.startup_script
  depends_on     = [module.firewall]
}

output "cluster" {
  value = {
    project      = var.project_id
    zone         = local.zone
    server       = module.server.name
    agent        = module.agent.name
    machine_type = var.machine_type
  }
}
