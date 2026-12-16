#!/usr/bin/env bash
# Entrypoint for the session-recording workbench: prepares the recorder's
# prerequisites, then execs the original workbench start command.
set -euo pipefail

# tlog needs a passwd entry for the running (random) UID.
if ! getent passwd "$(id -u)" >/dev/null 2>&1; then
    if [ -w /etc/passwd ]; then
        echo "${USER_NAME:-default}:x:$(id -u):0:Workbench user:${HOME:-/opt/app-root/src}:/bin/bash" >> /etc/passwd
    else
        passwd_file="$(mktemp /tmp/passwd.XXXXXX)"
        { cat /etc/passwd
          echo "${USER_NAME:-default}:x:$(id -u):0:Workbench user:${HOME:-/opt/app-root/src}:/bin/bash"
        } > "${passwd_file}"
        export NSS_WRAPPER_PASSWD="${passwd_file}" NSS_WRAPPER_GROUP=/etc/group
        # Keep utempter stub + jemalloc; add nss_wrapper for the random UID.
        export LD_PRELOAD="/usr/lib64/libutempter-stub.so:libnss_wrapper.so:/usr/lib64/libjemalloc.so.2"
    fi
fi

# Ensure utempter stub is loaded (pod spec may override LD_PRELOAD to jemalloc only).
case ":${LD_PRELOAD:-}:" in
    *:/usr/lib64/libutempter-stub.so:*|*libutempter-stub.so:*) ;;
    *) export LD_PRELOAD="/usr/lib64/libutempter-stub.so${LD_PRELOAD:+:${LD_PRELOAD}}" ;;
esac

# Refuse to start if recording was redirected through the pod spec.
for var in TLOG_REC_SESSION_CONF_TEXT TLOG_REC_SESSION_CONF_FILE; do
    if [ -n "${!var:-}" ]; then
        echo "FATAL: ${var} is set; terminal session recording must not be reconfigured." >&2
        exit 1
    fi
done
if [ "${SHELL}" != "/usr/bin/tlog-rec-session" ]; then
    echo "FATAL: SHELL was overridden (${SHELL}); terminal session recording is mandatory." >&2
    exit 1
fi

# Recording sink. tlog writes to ${TLOG_SINK}; point it at the container log stream.
# Preferred: PID 1's stdout (runc/crun hand the stdio pipes to the container user).
# Fallback: a file that a background tail copies to stdout.
TLOG_SINK=/tmp/.workbench-tlog/recordings.jsonl
mkdir -p "$(dirname "${TLOG_SINK}")"
rm -f "${TLOG_SINK}"
if ( : >> /proc/1/fd/1 ) 2>/dev/null; then
    ln -s /proc/1/fd/1 "${TLOG_SINK}"
else
    : > "${TLOG_SINK}"
    tail -n +1 -F "${TLOG_SINK}" 2>/dev/null &
fi

# tlog's session lock must fail, otherwise only the first terminal is recorded.
if [ -w /var/run/tlog ] || [ -u /usr/bin/tlog-rec-session ]; then
    echo "FATAL: tlog session lock is usable; terminals after the first would not be recorded." >&2
    exit 1
fi

# code-server: Machine settings take precedence over User settings. They are
# rewritten on every start so that edits do not survive a restart.
machine_dir="${HOME:-/opt/app-root/src}/.local/share/code-server/Machine"
mkdir -p "${machine_dir}"
cp -f /etc/workbench-tlog/vscode-machine-settings.json "${machine_dir}/settings.json"

# OpenShift's Docker build strategy serializes an empty image CMD as
# ["/bin/sh","-c","null"]. Drop that artifact so it is not treated as a
# command override (would exec the literal "null" and exit 127).
if [ "$#" -eq 3 ] && [ "$1" = "/bin/sh" ] && [ "$2" = "-c" ] && [ "$3" = "null" ]; then
    set --
fi

# Arguments that look like options go to the workbench command; anything else replaces it.
if [ "$#" -gt 0 ] && [ "${1#-}" = "$1" ]; then
    exec "$@"
fi
exec ${WORKBENCH_CMD} "$@"
