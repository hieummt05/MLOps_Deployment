mock_provider "google" {}
variables { project_id = "demo-mlops-123" }

run "separate_persistent_buckets" {
  command = plan
  assert {
    condition     = output.state_bucket == "demo-mlops-123-k3s-tfstate" && output.model_bucket == "demo-mlops-123-k3s-models" && output.registry == null
    error_message = "Keep state and artifacts separate; registry should be opt-in."
  }
}

run "optional_registry" {
  command = plan
  variables { create_registry = true }
  assert {
    condition     = output.registry == "asia-southeast1-docker.pkg.dev/demo-mlops-123/mlops-k3s"
    error_message = "Image registry must be provisioned in the selected project and region."
  }
}
