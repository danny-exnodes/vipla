"""Sinh nhạc (MiniMax Music 3, ACE-Step 1.5, ACE-Step 1.5 XL) và tiếng động (Stable Audio 3 Small SFX) bằng GPU tại chỗ, không cần mở máy chủ ComfyUI.

    source docs/vipla/tools/postfx/env.sh
    "$PFX_PY" docs/vipla/tools/postfx/audio_gen.py <yêu cầu.json> <thư mục ra>

yêu cầu.json: danh sách {"id", "engine": "minimax"|"ace"|"ace-xl"|"sfx"|"music-small", "prompt", "seconds", "seeds": [..],
                         ace thêm: "bpm", "key" ("D minor"), "structure" (thẻ [Intro]…, mỗi dòng một đoạn)}
                         ace-xl: như ace; các khoá tuỳ chọn (bước, độ bám lời, LM lập dàn ý, tệp nhạc tham chiếu) ghi ở lớp AceXL
                         minimax: "prompt" theo mẫu ba phần Global Metadata / Vocal Details / Arrangement, "structure" như trên; "seconds" là độ dài tối đa, "it_nhat" (tuỳ chọn) là số giây tối thiểu
Ra: <id>_s<seed>.wav (48 hoặc 44,1 kHz, 32 bit số thực vì mô hình hay vượt đỉnh 1,0, stereo) và ledger.jsonl ghi lời mô tả, hạt giống, mô hình, thời gian chạy. Tệp đã có thì bỏ qua.

Mượn thư viện của bản ComfyUI đã cài trên máy (chỉ đọc). Mô hình nằm ở env/models/audio, tải bằng get_models.py."""
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[4]
M = ROOT / "env/models/audio"
COMFY = pathlib.Path(os.environ["PFX_COMFY"])
args = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, str(COMFY))
import comfy.audio  # noqa: E402
import comfy.sd  # noqa: E402
import comfy.text_encoders.ace15 as ace15  # noqa: E402
import comfy.utils  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from comfy.cli_args import args as _a  # noqa: E402,F401
from comfy_extras.nodes_audio import vae_decode_audio  # noqa: E402
from nodes import common_ksampler  # noqa: E402


class Ace:
    """Bản 2 tỉ tham số, 8 bước. Chạy không có mô hình ngôn ngữ lập dàn ý (qwen 1.7b, 3,7 GB) để tiết kiệm ổ đĩa."""
    note = "acestep_v1.5_turbo (MIT), không dùng LM lập dàn ý"

    def __init__(s):
        orig = ace15.te

        def te(lm_model=None, **k):
            c = orig(lm_model="khong", **k)
            c.get_dynamic_vram__units = lambda self: ([], [])
            return c
        ace15.te = te
        sd = lambda: comfy.utils.load_torch_file(str(M / "text_encoders/qwen_0.6b_ace15.safetensors"), safe_load=True)
        s.clip = comfy.sd.load_text_encoder_state_dicts([sd(), sd()], clip_type=comfy.sd.CLIPType.ACE)
        ace15.te = orig                                                  # trả lại hàm gốc, nếu không ace-xl chạy sau trong cùng tệp yêu cầu sẽ mất LM lập dàn ý
        s.vae = comfy.sd.VAE(sd=comfy.utils.load_torch_file(str(M / "vae/ace_1.5_vae.safetensors")))
        from comfy_extras.nodes_model_advanced import ModelSamplingAuraFlow
        m = comfy.sd.load_diffusion_model(str(M / "diffusion_models/acestep_v1.5_turbo.safetensors"))
        s.model = ModelSamplingAuraFlow().patch_aura(m, 3.0)[0]

    def run(s, j, seed):
        t = s.clip.tokenize(j["prompt"], lyrics=j.get("structure", "[Instrumental]"), bpm=j["bpm"], duration=float(j["seconds"]), timesignature=4, language="en", keyscale=j["key"], seed=seed, generate_audio_codes=False)
        pos = s.clip.encode_from_tokens_scheduled(t)
        neg = [[torch.zeros_like(pos[0][0]), {**pos[0][1], "conditioning_lyrics": torch.zeros_like(pos[0][1]["conditioning_lyrics"])}]]
        lat = {"samples": torch.zeros([1, 64, round(j["seconds"] * 25)]), "type": "audio"}
        return s.vae, common_ksampler(s.model, seed, 8, 1.0, "euler", "simple", pos, neg, lat)[0]


