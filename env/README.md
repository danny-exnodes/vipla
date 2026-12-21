# Môi trường chạy công cụ Vipla

Mọi thứ cài cho dự án nằm trong thư mục này (yêu cầu của Danny, 2026-12-18): không cài gì ra ngoài `en-gunpla`.

| Mục | Nội dung |
|---|---|
| `venv/` | Môi trường Python (tạo bằng `uv`, dùng trình thông dịch Python 3.14 có sẵn của máy; không tải Python mới) |
| `uv-cache/` | Cache gói của `uv`. Xoá được; cài lại sẽ tải lại |
| `mpl/` | Cache font của matplotlib |
| `shims/cairocffi.py` | Cầu nối: script viết `import cairocffi`, ở đây cairo đến từ `pycairo` |
| `requirements.txt` | Gói cần cài |
| `requirements.lock.txt` | Phiên bản đang cài |
| `activate.sh` | Đặt biến môi trường; `source` trước khi chạy |
| `selftest/` | Kết quả chạy thử, xoá được |

Dùng sẵn từ máy, không cài: `uv`, Python 3.14 hệ thống, Blender 5.3, và ComfyUI qua dự án `claude-film-lab`.

## Dùng

```bash
source env/activate.sh
"$VIPLA_PY" docs/vipla/tools/runner-kit/runner.py --spec runner_spec.json --out runners
"$VIPLA_PY" docs/vipla/frames/VPI/kin_check.py --armor assembly --map armor_map.json --sweep
```

## Dựng lại từ đầu

```bash
source env/activate.sh
uv venv env/venv --python C:/Python314/python.exe
uv pip install --python "$VIPLA_PY" -r env/requirements.txt
echo "$(cd env && pwd -W)/shims" > env/venv/Lib/site-packages/vipla_shims.pth
```

## Vì sao không dùng cairocffi

`cairocffi` cần thư viện `libcairo-2.dll` cài riêng trên Windows, tức là phải cài ra ngoài dự án. `pycairo` có sẵn cairo trong gói và cùng giao diện với những gì các script dùng.
