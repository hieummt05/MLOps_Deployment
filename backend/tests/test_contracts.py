import ast
import json
from pathlib import Path
from fastapi.routing import APIRoute
from app import create_app
from core.security import create_access_token


def test_route_and_parameter_inventory():
    expected = json.loads((Path(__file__).parent / "api_contract.json").read_text())
    assert len(expected) == 52  # All decorators in the pre-refactor workspace.
    application = create_app(initialize_resources=False, start_worker=False)
    paths = application.openapi()["paths"]
    import importlib, inspect, pkgutil
    import api.routes

    handlers = {}
    for module in pkgutil.iter_modules(api.routes.__path__):
        handlers.update(vars(importlib.import_module("api.routes." + module.name)))
    for record in expected:
        for prefix in ("", "/api"):
            assert record["method"].lower() in paths[prefix + record["path"]]
            assert list(inspect.signature(handlers[record["handler"]]).parameters) == [
                p["name"] for p in record["parameters"]
            ]
            # AST comparison keeps defaults, annotations and form/upload/dependency
            # markers stable, not just the names of Python arguments.
            node = ast.parse(inspect.getsource(handlers[record["handler"]])).body[0]
            defaults = [None] * (len(node.args.args) - len(node.args.defaults)) + list(
                node.args.defaults
            )
            for argument, default, baseline in zip(
                node.args.args, defaults, record["parameters"]
            ):
                assert (
                    ast.unparse(argument.annotation) if argument.annotation else None
                ) == baseline["annotation"]
                normalize = lambda value: (
                    ast.dump(ast.parse(value, mode="eval"))
                    if value is not None
                    else None
                )
                assert normalize(
                    ast.unparse(default) if default is not None else None
                ) == normalize(baseline["default"])
    assert sum(len(methods) for methods in paths.values()) == len(expected) * 2


def test_routes_are_only_http_adapters():
    for path in (Path(__file__).parents[1] / "api/routes").glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                assert (
                    node.attr
                    not in {
                        "query",
                        "insert_one",
                        "insert_many",
                        "find",
                        "find_one",
                        "post",
                        "get",
                    }
                    or isinstance(node.value, ast.Name)
                    and node.value.id == "api_router"
                )


def test_login_and_alias(client):
    for prefix in ("", "/api"):
        response = client.post(
            prefix + "/login", data={"username": "admin", "password": "test-password"}
        )
        assert response.status_code == 200
        assert response.json()["token_type"] == "bearer"
        assert response.json()["role"] == "admin"
    assert (
        client.post(
            "/login", data={"username": "admin", "password": "wrong"}
        ).status_code
        == 400
    )
    assert (
        client.get("/projects", headers={"Authorization": "Bearer invalid"}).status_code
        == 401
    )


def test_workspace_permissions(client):
    headers = {"Authorization": "Bearer " + create_access_token({"sub": "alice"})}
    assert client.get("/projects/1", headers=headers).status_code == 403
    assert client.get("/projects/2", headers=headers).status_code == 200


def test_import_has_no_infrastructure_effects():
    import subprocess, sys

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import app; from db.runtime import runtime; assert runtime.engine is None; assert runtime.mongo_client is None; import threading; assert len(threading.enumerate()) == 1",
        ],
        cwd=Path(__file__).parents[1],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_backend_module_dependencies_are_acyclic():
    root = Path(__file__).parents[1]
    modules = {
        ".".join(path.relative_to(root).with_suffix("").parts): path
        for path in root.rglob("*.py")
        if "tests" not in path.relative_to(root).parts
    }
    graph = {name: set() for name in modules}
    for name, path in modules.items():
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                targets = [node.module] + [
                    node.module + "." + alias.name for alias in node.names
                ]
            else:
                continue
            graph[name].update(target for target in targets if target in graph)
    visited = set()

    def visit(name, trail):
        assert name not in trail, " -> ".join(trail + [name])
        if name in visited:
            return
        for dependency in graph[name]:
            visit(dependency, trail + [name])
        visited.add(name)

    for name in graph:
        visit(name, [])
