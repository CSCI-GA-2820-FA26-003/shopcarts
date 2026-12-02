"""Configure an existing Tekton EventListener for an OpenShift Sandbox."""
import argparse
import json
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--namespace", required=True)
args = parser.parse_args()
namespace = args.namespace


def oc(*arguments):
    return subprocess.check_output(
        ["oc", *arguments], text=True
    ).strip()


def get_resource(*arguments):
    return json.loads(oc("get", *arguments, "-o", "json"))


# Check prerequisites before changing configuration.
ns = get_resource("namespace", namespace)
uid = int(
    ns["metadata"]["annotations"]["openshift.io/sa.scc.uid-range"]
    .split("/")[0]
)
get_resource("serviceaccount", "pipeline", "-n", namespace)
get_resource("eventlistener", "shopcarts-github", "-n", namespace)
template = get_resource(
    "triggertemplate", "shopcarts-github-push", "-n", namespace
)

for resource in ("clusterinterceptors", "clustertriggerbindings"):
    result = oc(
        "auth", "can-i", "list", f"{resource}.triggers.tekton.dev",
        f"--as=system:serviceaccount:{namespace}:pipeline",
    )
    if result != "yes":
        raise SystemExit(f"pipeline ServiceAccount cannot list {resource}")

resources = template["spec"]["resourcetemplates"]
runs = [r for r in resources if r.get("kind") == "PipelineRun"]
if len(runs) != 1:
    raise SystemExit("Expected exactly one PipelineRun in the TriggerTemplate")

security = runs[0]["spec"].setdefault(
    "taskRunTemplate", {}
).setdefault("podTemplate", {}).setdefault("securityContext", {})
security.update({"runAsNonRoot": True, "runAsUser": uid})

role = {
    "apiVersion": "rbac.authorization.k8s.io/v1",
    "kind": "Role",
    "metadata": {
        "name": "shopcarts-trigger-listener",
        "namespace": namespace,
    },
    "rules": [
        {
            "apiGroups": ["triggers.tekton.dev"],
            "resources": [
                "eventlisteners", "triggerbindings", "interceptors",
                "triggertemplates", "triggers",
            ],
            "verbs": ["get", "list", "watch"],
        },
        {
            "apiGroups": [""],
            "resources": ["configmaps"],
            "verbs": ["get", "list", "watch"],
        },
        {
            "apiGroups": [""],
            "resources": ["secrets"],
            "resourceNames": ["shopcarts-webhook-secret"],
            "verbs": ["get"],
        },
        {
            "apiGroups": ["tekton.dev"],
            "resources": ["pipelineruns"],
            "verbs": ["create"],
        },
        {
            "apiGroups": [""],
            "resources": ["events"],
            "verbs": ["create", "patch"],
        },
    ],
}
binding = {
    "apiVersion": "rbac.authorization.k8s.io/v1",
    "kind": "RoleBinding",
    "metadata": {
        "name": "shopcarts-trigger-pipeline",
        "namespace": namespace,
    },
    "subjects": [{
        "kind": "ServiceAccount",
        "name": "pipeline",
        "namespace": namespace,
    }],
    "roleRef": {
        "apiGroup": "rbac.authorization.k8s.io",
        "kind": "Role",
        "name": "shopcarts-trigger-listener",
    },
}

subprocess.run(
    ["oc", "apply", "-f", "-"],
    input=json.dumps({
        "apiVersion": "v1", "kind": "List", "items": [role, binding],
    }),
    text=True,
    check=True,
)
print(oc(
    "patch", "triggertemplate", "shopcarts-github-push",
    "-n", namespace, "--type=merge", "-p",
    json.dumps({"spec": {"resourcetemplates": resources}}),
))
print(oc(
    "patch", "eventlistener", "shopcarts-github",
    "-n", namespace, "--type=merge", "-p",
    json.dumps({"spec": {"serviceAccountName": "pipeline"}}),
))
print(f"Configured {namespace} with assigned UID {uid}")