def apg(momentum=-0.75, nguong=2.5):
    """Dẫn hướng APG đúng công thức của ACE-Step (acestep/models/common/apg_guidance.py): tính trên vận tốc, chuẩn hoá theo trục thời gian.
    Nút APG của ComfyUI tính trên ảnh khử nhiễu và gộp cả trục kênh nên không cho cùng kết quả. Mỗi bài phải tạo hàm mới vì có nhớ các bước trước."""
    nho = 0

    def f(a):
        nonlocal nho
        t = a["sigma"].view(-1, 1, 1)
        c, u = a["cond"] / t, a["uncond"] / t
        nho = c - u + momentum * nho
        d = nho * (nguong / nho.norm(dim=-1, keepdim=True)).clamp(max=1)
        n = torch.nn.functional.normalize(c, dim=-1)
        return (c + (a["cond_scale"] - 1) * (d - (d * n).sum(-1, keepdim=True) * n)) * t
    return f


class AceXL:
    """Bản XL SFT 4 tỉ tham số, có LM 0.6B lập dàn ý (viết 5 mã âm thanh mỗi giây theo lời mô tả, nhịp, giọng) rồi DiT dựng âm thanh, ra 48 kHz.
    Nhịp và giọng để ở "bpm", "key", không viết vào "prompt"; "prompt" dưới 512 ký tự, nhạc cụ dẫn đứng đầu. Khoá tuỳ chọn trong yêu cầu:
        steps 50, cfg 7        số bước, độ bám lời mô tả
        apg true               cách dẫn hướng của hãng; false là CFG thường như mẫu của ComfyUI
        planner true           LM lập dàn ý; kèm cfg_lm 2, temperature 0.85, top_p 0.9
        language "unknown"
        ref "tệp.wav"          nhạc tham chiếu: vừa lấy cấu trúc vừa lấy chất âm, khi đó LM tự tắt (đường dẫn tính từ gốc kho hoặc tuyệt đối)
        denoise 1              dưới 1: bắt đầu từ chính "ref", càng nhỏ càng giữ nguyên bản gốc; "ref" phải dài ít nhất bằng "seconds"
        chat_am true           false: chỉ lấy cấu trúc (giai điệu, hoà âm, nhịp) của "ref", chất âm theo lời mô tả; đây là chế độ cover của hãng
        giu 1                  phần đầu của các bước còn bám "ref" (audio_cover_strength của hãng); 0.5 là nửa sau chỉ theo lời mô tả
    """

    def __init__(s):
        orig = ace15.te

        def te(**k):
            class T(orig(**k)):
                def load_sd(self, sd):                                   # ComfyUI chỉ biết LM 1.7B, 4B và phân biệt theo cỡ lớp; LM 0.6B cùng cỡ với bộ mã hoá lời nên phải phân biệt theo bảng từ (LM có thêm mã âm thanh)
                    return (self.qwen3_2b if sd["model.embed_tokens.weight"].shape[0] > 200000 else self.qwen3_06b).load_sd(sd)
            return T
        ace15.te = te
        sd = [comfy.utils.load_torch_file(str(M / "text_encoders" / f), safe_load=True) for f in ("qwen_0.6b_ace15.safetensors", "acestep-5Hz-lm-0.6B/model.safetensors")]
        s.clip = comfy.sd.load_text_encoder_state_dicts(sd, clip_type=comfy.sd.CLIPType.ACE, model_options={"_model_config": {"hidden_size": 1024, "intermediate_size": 3072}})
        ace15.te = orig
        s.vae = comfy.sd.VAE(sd=comfy.utils.load_torch_file(str(M / "vae/ace_1.5_vae.safetensors")))
        from comfy_extras.nodes_model_advanced import ModelSamplingAuraFlow
        s.model = ModelSamplingAuraFlow().patch_aura(comfy.sd.load_diffusion_model(str(M / "diffusion_models/acestep_v1.5_xl_sft_bf16.safetensors")), 3.0)[0]
        s.kho, s.chat_am = {}, True
        D = s.model.model.diffusion_model
        goc = D.prepare_condition

        def dieu_kien(*a, **k):                                          # ComfyUI luôn đưa "ref" vào cả hai đường; muốn chỉ lấy cấu trúc thì tính mã cấu trúc trước rồi thay phần chất âm bằng khoảng lặng
            if not s.chat_am and a[8] is True and k.get("audio_codes") is None:
                r = a[4]
                k["precomputed_lm_hints_25Hz"] = D.detokenizer(D.tokenizer.tokenize(r)[0])
                a = (*a[:4], get_silence_latent(750, r.device).movedim(-1, -2).to(r).expand(r.shape[0], -1, -1), *a[5:])
            return goc(*a, **k)
        from comfy.ldm.ace.ace_step15 import get_silence_latent
        D.prepare_condition = dieu_kien

    def ma_hoa(s, f):
        if f not in s.kho:
            y, r = sf.read(str(ROOT / f), always_2d=True, dtype="float32")
            y = torch.from_numpy(y[:, [0, -1]].T).unsqueeze(0)
            y = comfy.audio.resample(y, r, 48000).movedim(1, -1)
            s.kho[f] = s.vae.encode_tiled(y, tile_x=750 * 1920, tile_y=1, overlap=75 * 1920)      # ô 30 s gối 3 s, đúng bội của khung 1920 mẫu để không lệch nhịp
        return s.kho[f]

    def run(s, j, seed):
        from comfy_extras.nodes_ace import ReferenceAudio
        from nodes import ConditioningSetTimestepRange, ConditioningZeroOut
        steps, cfg, n, bat = j.get("steps", 50), j.get("cfg", 7.0), round(j["seconds"] * 25), j.get("denoise", 1.0)
        ref, lm = j.get("ref"), j.get("planner", True) and not j.get("ref")
        t = s.clip.tokenize(j["prompt"], lyrics=j.get("structure", "[Instrumental]"), bpm=j["bpm"], duration=float(j["seconds"]), timesignature=4, language=j.get("language", "unknown"), keyscale=j["key"], seed=seed,
                            generate_audio_codes=lm, cfg_scale=j.get("cfg_lm", 2.0), temperature=j.get("temperature", 0.85), top_p=j.get("top_p", 0.9))
        pos, x = s.clip.encode_from_tokens_scheduled(t), torch.zeros([1, 64, n])
        if ref:
            z = s.ma_hoa(ref)
            loi, pos, giu, s.chat_am = pos, ReferenceAudio.execute(pos, {"samples": z}).args[0], j.get("giu", 1.0), j.get("chat_am", True)
            if giu < 1:
                doan = ConditioningSetTimestepRange().set_range
                pos = doan(pos, 0.0, giu)[0] + doan(loi, giu, 1.0)[0]
        if bat < 1:
            if not ref or z.shape[2] < n:
                raise SystemExit(f"{j['id']}: denoise dưới 1 cần \"ref\" dài ít nhất {j['seconds']} s")
            x = z[:, :, :n]
        m = s.model.clone()
        dan = cfg > 1 and j.get("apg", True)
        if dan:
            m.set_model_sampler_cfg_function(apg())
        s.note = f"acestep_v1.5_xl_sft bf16 (MIT), {steps} bước, {'APG' if dan else 'CFG'} {cfg}, " + ("LM lập dàn ý acestep-5Hz-lm-0.6B (MIT)" if lm else "không LM lập dàn ý")
        return s.vae, common_ksampler(m, seed, steps, cfg, "euler", "simple", pos, ConditioningZeroOut().zero_out(pos)[0], {"samples": x, "type": "audio"}, denoise=bat)[0]


