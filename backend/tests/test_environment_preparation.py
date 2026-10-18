"""The setup helper is tested with synthetic values in a temporary directory."""

import importlib.util
from pathlib import Path
import stat

import pytest

SOURCE = Path(__file__).resolve().parents[2] / "scripts/prepare_kubernetes_env.py"
spec = importlib.util.spec_from_file_location("prepare_kubernetes_env", SOURCE)
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


@pytest.fixture
def local_files(tmp_path):
    (tmp_path / "backend").mkdir()
    (tmp_path / "k8s").mkdir()
    (tmp_path / "backend/.env").write_text(
        "# retained\nDATABASE_URL=\nMYSQL_URL=\nJWT_SECRET=synthetic-jwt\n"
        "BOOTSTRAP_ADMIN_PASSWORD=synthetic-bootstrap\n"
    )
    return tmp_path


def test_encodes_urls_but_preserves_raw_database_credentials(local_files):
    prepared = helper.prepare_contents(local_files, "synthetic@:/?#%$", "synthetic:@#")
    backend = prepared[local_files / "backend/.env"]
    assert "synthetic%40%3A%2F%3F%23%25%24@postgres" in backend
    assert "synthetic%3A%40%23@mysql-hitl" in backend
    assert "JWT_SECRET=synthetic-jwt\n" in backend
    assert "BOOTSTRAP_ADMIN_PASSWORD=synthetic-bootstrap\n" in backend
    assert "POSTGRES_PASSWORD=synthetic@:/?#%$\n" in prepared[local_files / "k8s/.env.database"]


@pytest.mark.parametrize("password", ["", "leading\nline", "trailing ", "\0invalid"])
def test_rejects_unsafe_values_without_touching_files(local_files, password):
    path = local_files / "backend/.env"
    before = path.read_bytes()
    with pytest.raises(ValueError):
        helper.prepare_contents(local_files, password, "synthetic-mysql")
    assert path.read_bytes() == before
    assert not (local_files / "k8s/.env.database").exists()


def test_private_write_and_rerun_preserve_unrelated_values(local_files):
    prepared = helper.prepare_contents(local_files, "synthetic-pg", "synthetic-mysql")
    for path, content in prepared.items():
        helper.write_private(path, content)
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    again = helper.prepare_contents(local_files, "synthetic-pg", "synthetic-mysql")
    assert again == prepared


def test_refuses_to_overwrite_a_symlink(local_files):
    (local_files / "k8s/.env.database").symlink_to(local_files / "backend/.env")
    with pytest.raises(ValueError, match="symlink"):
        helper.prepare_contents(local_files, "synthetic-pg", "synthetic-mysql")


def test_duplicate_keys_are_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        helper.update_lines("DATABASE_URL=\nDATABASE_URL=\n", {"DATABASE_URL": "synthetic"})
