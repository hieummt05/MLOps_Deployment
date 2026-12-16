mock_provider "google" {}
variables { project_id = "demo-mlops-123" }

run "default_pair" {
  command = plan
  override_module {
    target  = module.server
    outputs = { name = "mlops-k3s-demo-server", private_ip = "10.60.0.2", instance_id = "111" }
  }
  assert {
    condition     = output.cluster.zone == "asia-southeast1-a" && output.cluster.machine_type == "e2-standard-4" && output.cluster.agent == "mlops-k3s-demo-agent"
    error_message = "Unexpected cluster topology."
  }
  assert {
    condition     = strcontains(module.agent_init.startup_script, "https://10.60.0.2:6443") && strcontains(module.agent_init.startup_script, "Server instance: 111") && strcontains(module.agent_init.startup_script, "--token-file") && strcontains(module.server_init.startup_script, "--agent-token-file")
    error_message = "Join via the server private address and a dedicated agent token."
  }
}

run "smaller_nodes" {
  command = plan
  variables { machine_type = "e2-standard-2" }
  assert {
    condition     = module.server.name == "mlops-k3s-demo-server" && output.cluster.machine_type == "e2-standard-2"
    error_message = "Smaller demo configuration not applied."
  }
}

run "reject_unplanned_machine" {
  command = plan
  variables { machine_type = "a2-highgpu-1g" }
  expect_failures = [var.machine_type]
}

run "private_cluster_ingress" {
  command = plan
  module { source = "../../modules/firewall" }
  variables {
    name    = "demo"
    network = "demo"
    node_sa = "nodes@demo-mlops-123.iam.gserviceaccount.com"
  }
  assert {
    condition     = tolist(google_compute_firewall.iap.source_ranges) == tolist(["35.235.240.0/20"]) && one(google_compute_firewall.iap.allow).ports == tolist(["22"])
    error_message = "IAP SSH must be the only externally allowed connection."
  }
  assert {
    condition     = one(google_compute_firewall.cluster.source_service_accounts) == var.node_sa && one(google_compute_firewall.cluster.target_service_accounts) == var.node_sa && alltrue([for rule in google_compute_firewall.cluster.allow : rule.protocol == "tcp" ? toset(rule.ports) == toset(["6443", "10250"]) : rule.protocol == "udp" && toset(rule.ports) == toset(["8472"])])
    error_message = "Limit API, kubelet and Flannel to the cluster nodes."
  }
}
