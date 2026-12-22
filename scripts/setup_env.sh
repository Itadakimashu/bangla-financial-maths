#!/usr/bin/env bash
# Creates the project's Python environment inside WSL2 Ubuntu (sudo only for build-essential).
# The environment lives in the Linux home folder because /mnt/* is slow.
set -euo pipefail

# Triton (used by Unsloth) compiles GPU code at run time and needs a C compiler.
if ! command -v gcc >/dev/null; then
    echo "Missing C compiler. Run: sudo apt-get update && sudo apt-get install -y build-essential"
    exit 1
fi

ENV_DIR="${ENV_DIR:-$HOME/envs/banglafin}"
export PATH="$HOME/.local/bin:$PATH"

if ! command -v uv >/dev/null; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi

if [ ! -d "$ENV_DIR" ]; then
    # uv's own Python includes Python.h, which Triton needs; Ubuntu's does not.
    uv venv "$ENV_DIR" --python=3.12 --managed-python --seed
fi
# shellcheck disable=SC1091
source "$ENV_DIR/bin/activate"

# RTX 50-series needs PyTorch built for CUDA 12.8 or newer.
uv pip install unsloth unsloth_zoo bitsandbytes --torch-backend=cu128
uv pip install pandas matplotlib gradio pytest pyyaml tensorboard --torch-backend=cu128

python - <<'PY'
import torch
print("torch", torch.__version__, "| CUDA build", torch.version.cuda)
print("GPU available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU:", torch.cuda.get_device_name(0))
    print("Supported archs:", torch.cuda.get_arch_list())
    x = torch.randn(1000, 1000, device="cuda")
    print("GPU maths works:", bool(torch.isfinite((x @ x).sum())))
PY
echo "SETUP COMPLETE: $ENV_DIR"
