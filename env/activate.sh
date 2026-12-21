# Dùng: source env/activate.sh   (Git Bash, đứng ở thư mục gốc en-gunpla)
# Mọi thứ của môi trường nằm trong en-gunpla/env: venv, cache của uv, cache font của matplotlib.
ENV_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && (pwd -W 2>/dev/null || pwd))"
export UV_CACHE_DIR="$ENV_DIR/uv-cache"
export UV_PYTHON_DOWNLOADS=never
export MPLCONFIGDIR="$ENV_DIR/mpl"
export PYTHONUTF8=1            # script đọc JSON tiếng Việt bằng open() không ghi encoding
export PYTHONDONTWRITEBYTECODE=1
export VIPLA_PY="$ENV_DIR/venv/Scripts/python.exe"
export FILM_BLENDER="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
export VIPLA_BLENDER_SITE="$ENV_DIR/blender-site"   # trimesh thuần Python cho script chạy trong Blender
export U2NET_HOME="$ENV_DIR/models/u2net"   # mô hình tách nền của rembg, giữ trong dự án
