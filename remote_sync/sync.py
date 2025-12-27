import subprocess
from pathlib import Path, PurePosixPath
from typing import Dict, List, Tuple


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def _run(cmd: str):
    print(f"[remote-sync] {cmd}")
    subprocess.run(cmd, shell=True, check=True)


def _get_ssh_transport(cfg: Dict) -> Tuple[str, str]:
    """
    Returns:
      ssh_cmd    -> used for rsync -e "<ssh_cmd>"
      ssh_target -> user@host used for rsync destination
    """
    ssh_cfg = cfg["remote_sync"]["ssh"]

    # Case 1: raw ssh command + explicit target
    if "command" in ssh_cfg:
        if "target" not in ssh_cfg:
            raise RuntimeError(
                "When using ssh.command, you must also specify ssh.target "
                "(e.g. root@host)"
            )
        return ssh_cfg["command"], ssh_cfg["target"]

    # Case 2: structured ssh config
    user = ssh_cfg.get("user")
    host = ssh_cfg.get("host")
    if not user or not host:
        raise RuntimeError(
            "Invalid ssh config. Provide either:\n"
            "  ssh.command + ssh.target\n"
            "OR\n"
            "  ssh.user + ssh.host"
        )

    port = ssh_cfg.get("port", 22)
    extra = ssh_cfg.get("extra_args", "").strip()

    ssh_cmd = f"ssh -p {port} {extra}".strip()
    ssh_target = f"{user}@{host}"

    return ssh_cmd, ssh_target


# ------------------------------------------------------------
# rsync primitives
# ------------------------------------------------------------

def _rsync_push(
    ssh_cmd: str,
    ssh_target: str,
    local,
    remote: str,
    ignores: List[str],
):
    exclude_args = " ".join(f"--exclude '{p}'" for p in ignores)

    # -------- Case 1: multiple files → remote directory --------
    if isinstance(local, list):
        if not remote.endswith("/"):
            raise RuntimeError(
                "When local is a list, remote must be a directory ending with '/'"
            )

        sources = " ".join(str(Path(p).resolve()) for p in local)

        cmd = (
            f"rsync -az "
            f"{exclude_args} "
            f"-e \"{ssh_cmd}\" "
            f"{sources} "
            f"{ssh_target}:{remote}"
        )
        _run(cmd)
        return

    local_path = Path(local).resolve()

    # -------- Case 2: file → file --------
    if local_path.is_file() and not remote.endswith("/"):
        cmd = (
            f"rsync -az "
            f"-e \"{ssh_cmd}\" "
            f"{local_path} "
            f"{ssh_target}:{remote}"
        )
        _run(cmd)
        return

    # -------- Case 3: directory → directory --------
    if local_path.is_dir():
        cmd = (
            f"rsync -az --delete "
            f"{exclude_args} "
            f"-e \"{ssh_cmd}\" "
            f"{local_path}/ "
            f"{ssh_target}:{remote}/"
        )
        _run(cmd)
        return

    raise RuntimeError(f"Unsupported push mapping: {local} → {remote}")


def _rsync_pull(
    ssh_cmd: str,
    ssh_target: str,
    remote: str,
    local: Path,
):
    local.mkdir(parents=True, exist_ok=True)

    cmd = (
        f"rsync -az "
        f"-e \"{ssh_cmd}\" "
        f"{ssh_target}:{remote}/ "
        f"{local}/"
    )
    _run(cmd)


# ------------------------------------------------------------
# Main entry
# ------------------------------------------------------------

def sync(cfg: Dict):
    sync_cfg = cfg["remote_sync"]

    ssh_cmd, ssh_target = _get_ssh_transport(cfg)

    push_paths = sync_cfg.get("push_paths", [])
    pull_paths = sync_cfg.get("pull_paths", [])
    ignore_paths = sync_cfg.get("ignore_paths", [])

    # --------------------------------------------------------
    # Ensure remote directories exist (push side)
    # --------------------------------------------------------
    for p in push_paths:
        remote = p["remote"]

        # Directory target
        if remote.endswith("/"):
            remote_dir = remote
        # File target → create parent directory
        else:
            remote_dir = str(PurePosixPath(remote).parent)

        _run(f'{ssh_cmd} {ssh_target} "mkdir -p {remote_dir}"')

    # --------------------------------------------------------
    # Ensure remote directories exist (push side)
    # --------------------------------------------------------
    for p in pull_paths:
        remote = p["remote"]

        # Directory target
        if remote.endswith("/"):
            remote_dir = remote
        # File target → create parent directory
        else:
            remote_dir = str(PurePosixPath(remote).parent)

        _run(f'{ssh_cmd} {ssh_target} "mkdir -p {remote_dir}"')


    # --------------------------------------------------------
    # PUSH
    # --------------------------------------------------------
    for p in push_paths:
        local = p["local"]
        remote = p["remote"]

        filtered_local = _filter_existing_local(local)

        if not filtered_local:
            print(f"↷ SKIP push (local not found): {local}")
            continue

        print(f"\n→ PUSH {filtered_local} → {remote}")
        _rsync_push(
            ssh_cmd=ssh_cmd,
            ssh_target=ssh_target,
            local=filtered_local,
            remote=remote,
            ignores=ignore_paths,
        )

    # --------------------------------------------------------
    # PULL
    # --------------------------------------------------------
    for p in pull_paths:
        remote = p["remote"]
        local = Path(p["local"]).resolve()

        if not _remote_exists(ssh_cmd, ssh_target, remote):
            print(f"↷ SKIP pull (remote not found): {remote}")
            continue

        print(f"\n← PULL {remote} → {local}")
        _rsync_pull(
            ssh_cmd=ssh_cmd,
            ssh_target=ssh_target,
            remote=remote,
            local=local,
        )


    print("\n✅ remote-sync complete")

def _remote_exists(ssh_cmd: str, ssh_target: str, remote: str) -> bool:
    cmd = f'{ssh_cmd} {ssh_target} "test -e {remote}"'
    return subprocess.run(cmd, shell=True).returncode == 0

def _filter_existing_local(local):
    if isinstance(local, list):
        return [p for p in local if Path(p).exists()]
    return local if Path(local).exists() else None
