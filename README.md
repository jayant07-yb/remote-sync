# vastai-terminal

Local-first CLI to run ML training jobs on Vast.ai GPUs.

## Install
```bash
pip install vastai-terminal
```

## Usage
```

vast sync
vast setup
vast run train
vast logs
vast sync
```


## Example config
```
# ============================================================
# Vast.ai Terminal Configuration
# ============================================================

project:
  name: biomass-experiments
  owner: your_name
  description: >
    Training and evaluation workflows for biomass prediction
    using disposable Vast.ai GPU instances.

# ------------------------------------------------------------
# Vast.ai account & API
# ------------------------------------------------------------
vast:
  api_key:
    env: VAST_API_KEY     # env var holding API key
  image: pytorch/pytorch:2.2.0-cuda12.1-cudnn8-runtime
  region_preference:     # optional soft preference
    - US
    - EU

# ------------------------------------------------------------
# Environment setup (remote)
# ------------------------------------------------------------
environment:
  python:
    executable: python3
    venv_path: /workspace/venv

  requirements:
    file: requirements.txt
    extra_pip_args:
      - "--no-cache-dir"

  system_packages:
    enabled: true
    install_cmd: |
      apt-get update
      apt-get install -y git unzip tmux htop

# ------------------------------------------------------------
# Dataset management (no persistent volumes)
# ------------------------------------------------------------
dataset:
  name: csiro-biomass
  remote_path: /workspace/data

  cache:
    enabled: true
    marker_file: /workspace/data/.dataset_ready

  download:
    command: |
      kaggle datasets download -d csiro-biomass -p /workspace/data
      unzip -o /workspace/data/*.zip -d /workspace/data

  validate:
    enabled: true
    check:
      - /workspace/data/train.csv
      - /workspace/data/test.csv

# ------------------------------------------------------------
# Code & artifact sync
# ------------------------------------------------------------
sync:
  code:
    local: .
    remote: /workspace/code
    exclude:
      - .git
      - __pycache__
      - "*.ckpt"
      - outputs
      - .vast

  output:
    local: ./outputs
    remote: /workspace/output
    include_logs: true
    include_checkpoints: true

# ------------------------------------------------------------
# Run commands (shortcuts)
# ------------------------------------------------------------
commands:
  train:
    description: Train model from scratch
    cmd: >
      python train.py
      --data /workspace/data
      --out /workspace/output
    background: true
    log: /workspace/output/train.log

  eval:
    description: Evaluate trained model
    cmd: >
      python test.py
      --ckpt /workspace/output/best.pt
    background: false
    log: /workspace/output/eval.log

  debug:
    description: Drop into tmux shell
    cmd: tmux new -s debug
    background: false

# ------------------------------------------------------------
# Job execution behavior
# ------------------------------------------------------------
execution:
  nohup: true
  write_pid: /workspace/train.pid
  env_vars:
    CUDA_VISIBLE_DEVICES: "0"
    OMP_NUM_THREADS: "8"

# ------------------------------------------------------------
# Logging & monitoring
# ------------------------------------------------------------
logging:
  fetch:
    default_lines: 200
  progress:
    enabled: true
    heartbeat_file: /workspace/output/progress.json
  verbosity: info   # debug | info | warn | error

# ------------------------------------------------------------
# Safety & limits
# ------------------------------------------------------------
safety:
  confirm_launch: true
  prevent_multiple_instances: true
  max_runtime_hours: 24

# ------------------------------------------------------------
# Advanced (optional)
# ------------------------------------------------------------
advanced:
  ssh:
    connect_timeout_sec: 10
    keepalive: true

  retries:
    api: 3
    ssh: 2

  experimental:
    autosync_on_run: true
    autosync_on_exit: true

```