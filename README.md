# MLOps GitOps

This branch contains deployment configuration only. Keep source, Dockerfiles,
DAGs and workflows on main. Do not merge main into deploy or vice versa.

- k8s/base: shared resources. Do not apply the base directly.
- k8s/overlays/local: Harbor; existing Argo CD path k8s forwards here.
- k8s/overlays/gcp: K3s, Artifact Registry, internal services, no public ingress.
- argocd/: bootstrap templates per cluster, plus the optional monitoring stack.
  The app templates require manual sync. Never apply both apps to one cluster.
  **Do not overwrite the existing two-source local Application**: its second
  source overrides model deployments for the 15K demo. Review the effective
  multi-source diff in Argo CD before syncing.

Validate: `kubectl kustomize k8s` and `kubectl kustomize k8s/overlays/gcp`.
Review the resource list and PVC names before any sync. Do not prune on migration.

Local prerequisites in mlops-sentiment: harbor-secret, github-secret (GITHUB_TOKEN), database-credentials
(POSTGRES_USER, POSTGRES_PASSWORD, MYSQL_ROOT_PASSWORD), backend-runtime-secrets
(runtime configuration, including DB URLs, JWT and GitHub credentials).
Provide private Git credentials directly to Argo CD, never here.

GCP is **not ready for sync** while any image says not-published. Provision
the registry and artifact-registry pull secret, backend-env, crawler-env,
postgres-env, mysql-env, mongodb-env and broker-env outside Git. Confirm
broker auth in consumers, MLflow artifacts and the runtime model contract
before rollout. The shared model-service image is not the separate 15K override.

CI on main changes image tags in the selected overlay and per-model pins only.
For rollback, revert the relevant release commit on deploy and review the diff
before syncing. Do not force-push or copy the old flat manifests from main.
