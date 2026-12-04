from pathlib import Path

import pytest
import yaml

from app.shared.settings import Settings

K8S = Path(__file__).resolve().parent.parent / "k8s" / "base"
OVERLAYS = K8S.parent / "overlays"
FILES = ["configmap.yaml", "redis.yaml", "api.yaml", "worker.yaml"]


def load(name: str) -> list[dict]:
    return [d for d in yaml.safe_load_all((K8S / name).read_text()) if d]


def by_kind(kind: str) -> list[dict]:
    return [d for f in FILES for d in load(f) if d["kind"] == kind]


def deployment(name: str) -> dict:
    return next(d for d in by_kind("Deployment") if d["metadata"]["name"] == name)


def container(name: str) -> dict:
    return deployment(name)["spec"]["template"]["spec"]["containers"][0]


def test_kustomization_lists_every_manifest() -> None:
    resources = yaml.safe_load((K8S / "kustomization.yaml").read_text())["resources"]
    assert set(FILES) <= set(resources)


def test_configmap_keys_are_real_settings() -> None:
    fields = {name.upper() for name in Settings.model_fields}
    data = by_kind("ConfigMap")[0]["data"]
    assert set(data) <= fields, set(data) - fields


def test_configmap_values_pass_settings_validation() -> None:
    data = {k.lower(): v for k, v in by_kind("ConfigMap")[0]["data"].items()}
    Settings(_env_file=None, **data)


def test_redis_url_points_at_the_redis_service() -> None:
    redis_service = next(s for s in by_kind("Service") if s["metadata"]["name"] == "redis")
    url = by_kind("ConfigMap")[0]["data"]["REDIS_URL"]
    assert url.startswith(f"redis://{redis_service['metadata']['name']}:")


@pytest.mark.parametrize("name", ["api", "worker"])
def test_app_pods_load_config_and_secrets(name: str) -> None:
    sources = container(name)["envFrom"]
    refs = {next(iter(s.values()))["name"] for s in sources}
    assert refs == {"docproc-config", "docproc-secrets"}


def test_worker_runs_the_worker_entrypoint_and_scales() -> None:
    assert container("worker")["command"] == ["python", "-m", "app.document.presentation.worker"]
    assert deployment("worker")["spec"]["replicas"] >= 2


def test_api_has_health_and_readiness_probes_on_its_port() -> None:
    api = container("api")
    assert api["livenessProbe"]["httpGet"]["path"] == "/health"
    assert api["readinessProbe"]["httpGet"]["path"] == "/ready"
    assert api["ports"][0]["containerPort"] == 8000


def test_every_container_declares_resources() -> None:
    for name in ("api", "worker", "redis"):
        c = container(name)
        assert {"requests", "limits"} <= set(c["resources"])


def test_pods_do_not_escalate_privileges() -> None:
    for name in ("api", "worker"):
        assert container(name)["securityContext"]["allowPrivilegeEscalation"] is False


def test_local_overlay_uses_a_locally_built_image_that_is_never_pulled_as_latest() -> None:
    overlay = yaml.safe_load((OVERLAYS / "local" / "kustomization.yaml").read_text())
    assert overlay["resources"] == ["../../base"]
    image = overlay["images"][0]
    assert image["newName"] == "docproc"
    # Kubernetes pulls ":latest" always, which would bypass the local image.
    assert image["newTag"] not in ("", "latest")
