import subprocess
from pathlib import Path
from typing import List, Dict

def _run(cmd: str):
    print(f"[remote-sync] {cmd}")
    subprocess.run(cmd, shell=True, check=True)

def _rsync_push(
    ssh: str,
    local: Path,
    remote: str,
    ignores: List[str],
):
    exclude_args = " ".join(f"--exclude '{p}'" for p in ignores)

    cmd = (
        f"rsync -az --delete "
        f"{exclude_args} "
        f"-e \"{ssh}\" "
        f"{local}/ "
        f"{remote}/"
    )

    _run(cmd)

def _rsync_pull(
    ssh: str,
    remote: str,
    local: Path,
):
    local.mkdir(parents=True, exist_ok=True)

    cmd = (
        f"rsync -az "
        f"-e \"{ssh}\" "
        f"{remote}/ "
        f"{local}/"
    )

    _run(cmd)

def sync(cfg: Dict):
    ssh_cfg = cfg["remote_sync"]["ssh"]
    sync_cfg = cfg["remote_sync"]

    user = ssh_cfg["user"]
    host = ssh_cfg["host"]
    port = ssh_cfg.get("port", 22)

    ssh = _build_ssh(cfg)

    push_paths = sync_cfg.get("push_paths", [])
    pull_paths = sync_cfg.get("pull_paths", [])
    ignore_paths = sync_cfg.get("ignore_paths", [])

    # Ensure remote base dirs exist
    for p in push_paths:
        remote = p["remote"]
        _run(f'{ssh} "mkdir -p {remote}"')

    # -------- PUSH --------
    for p in push_paths:
        local = Path(p["local"]).resolve()
        remote = p["remote"]

        if not local.exists():
            raise RuntimeError(f"Local path does not exist: {local}")

        print(f"\n→ PUSH {local} → {remote}")
        _rsync_push(
            ssh=ssh,
            local=local,
            remote=remote,
            ignores=ignore_paths,
        )

    # -------- PULL --------
    for p in pull_paths:
        remote = p["remote"]
        local = Path(p["local"]).resolve()

        print(f"\n← PULL {remote} → {local}")
        _rsync_pull(
            ssh=ssh,
            remote=remote,
            local=local,
        )

    print("\n✅ remote-sync complete")

def _build_ssh(cfg: dict) -> str:
    ssh_cfg = cfg["remote_sync"]["ssh"]

    # Option A: raw ssh command
    if "command" in ssh_cfg:
        return ssh_cfg["command"]

    # Option B: structured fields
    user = ssh_cfg.get("user")
    host = ssh_cfg.get("host")

    if not user or not host:
        raise RuntimeError(
            "Invalid ssh config. Provide either:\n"
            "  ssh.command\n"
            "OR\n"
            "  ssh.user + ssh.host"
        )

    port = ssh_cfg.get("port", 22)
    extra = ssh_cfg.get("extra_args", "")

    return f"ssh -p {port} {user}@{host} {extra}".strip()
