"""Check ignored filenames and deployment wiring without creating real secrets."""

from pathlib import Path
import shutil
import subprocess

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("directory", ["", "backend/", "frontend/", "k8s/"])
def test_git_ignores_common_secret_paths_but_allows_templates(directory):
    if not shutil.which("git") or not (ROOT / ".git").exists():
        pytest.skip("Requires the repository checkout")
    for name in [
        ".env", ".env.local", ".env.production", ".env.production.local",
        ".env.database", "private.pem", "private.key", "credentials.json",
        "secrets.json", "service-account.json", ".npmrc",
    ]:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", directory + name], cwd=ROOT
        )
        assert result.returncode == 0, directory + name
    for name in [".env.example", ".env.database.example"]:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", directory + name], cwd=ROOT
        )
        assert result.returncode == 1, directory + name


@pytest.mark.parametrize("directory", ["backend", "frontend"])
def test_docker_ignore_has_secret_exclusions(directory):
    rules = (ROOT / directory / ".dockerignore").read_text().splitlines()
    for pattern in [
        "**/.env", "**/.env.*", "**/.npmrc", "**/*.pem", "**/*.key",
        "**/credentials.json", "**/secrets.json", "**/service-account*.json",
    ]:
        assert pattern in rules


def test_kubernetes_uses_secret_references_instead_of_literal_credentials():
    deployments = {
        doc["metadata"]["name"]: doc
        for doc in yaml.safe_load_all((ROOT / "k8s/spotify-app.yaml").read_text())
        if doc and doc.get("kind") == "Deployment"
    }
    for service, variables in [
        ("postgres", ["POSTGRES_USER", "POSTGRES_PASSWORD"]),
        ("mysql-hitl", ["MYSQL_ROOT_PASSWORD"]),
    ]:
        container = deployments[service]["spec"]["template"]["spec"]["containers"][0]
        env = {entry["name"]: entry for entry in container["env"]}
        for name in variables:
            assert "value" not in env[name]
            assert env[name]["valueFrom"]["secretKeyRef"] == {
                "name": "database-credentials", "key": name,
            }
    backend = deployments["backend"]["spec"]["template"]["spec"]["containers"][0]
    assert {"secretRef": {"name": "backend-runtime-secrets"}} in backend["envFrom"]
    assert not {"DATABASE_URL", "MYSQL_URL", "JWT_SECRET"} & {
        entry["name"] for entry in backend["env"]
    }


def test_backend_env_template_contains_no_usable_credentials():
    entries = {}
    for line in (ROOT / "backend/.env.example").read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            entries[key] = value
    for key in [
        "DATABASE_URL", "MYSQL_URL", "JWT_SECRET", "BOOTSTRAP_ADMIN_PASSWORD",
        "GITHUB_TOKEN", "AIRFLOW_AUTH", "SMTP_PASS",
    ]:
        assert entries[key] == ""


@pytest.mark.parametrize("filename", [".env.database.example", ".env.github.example"])
def test_kubernetes_secret_templates_have_empty_values(filename):
    for line in (ROOT / "k8s" / filename).read_text().splitlines():
        if line and not line.startswith("#"):
            _, value = line.split("=", 1)
            assert value == ""


def test_compose_passes_backend_env_only_at_runtime():
    compose = yaml.safe_load((ROOT / "docker-compose.yaml").read_text())
    backend = compose["services"]["backend"]
    assert backend["env_file"] == ["./backend/.env"]
    if isinstance(backend["build"], dict):
        assert "args" not in backend["build"]