@torch.no_grad()
def viet_bai(te, input_ids, seeds, limit, device, cfg_scale, top_k, least=0):
    """Viết nhiều bài cùng một lời mô tả trong một lượt. Bản gốc của ComfyUI chỉ viết một bài, GPU mới dùng ~33 %; gộp 4 bài nhanh gấp khoảng 3 lần.
    Hàng 0..N-1 có lời mô tả, hàng N..2N-1 là vế trống để dẫn hướng. Trả về danh sách trạng thái ẩn (số khung, chiều)."""
    from comfy.ldm.minimax_music.ar import AUDIO_CODE_OFFSET, C0_VOCAB_SIZE, SPECIAL_TOKEN_IDS, derive_seed
    m, N, dt = te.model, len(seeds), torch.bfloat16
    assert m.pruned_embedding and m.pruned_lm_head, "chỉ hỗ trợ bản pruned"
    ids = input_ids.to(device)
    un = ids.clone()
    un[:, 1:-2] = SPECIAL_TOKEN_IDS["<|audio_cfg|>"]
    emb = m.embed_tokens_prefill(torch.cat((ids, un)), out_dtype=dt).repeat_interleave(N, 0)
    past = m.init_kv_cache(2 * N, ids.shape[1] + limit + 1, device, dt)
    o = m(None, embeds=emb, past_key_values=past, dtype=dt)
    h, past = o[0][:, -1].clone(), o[2]
    G = [torch.Generator(device=device).manual_seed(derive_seed(s, "ar")) for s in seeds]
    dec, frames, dead = m.audio_decoder, [], torch.zeros(N, dtype=torch.bool, device=device)
    end = torch.full((N,), limit, device=device)

    def pick(logits, keep_cond=False):
        c, u = logits[:N].float(), logits[N:].float()
        g = u + (c - u) * cfg_scale
        if keep_cond:
            g = g.masked_fill(c < torch.topk(c, top_k, -1).values[..., -1, None], -float("inf"))
        g = torch.nan_to_num(g, nan=-1e9, posinf=1e9, neginf=-1e9)
        g = g.masked_fill(g < torch.topk(g, top_k, -1).values[..., -1, None], -float("inf"))
        p = torch.softmax(g, -1)
        return torch.stack([torch.multinomial(p[i], 1, generator=G[i])[0] for i in range(N)])

    for t in range(limit + 1):
        q = m.lm_head_pruned(h)
        if t < least:                                                    # chưa đủ độ dài tối thiểu thì không cho mô hình kết bài
            q = q.clone()
            q[:, 0] = -float("inf")
        c = pick(q, True)
        stop = (c == 0) & ~dead                                          # mã 0 là hết bài
        end = torch.where(stop, torch.full_like(end, max(t - 1, 0)), end)
        dead |= stop
        if t % 25 == 0 and bool(dead.all()):
            break
        c0 = (c - 1).clamp_min(0).repeat(2)
        e0 = m.embed_tokens_audio(c0, out_dtype=dt)
        seq, codes, parts = [dec.projection(h).unsqueeze(1), dec.projection(e0).unsqueeze(1)], [c0], [h[:N]]
        for i in range(1, te.num_codebooks):
            x = dec(torch.cat(seq, 1))[:, -1]
            parts.append(x[:N])
            k = pick(dec.audio_heads[i - 1](x)).repeat(2)
            codes.append(k)
            if i < te.num_codebooks - 1:
                seq.append(dec.projection(m.audio_extra_embedding(k + (i - 1) * te.audio_vocab_size, out_dtype=dt)).unsqueeze(1))
        if t:
            frames.append(torch.cat(parts, -1).cpu())
        o = m(None, embeds=te._embed_audio_frame(torch.stack(codes, 1), dt), past_key_values=past, dtype=dt)
        h, past = o[0][:, -1].clone(), o[2]
    F = torch.stack(frames, 1)
    return [F[i, :max(1, min(int(end[i]), F.shape[1]))] for i in range(N)]


