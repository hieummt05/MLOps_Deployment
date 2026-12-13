# MLOps GitOps

This branch contains deployment configuration only. Keep source, Dockerfiles,
DAGs and workflows on main. Do not merge main into deploy or vice versa.

- k8s/base: shared resources. Do not apply the base directly.
- k8s/overlays/local: Harbor; existing Argo CD path k8s forwards here.
- k8s/overlays/gcp: K3s, Artifact Registry, internal services, no public ingress.
- k8s/overlays/gcp-harbor: active private K3s demo, extending gcp with pinned
  Harbor digests. The bundled emotion image selects its tier via MODEL_TIER.
  Standard and Premium stay at zero replicas in this overlay; the shared base is unchanged.
  Auto Apply uses Basic then VIP. Bulk Auto Routing calls the isolated router
  once per row and then one of Basic, Pro or VIP. Evidently is excluded.
  Before first sync, provision the versioned classifier artifact outside Git:
  `kubectl -n mlops-sentiment create secret generic bulk-router-15k-v1 --from-file=weights.json=/private/path/bulk-router.json`.
  For updates use a new Secret name and change the overlay to keep rollback possible.
  MLflow is a separate empty tracking server; this demo does not load weights
  from it. Changes to the gcp image tags alone do not release new Harbor digests.
- argocd/: bootstrap templates per cluster, plus the optional monitoring stack.
  The GCP Harbor app auto-syncs changes from deploy, without prune, force or
  self-heal. Never apply both apps to one cluster.
  **Do not overwrite the existing two-source local Application**: its second
  source overrides model deployments for the 15K demo. Review the effective
  multi-source diff in Argo CD before syncing.

Validate: `kubectl kustomize k8s` and `kubectl kustomize k8s/overlays/gcp`.
Review the resource list and PVC names before any sync. Do not prune on migration.

Local prerequisites in mlops-sentiment: harbor-secret, github-secret (GITHUB_TOKEN), database-credentials
(POSTGRES_USER, POSTGRES_PASSWORD, MYSQL_ROOT_PASSWORD), backend-runtime-secrets
(runtime configuration, including DB URLs, JWT and GitHub credentials).
Provide private Git credentials directly to Argo CD, never here.

For the private demo, render `kubectl kustomize k8s/overlays/gcp-harbor`.
Use a read-only repository deploy key, a valid registry certificate on both
nodes, the demo-pull registry Secret and the six runtime Secrets below.
Never apply the local Application to this cluster. No public Ingress is required.
Open the frontend through port-forward on service/frontend, port 8501.

The separate Artifact Registry overlay is **not ready for sync** while any image says not-published. Provision
the registry and artifact-registry pull secret, backend-env, crawler-env,
postgres-env, mysql-env, mongodb-env and broker-env outside Git. Confirm
broker auth in consumers, MLflow artifacts and the runtime model contract
before rollout. The shared model-service image is not the separate 15K override.

The main push workflow changes app digests in gcp-harbor and records the source
trees in service-trees.json. Legacy manual workflows target separate overlays.
For rollback, revert the relevant release commit on deploy and review the diff
before syncing. Do not force-push or copy the old flat manifests from main.
