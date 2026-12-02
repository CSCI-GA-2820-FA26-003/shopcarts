# GitHub Webhook Verification

## Environment

- Repository: CSCI-GA-2820-FA26-003/shopcarts
- OpenShift project: liuqifan-dev
- EventListener: shopcarts-github
- Pipeline: shopcarts
- Shared PVC: shopcarts-workspace
- HTTPS endpoint:
  https://shopcarts-webhook-liuqifan-dev.apps.rm2.thpm.p1.openshiftapps.com
- Tested source revision: ccf109158605099f1ebf661efde7150004b85ec0

The trigger manifests were deployed from PR #104, branch
`tekton-github-triggers`, with the environment adjustments below.

## GitHub configuration

- Payload URL: the HTTPS endpoint above
- Content type: application/json
- Events: push
- SSL verification: enabled
- Active: enabled
- Shared secret: shopcarts-webhook-secret, key token

Secret values are intentionally omitted.

## Verification results

| Check | Expected | Actual |
| --- | --- | --- |
| EventListener readiness | Available and Ready | Both True |
| HTTPS connectivity | Valid TLS and reachable listener | Unsigned GET returned HTTP 400 without a TLS error |
| Signed master push sample | One PipelineRun with matching SHA | Passed |
| Pipeline execution | Clone and unit tests succeed | shopcarts-push-r8jgs succeeded |
| Unit tests | All pass, coverage at least 95% | 121 passed; coverage 98.94% |
| Signed push for another branch | No PipelineRun | None created during a 10-second observation |
| Signed push for another repository | No PipelineRun | None created during a 10-second observation |
| Invalid signature | No PipelineRun | None created during a 10-second observation |
| GitHub initial ping | Successful delivery | GitHub reported successful delivery |
| Real GitHub master push | Matching PipelineRun and commit SHA | Pending |

HTTP 202 from the EventListener acknowledges receipt. It does not
independently prove that signature validation or filtering succeeded.
The sample-event checks inspected PipelineRun creation separately.

## Commands used

```bash
oc get eventlistener shopcarts-github -n liuqifan-dev
oc port-forward -n liuqifan-dev service/el-shopcarts-github 18080:8080
oc get pipelineruns -n liuqifan-dev
oc get taskruns -n liuqifan-dev \
  -l tekton.dev/pipelineRun=shopcarts-push-r8jgs
oc logs -n liuqifan-dev shopcarts-push-r8jgs-test-pod \
  -c step-unit-tests
oc apply -n liuqifan-dev -f .tekton/webhook-route.yaml
```

Python standard-library scripts submitted HMAC-SHA256-signed sample
events through the port-forward, checked PipelineRun counts, and
compared the generated revision parameter with the submitted commit SHA.
Negative cases changed the branch, repository, or signature.

## Deployment issues and adjustments

1. The original listener ServiceAccount could not read cluster-scoped
   ClusterInterceptors. The project owner could not create
   ClusterRoleBindings. The existing pipeline ServiceAccount was verified
   to have the required cluster read permissions. The EventListener was
   changed to use it and received a project-scoped RoleBinding for the
   listener's namespace permissions.

2. Clone initially failed because runAsNonRoot could not verify the
   image's named user, tekton. The TriggerTemplate was patched to set
   taskRunTemplate.podTemplate.securityContext.runAsNonRoot to true and
   runAsUser to the first UID in this project's assigned UID range.
   The tested UID was 1011700000. Other projects must derive their own
   allowed UID instead of copying this value.

3. The test database Deployment had zero replicas. It was restored with:

   ```bash
   oc scale deployment/shopcarts-test-db --replicas=1 -n liuqifan-dev
   oc rollout status deployment/shopcarts-test-db -n liuqifan-dev
   ```

   Database login was then verified before retrying the signed event.

The ServiceAccount and UID adjustments are reproduced by running:

    python3 scripts/configure-webhook-sandbox.py --namespace liuqifan-dev

Apply the trigger manifests before running this script. The script checks
the existing pipeline ServiceAccount's cluster read permissions, applies
the namespace Role and RoleBinding, and derives the UID from the target
namespace. It does not create Secrets or grant cluster-scoped permissions.
Re-run it after reapplying trigger manifests that reset these settings.

The script completed successfully in liuqifan-dev.

## Remaining verification

After a real push to master, record the GitHub delivery status,
delivery ID, pushed commit SHA, resulting PipelineRun name, and final
PipelineRun status. A successful initial ping alone does not verify
a push-triggered pipeline.
