"""Illustrative Kubernetes executor for the Remediation Engine.

Requires `kubernetes` (pip install kubernetes). Not covered by the test suite.
"""

from __future__ import annotations


def make_executor(namespace: str = "default"):
    from kubernetes import client, config  # type: ignore[import-not-found]

    config.load_kube_config()
    apps = client.AppsV1Api()

    def execute(action: str, component: str) -> bool:
        if action == "restart_container":
            body = {"spec": {"template": {"metadata": {"annotations": {"arcos/restartedAt": "now"}}}}}
            apps.patch_namespaced_deployment(component, namespace, body)
            return True
        if action == "scale_out":
            dep = apps.read_namespaced_deployment(component, namespace)
            dep.spec.replicas = (dep.spec.replicas or 1) + 1
            apps.patch_namespaced_deployment(component, namespace, dep)
            return True
        return False  # unsupported action → counts as a failed attempt

    return execute