class MiniMax:
    """Mô hình ngôn ngữ 8 tỉ tham số viết bài theo từng khung 40 ms, rồi flow matching dựng âm thanh, ra 44,1 kHz. Giữ đúng giọng yêu cầu, không tự hát khi bảo không lời.
    Video công khai dùng nhạc này phải ghi rõ nhạc do AI tạo (điều 11, phụ lục A của giấy phép)."""
    note = "MiniMax-Music3 int8 (MiniMax-Music3 Community License)"
    gop = 4                                                              # số bài viết cùng lúc; 4 bài 90 s cần khoảng 14 GB VRAM

    def __init__(s):
        s.clip = comfy.sd.load_clip([str(M / "text_encoders/minimax_music3_text_encoder_pruned_int8_convrot.safetensors")], clip_type=comfy.sd.CLIPType.MINIMAX)
        s.model = comfy.sd.load_diffusion_model(str(M / "diffusion_models/minimax_music3_dit_int8_convrot.safetensors"))
        s.vae = comfy.sd.VAE(sd=comfy.utils.load_torch_file(str(M / "vae/minimax_music3_dav.safetensors")))
        s.kho = {}

    def viet(s, j, seeds):
        from types import MethodType
        te, t = s.clip.cond_stage_model, time.time()

        def enc(self, w):
            s.ra = viet_bai(self, torch.tensor([[k for k, _ in w["minimax_music3"][0]]]), seeds, w["max_audio_frames"], self.execution_device, w["cfg_scale"], w["top_k"], round(j.get("it_nhat", 0) * 25))
            return s.ra[0].unsqueeze(0), None, {}
        te.encode_token_weights = MethodType(enc, te)
        s.clip.encode_from_tokens_scheduled(s.clip.tokenize(j["prompt"], lyrics=j["structure"], seed=seeds[0], max_audio_frames=round(j["seconds"] * 25), cfg_scale=j.get("cfg_lm", 1.5), top_k=j.get("top_k", 50)))
        comfy.model_management.unload_all_models()                       # nhường VRAM cho bước dựng âm thanh; thiếu bước này VRAM đầy, chạy chậm gấp nhiều lần
        comfy.model_management.soft_empty_cache()
        for k, h in zip(seeds, s.ra):
            s.kho[j["id"], k] = h
        print(f"   viết {len(seeds)} bài {[round(len(h) / 25, 1) for h in s.ra]} s trong {time.time() - t:.0f} s", flush=True)

    def run(s, j, seed):
        from comfy_extras.nodes_minimax_music import EmptyMiniMaxMusic3LatentAudio
        from nodes import ConditioningZeroOut
        if (j["id"], seed) not in s.kho:
            i = j["seeds"].index(seed)
            s.kho.clear()
            s.viet(j, j["seeds"][i:i + s.gop])
        h = s.kho.pop((j["id"], seed)).float().unsqueeze(0)
        pos = [[h, {"conditioning_scale": torch.ones((1, 1, 1))}]]
        lat = EmptyMiniMaxMusic3LatentAudio.execute(h.shape[1] / 25, 1).args[0]
        return s.vae, common_ksampler(s.model, seed, j.get("steps", 30), j.get("cfg", 1.7), "euler", "simple", pos, ConditioningZeroOut().zero_out(pos)[0], lat)[0]


