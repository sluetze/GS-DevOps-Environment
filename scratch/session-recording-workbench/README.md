# Session-recording workbench image (scratch)

Experimental. Rebuilds a default Red Hat OpenShift AI workbench image (code-server or JupyterLab) so that every interactive terminal is recorded with [tlog](https://github.com/Scribery/tlog). Recordings are JSON lines on the container log stream, where OpenShift Logging picks them up and forwards them to the SIEM.

Intended for IT-Grundschutz OPS.1.1.5.A3 and A11 (logging configuration, extended logging scope) on the developer workbenches. Not yet referenced from the architecture documents.

## How it works

The upstream images ([opendatahub-io/notebooks](https://github.com/opendatahub-io/notebooks)) are built hermetically by Red Hat. This Containerfile builds on top of them instead of forking that build, so packages and CVE fixes stay those of the supported image.

| Piece | Purpose |
|---|---|
| `SHELL=/usr/bin/tlog-rec-session`, `TLOG_REC_SESSION_SHELL=/bin/bash` | code-server, VS Code and Jupyter terminals start the recorder, which starts bash |
| `tlog-rec-session.conf` (root, 0444) | Output and window size recorded, keystrokes not (passwords); rate limit delays instead of dropping |
| `vscode-machine-settings.json` | Pins the VS Code terminal profile and the task (automation) profile to the recorder; rewritten on every start |
| `jupyter-tlog.json` | Sets terminado's shell command for JupyterLab terminals |
| `workbench-entrypoint.sh` | Adds a passwd entry for the random UID, points the recorder at PID 1's stdout (or a file copied there by `tail`), refuses to start if recording was reconfigured via env, then runs the original start command |
| setuid bit removed from `tlog-rec-session` | In a container all processes share the unset audit session ID, so tlog's per-session lock would leave every terminal after the first unrecorded. Without the bit the lock always fails and every terminal is recorded; the entrypoint refuses to start otherwise |
| `libutempter-stub.so` via `LD_PRELOAD` | `restricted-v2` sets `no_new_privs`, so the setgid `utempter` helper cannot run. tlog treats that as fatal (`Failed setting up the I/O tap`) and Jupyter/code-server terminals close with EOF. The stub makes `utempter_add_record` / `utempter_remove_record` succeed without writing utmp |

## Build on OpenShift

`openshift/` holds a Docker-strategy BuildConfig per variant. The Containerfile only uses features of the OpenShift Docker build strategy (no `COPY --chmod`, heredocs or `RUN --mount`).

| Manifest | Purpose |
|---|---|
| `base-imagestreams.yaml` | Imports the RHOAI base images by version tag (`v3.5.5`) with `referencePolicy: Local`, so the build pulls through the internal registry (cluster pull secret, mirror via IDMS) |
| `buildconfig-*.yaml` | Builds from Git (`contextDir: scratch/session-recording-workbench`), mounts the entitlement secret, rebuilds when the base tag changes |
| `output-imagestreams.yaml`, `rbac.yaml` | Build output in `workbench-images`; all service accounts may pull it (workbench pods run in the users' projects) |
| `workbench-imagestreams.yaml` | Registers both images as workbench images in the OpenShift AI dashboard (`redhat-ods-applications`) |

`tlog` comes from RHEL 9 AppStream, not UBI, so the build needs entitlement certificates. Copy them from the cluster (needs cluster-admin; [Red Hat docs](https://docs.redhat.com/en/documentation/openshift_container_platform/4.22/html/builds_using_buildconfig/running-entitled-builds)):

```sh
oc apply -f openshift/namespace.yaml
# Use create, not apply: apply stores the whole object in
# kubectl.kubernetes.io/last-applied-configuration and entitlement
# certs exceed the 256Ki annotation limit.
oc get secret etc-pki-entitlement -n openshift-config-managed -o json \
  | jq '{apiVersion, kind, type, data, metadata: {name: "etc-pki-entitlement"}}' \
  | oc create -n workbench-images -f -
oc apply -k openshift/                  # the ConfigChange trigger starts both builds
oc logs -f bc/codeserver-tlog -n workbench-images
```

With Satellite or a repository mirror, mount a `.repo` ConfigMap at `/etc/yum.repos.d` instead (commented out in the BuildConfigs). The BuildConfigs build from `claude/session-recording-workbench-1797025595` (path not on `main` yet); change `ref` after merge.

Locally on a subscribed RHEL host:

```sh
podman build -f Containerfile --build-arg-file build-args/codeserver.conf -t workbench-codeserver-tlog .
podman build -f Containerfile --build-arg-file build-args/jupyter-minimal.conf -t workbench-jupyter-tlog .
```

Replay a session from the SIEM export with `tlog-play -r file -i recordings.jsonl`, filtered by the `rec` field.

## Not recorded

- Jupyter kernel cells, including `!cmd` and `subprocess`. Cover with ACS runtime process monitoring.
- `oc exec` / `oc rsh` into the pod (they do not use `$SHELL`). Covered by the Kubernetes API audit log.
- Files edited in the IDE editor. The workspace PVC and Git history are the evidence there.
- A user can change the VS Code terminal profile or `~/.jupyter` config during a session. Such changes are made from the editor, are reverted at restart (VS Code only), and any terminal used to do it was recorded.

## Limits

- Recording is accountability, not tamper-proofing: the user owns every process in the pod and can write forged lines to stdout. Lines leave the pod immediately and carry pod, namespace and node metadata added by the collector, so deletion after the fact is not possible.
- Block `SHELL`, `TLOG_*` and `LD_PRELOAD` overrides on `Notebook` resources with an admission policy (ACS or ValidatingAdmissionPolicy). The entrypoint also refuses to start with them.
- Every terminal starts with three lines from tlog about the lock directory. They are harmless and appear in the recording.
- Not yet built on a cluster. Recorder, entrypoint and config were tested with tlog built from source, running as a random UID with `no_new_privs` in a separate PID namespace.
