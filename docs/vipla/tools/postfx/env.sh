# Dùng: source docs/vipla/tools/postfx/env.sh   (đứng ở thư mục gốc en-gunpla)
# Bộ hậu kỳ cần torch chạy GPU: mượn Python của ComfyUI đã cài trên máy (chỉ đọc), gói thêm nằm ở env/tools/postfx-site.
source env/activate.sh
export PFX_COMFY="$(cygpath -m "$LOCALAPPDATA")/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI"
export PFX_PY="$PFX_COMFY/.venv/Scripts/python.exe"
export PYTHONPATH="$ENV_DIR/tools/postfx-site"
export HF_HOME="$ENV_DIR/models/hf" HF_HUB_OFFLINE=1 NUMBA_CACHE_DIR="$ENV_DIR/cache/postfx/numba"
