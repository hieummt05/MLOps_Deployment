# One-time root, deliberately separate from the disposable demo.
module "services" {
  source     = "../modules/project-services"
  project_id = var.project_id
  services = toset(concat([
    "compute.googleapis.com",
    "storage.googleapis.com",
    "iam.googleapis.com",
    "iap.googleapis.com",
    "oslogin.googleapis.com"
  ], var.create_registry ? ["artifactregistry.googleapis.com"] : []))
}

module "storage" {
  source     = "../modules/storage"
  project_id = var.project_id
  region     = var.region
  depends_on = [module.services]
}

module "registry" {
  count      = var.create_registry ? 1 : 0
  source     = "../modules/artifact-registry"
  project_id = var.project_id
  region     = var.region
  depends_on = [module.services]
}

output "state_bucket" {
  value = module.storage.buckets.state
}

output "model_bucket" {
  value = module.storage.buckets.models
}

output "registry" {
  value = one(module.registry[*].url)
}
