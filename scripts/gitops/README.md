# GitOps release from main

GitHub Actions checks out main for source and deploy separately for desired state.
Never merge these branches. The flat main/k8s files are legacy (local scripts and
paper experiments), **not** CI input. Argo CD reads only deploy. An image push or
a Git commit is not a successful rollout; check the effective Argo CD diff,
sync status and /predict before declaring a release healthy.

- ci.yml: main pushes run only the gcp-harbor job on the dedicated
  mlops-gcp-harbor runner. Compare service Git tree IDs to the last release
  on deploy, not to a possibly failed/skipped previous workflow. Build
  collector, crawler, backend and frontend when changed. Unrelated pushes
  validate and skip publishing. Dispatch gcp-harbor manually to preview
  (dry_run=true) or rebuild all four (false). The bundled model and MLflow
  are independent releases; never replace the 15K bundle with model/Dockerfile.
  The deploy commit stores service-trees.json and Harbor digests together.
  Argo CD watches k8s/overlays/gcp-harbor with auto-sync, no prune or self-heal.
  A successful Actions job means desired state published, not rollout verified.
- GCP runner: private repo only, trusted writers. Use a dedicated non-sudo user,
  rootless Podman, Harbor CA in /etc/containers/certs.d/10.43.0.99/ca.crt,
  Git, PyYAML and kubectl (render only). Keep GCP_HARBOR_USERNAME and
  GCP_HARBOR_PASSWORD as Actions secrets for the mlops pull/push project
  robot. Rotate the robot and demo-pull separately before expiry. No kubeconfig
  or Argo admin credential needed on the runner. Test with:
  GITOPS_CHECKOUT=../deploy python3 scripts/gitops/test_harbor.py -v
- manual_build_deploy_model_service.yml: one named tier and one version/stage.
  The backend defaults to Basic. A numeric version is strict; stages preserve
  legacy fallback. Existing second-source overrides in Docker Desktop can take
  precedence over the GitHub model deployments.
- manual_deploy_model.yml: refresh Basic by changing a pod annotation, retaining
  the current pin. This is a Git change, not a direct kubectl restart.
- No workflow copies DAGs or starts training in the release job. Use the
  separate manual training workflows. Local trainer builds retain the legacy
  latest tag for Airflow. No registry pushes in preview mode.

Legacy manual local / Artifact Registry jobs only: self-hosted Linux, Git, Python 3.9+ with PyYAML 6, kubectl with
Kustomize v5 and Docker. Grant GITHUB_TOKEN contents:write for deploy. Configure
HARBOR_USERNAME and HARBOR_PASSWORD for localhost:30080 and provide the existing
mlops/sentiment-base:latest. For GCP publication only, explicitly set the repo
variable ENABLE_GCP_GITOPS=true after configuring the runner's gcloud identity,
Artifact Registry and cluster pull access. GCP uses the local Harbor model base
at build time, not at runtime. Do not enable on an untrusted runner.

Test against a separate clean deploy checkout (no registry or cluster needed):

    GITOPS_CHECKOUT=../deploy python3 scripts/gitops/test_release.py -v
    python3 scripts/gitops/test_model_pin.py

The release helper edits the given checkout even in preview. Only run it in
a disposable checkout. Concurrent pushes cannot overwrite the deploy branch;
on a rejected push inspect the new diff and rerun from current main. To undo a
release, revert its commit on deploy, then review the diff in Argo CD.