class Sa3:
    def __init__(s, name):
        s.note = name + " (Stability AI Community License)"
        s.model, _, s.vae = comfy.sd.load_checkpoint_guess_config(str(M / f"checkpoints/{name}.safetensors"), output_vae=True, output_clip=False)[:3]
        s.clip = comfy.sd.load_clip([str(M / "text_encoders/t5gemma_b_b_ul2.safetensors")], clip_type=comfy.sd.CLIPType.STABLE_AUDIO)

    def run(s, j, seed):
        enc = lambda x: s.clip.encode_from_tokens_scheduled(s.clip.tokenize(x))
        lat = {"samples": torch.zeros([1, 64, round(j["seconds"] * 44100 / 2048 / 2) * 2]), "type": "audio"}
        try:
            from comfy_extras.nodes_audio import EmptyLatentAudio
            lat = EmptyLatentAudio.execute(j["seconds"], 1).args[0]
        except Exception:
            pass
        return s.vae, common_ksampler(s.model, seed, j.get("steps", 8), j.get("cfg", 1.0), "lcm", "simple", enc(j["prompt"]), enc(j.get("negative", "")), lat)[0]


MAKE = {"minimax": MiniMax, "ace": Ace, "ace-xl": AceXL, "sfx": lambda: Sa3("stable_audio_3_small_sfx"), "music-small": lambda: Sa3("stable_audio_3_small_music")}
jobs, out = json.loads(pathlib.Path(args[0]).read_text(encoding="utf-8")), pathlib.Path(args[1])
out.mkdir(parents=True, exist_ok=True)
have, n = {}, 0
with torch.inference_mode():
    for j in sorted(jobs, key=lambda j: j["engine"]):
        for seed in j["seeds"]:
            dst = out / f"{j['id']}_s{seed}.wav"
            if dst.exists():
                continue
            if j["engine"] not in have:
                have.clear()
                have[j["engine"]] = MAKE[j["engine"]]()
            e, t = have[j["engine"]], time.time()
            vae, lat = e.run(j, seed)
            z = lat["samples"]
            hz = vae.audio_sample_rate / vae.upscale_ratio if j["engine"] in ("minimax", "ace-xl") else 0      # số khung mỗi giây
            dai = hz and z.shape[-1] / hz > 80                           # bài dài: giải mã cả bài một lần ngốn hết VRAM lẫn 38 GB RAM, phải chia đoạn 30 s gối nhau
            a = vae_decode_audio(vae, lat, *((round(30 * hz), round(3 * hz)) if dai else ()))
            w = a["waveform"][0].float().cpu().numpy().T
            sf.write(str(dst), w, a["sample_rate"], subtype="FLOAT")
            rec = dict(file=dst.name, engine=j["engine"], model=e.note, seed=seed, gpu_s=round(time.time() - t, 2), sr=a["sample_rate"], **{k: v for k, v in j.items() if k not in ("seeds", "engine")})
            with open(out / "ledger.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
            print(dst.name, w.shape, round(abs(w).max(), 3), rec["gpu_s"], "s", flush=True)
print("XONG", n, "tệp")
