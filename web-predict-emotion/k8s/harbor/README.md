# Local Harbor

Harbor is installed by Helm into the local k3d cluster and exposed on `localhost:8083`.

```bash
bash web-predict-emotion/k8s/harbor/install-harbor.sh
docker login localhost:8083 -u admin -p Harbor12345
```

Create the `mlops` project in the Harbor UI before running GitHub Actions.

For GitHub Actions self-hosted runner secrets:

- `HARBOR_HOST=localhost:8083`
- `HARBOR_PROJECT=mlops`
- `HARBOR_USERNAME=admin`
- `HARBOR_PASSWORD=Harbor12345`

For Kubernetes image pulls:

```bash
kubectl -n mlops-sentiment create secret docker-registry harbor-creds \
  --docker-server=localhost:8083 \
  --docker-username=admin \
  --docker-password=Harbor12345
```
