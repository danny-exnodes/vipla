"""Tải mô hình âm thanh vào env/models/audio và kiểm mã băm sha256 với Hugging Face.

    "$VIPLA_PY" docs/vipla/tools/postfx/get_models.py [nhóm ...]        nhóm: minimax (nhạc, 11,9 GB) · ace (nhạc, MIT) · ace-xl (nhạc, MIT, 12,8 GB) · sfx (tiếng động) · music-small · clap (chấm điểm)

Không tải lại tệp đã đúng. Dừng nếu ổ đĩa sẽ còn dưới 6 GB trống."""
import concurrent.futures as cf
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parents[4]
OUT = ROOT / "env/models/audio"
ACE, SA3 = "Comfy-Org/ace_step_1.5_ComfyUI_files", "Comfy-Org/stable-audio-3"
MM3 = "Comfy-Org/MiniMax-Music-3"
LM06 = "ACE-Step/acestep-5Hz-lm-0.6B"                                    # kho chính thức; Hugging Face đang chuyển tiếp tên ACE-Step sang ACE-Music (kiểm ngày 25/12/2026)
T5 = (SA3, "text_encoders/t5gemma_b_b_ul2.safetensors", "text_encoders")
GROUP = {
    "minimax": [(MM3, "text_encoders/minimax_music3_text_encoder_pruned_int8_convrot.safetensors", "text_encoders"),
                (MM3, "diffusion_models/minimax_music3_dit_int8_convrot.safetensors", "diffusion_models"),
                (MM3, "vae/minimax_music3_dav.safetensors", "vae")],
    "ace": [(ACE, "split_files/diffusion_models/acestep_v1.5_turbo.safetensors", "diffusion_models"),
            (ACE, "split_files/text_encoders/qwen_0.6b_ace15.safetensors", "text_encoders"),
            (ACE, "split_files/vae/ace_1.5_vae.safetensors", "vae")],
    "ace-xl": [(ACE, "split_files/diffusion_models/acestep_v1.5_xl_sft_bf16.safetensors", "diffusion_models"),
               (ACE, "split_files/text_encoders/qwen_0.6b_ace15.safetensors", "text_encoders"),
               (LM06, "model.safetensors", "text_encoders/acestep-5Hz-lm-0.6B"),     # LM lập dàn ý cỡ nhỏ nhất; hãng khuyên bản 1.7B (3,7 GB) cho card 16 GB, chưa thử
               (ACE, "split_files/vae/ace_1.5_vae.safetensors", "vae")],
    "sfx": [(SA3, "checkpoints/stable_audio_3_small_sfx.safetensors", "checkpoints"), T5],
    "music-small": [(SA3, "checkpoints/stable_audio_3_small_music.safetensors", "checkpoints"), T5],
    "clap": [("laion/larger_clap_general", "pytorch_model.bin", "clap")],    # tai nghe bằng số cho listen.py, Apache-2.0; các tệp .json, .txt nhỏ tải tay cùng thư mục
}


def info(repo, path):
    d = path.rpartition("/")[0]
    q = urllib.request.Request(f"https://huggingface.co/api/models/{repo}/tree/main{'/' + d if d else ''}", headers={"User-Agent": "curl/8"})
    x = next(f for f in json.load(urllib.request.urlopen(q, timeout=30)) if f["path"] == path)
    return x["size"], x["lfs"]["oid"]


def sha(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def one(job):
    (repo, path, sub), (size, oid) = job
    dst = OUT / sub / path.split("/")[-1]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not (dst.exists() and dst.stat().st_size == size):
        tmp = dst.with_suffix(".part")
        luot = 0
        while not (tmp.exists() and tmp.stat().st_size == size):         # mạng ngắt giữa chừng (curl lỗi 56) thì --retry không chạy lại: gọi curl lần nữa để tải tiếp từ chỗ dở
            luot += 1
            if luot > 40:
                raise SystemExit(f"tải không xong sau 40 lượt: {path}")
            subprocess.run(["curl", "-sSfL", "--retry", "5", "-C", "-", "-o", str(tmp), f"https://huggingface.co/{repo}/resolve/main/{path}"])
        if sha(tmp) != oid:
            raise SystemExit(f"SAI MÃ BĂM: {tmp}")
        tmp.replace(dst)
        return f"tải xong, đúng mã băm: {dst.name} {size / 1e9:.2f} GB"
    return f"đã có: {dst.name}"


names = sys.argv[1:] or ["ace", "sfx"]
jobs = list(dict.fromkeys(j for n in names for j in GROUP[n]))
with cf.ThreadPoolExecutor(5) as ex:
    meta = list(ex.map(lambda j: info(j[0], j[1]), jobs))
    need = sum(s for (r, p, d), (s, _) in zip(jobs, meta) if not (OUT / d / p.split("/")[-1]).exists())
    OUT.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(OUT).free
    print(f"cần tải {need / 1e9:.2f} GB, ổ còn {free / 1e9:.2f} GB", flush=True)
    if free - need < 6e9:
        raise SystemExit("không đủ chỗ: sau khi tải còn dưới 6 GB")
    for m in ex.map(one, zip(jobs, meta)):
        print(m, flush=True)
