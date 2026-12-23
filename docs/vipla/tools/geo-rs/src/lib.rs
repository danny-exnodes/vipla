//! Lõi hình học của Vipla: tính trường khoảng cách (biểu thức do Python mô tả) trên lưới voxel, marching cubes kín,
//! kiểm va chạm bằng lấy mẫu trường, đo khung lộ bằng z-buffer. Gọi từ Python qua ctypes (../armor-modules/geo.py).
use rayon::prelude::*;
use std::slice::from_raw_parts as raw;

const B: usize = 16; // cạnh khối
const N: usize = B * B * B;
type Reg = [f32; N];

struct Tab { k: [f32; 6], n: [usize; 3], d: Vec<f32> } // k: gốc x,y,z và bước; n: số mẫu

pub struct Solid { lo: [f32; 3], p: f32, n: [usize; 3], f: Vec<f32>, v: Vec<[f32; 3]>, t: Vec<[u32; 3]> }

#[inline] fn t1(t: &Tab, x: f32) -> f32 {
    let u = ((x - t.k[0]) / t.k[3]).clamp(0.0, (t.n[0] - 1) as f32); let i = (u as usize).min(t.n[0] - 2); let a = u - i as f32;
    t.d[i] * (1.0 - a) + t.d[i + 1] * a
}
#[inline] fn t2(t: &Tab, x: f32, y: f32) -> f32 {
    let u = ((x - t.k[0]) / t.k[3]).clamp(0.0, (t.n[0] - 1) as f32); let i = (u as usize).min(t.n[0] - 2); let a = u - i as f32;
    let v = ((y - t.k[1]) / t.k[4]).clamp(0.0, (t.n[1] - 1) as f32); let j = (v as usize).min(t.n[1] - 2); let b = v - j as f32;
    let q = i * t.n[1] + j; let r = q + t.n[1];
    (t.d[q] * (1.0 - b) + t.d[q + 1] * b) * (1.0 - a) + (t.d[r] * (1.0 - b) + t.d[r + 1] * b) * a
}
#[inline] fn tri(d: &[f32], n: &[usize; 3], g: [f32; 3]) -> f32 {
    let mut i = [0usize; 3]; let mut w = [0f32; 3];
    for k in 0..3 { let u = g[k].clamp(0.0, (n[k] - 1) as f32); i[k] = (u as usize).min(n[k] - 2); w[k] = u - i[k] as f32; }
    let at = |a: usize, b: usize, c: usize| d[((i[0] + a) * n[1] + i[1] + b) * n[2] + i[2] + c];
    let l = |a: f32, b: f32, t: f32| a + (b - a) * t;
    l(l(l(at(0, 0, 0), at(0, 0, 1), w[2]), l(at(0, 1, 0), at(0, 1, 1), w[2]), w[1]),
      l(l(at(1, 0, 0), at(1, 0, 1), w[2]), l(at(1, 1, 0), at(1, 1, 1), w[2]), w[1]), w[0])
}

/// Lệnh: [op, dst, a, b, c] + hằng số. Mỗi lệnh chạy trên cả khối m điểm (tự vector hoá).
fn run(code: &[[i32; 5]], imm: &[f32], tabs: &[Tab], x: &[f32], y: &[f32], z: &[f32], m: usize, regs: &mut [Reg]) {
    for (c, &k) in code.iter().zip(imm) {
        let (d, a, b, e) = (c[1] as usize, c[2] as usize, c[3] as usize, c[4] as usize);
        let mut o: Reg = [0.0; N];
        macro_rules! u { ($f:expr) => {{ let r = &regs[a]; for i in 0..m { o[i] = $f(r[i]); } }} }
        macro_rules! w { ($f:expr) => {{ let (r, s) = (&regs[a], &regs[b]); for i in 0..m { o[i] = $f(r[i], s[i]); } }} }
        match c[0] {
            0 => o[..m].fill(k),
            1 => o[..m].copy_from_slice(&x[..m]), 2 => o[..m].copy_from_slice(&y[..m]), 3 => o[..m].copy_from_slice(&z[..m]),
            4 => w!(|p: f32, q: f32| p + q), 5 => w!(|p: f32, q: f32| p - q), 6 => w!(|p: f32, q: f32| p * q), 7 => w!(|p: f32, q: f32| p / q),
            8 => u!(|p: f32| -p), 9 => u!(|p: f32| p.abs()),
            10 => w!(|p: f32, q: f32| if p < q { p } else { q }), 11 => w!(|p: f32, q: f32| if p > q { p } else { q }),
            12 => { let ik = 1.0 / k; w!(|p: f32, q: f32| { let h = (k - (p - q).abs()).max(0.0) * ik; (if p > q { p } else { q }) + h * h * k * 0.25 }) }
            13 => u!(|p: f32| p.max(0.0).sqrt()), 14 => u!(|p: f32| p.sin()), 15 => u!(|p: f32| p.cos()),
            16 => w!(|p: f32, q: f32| p.atan2(q).to_degrees()), 17 => w!(|p: f32, q: f32| (p * p + q * q).sqrt()),
            18 => { let (r, s, t) = (&regs[a], &regs[b], &regs[e]); for i in 0..m { o[i] = if r[i] < 0.0 { s[i] } else { t[i] }; } }
            19 => { let t = &tabs[b]; u!(|p: f32| t1(t, p)) }
            20 => { let t = &tabs[e]; w!(|p: f32, q: f32| t2(t, p, q)) }
            21 => { let t = &tabs[k as usize]; let (r, s, q) = (&regs[a], &regs[b], &regs[e]);
                    for i in 0..m { o[i] = tri(&t.d, &t.n, [(r[i] - t.k[0]) / t.k[3], (s[i] - t.k[1]) / t.k[4], (q[i] - t.k[2]) / t.k[5]]); } }
            22 => u!(|p: f32| p.max(0.0).powf(k)), 23 => u!(|p: f32| p + k), 24 => u!(|p: f32| p * k),
            25 => u!(|p: f32| if p > k { p } else { k }), 26 => u!(|p: f32| if p < k { p } else { k }),
            27 => u!(|p: f32| p - (p / k).floor() * k), 28 => u!(|p: f32| p.exp()), 29 => u!(|p: f32| p.ln()),
            _ => panic!("op"),
        }
        regs[d] = o;
    }
}

fn blur(f: &mut Vec<f32>, n: [usize; 3], s: f32) {
    if s <= 0.0 { return; }
    let r = (s * 3.0).ceil() as isize; let mut w: Vec<f32> = (-r..=r).map(|i| (-(i * i) as f32 / (2.0 * s * s)).exp()).collect();
    let t: f32 = w.iter().sum(); w.iter_mut().for_each(|v| *v /= t);
    let st = [n[1] * n[2], n[2], 1usize];
    for ax in 0..3 {
        let src = std::mem::take(f); let mut o = vec![0f32; src.len()];
        o.par_chunks_mut(st[0]).enumerate().for_each(|(i, pl)| for j in 0..n[1] { for k in 0..n[2] {
            let c = [i, j, k][ax] as isize; let q = i * st[0] + j * st[1] + k; let mut a = 0.0;
            for (e, wv) in w.iter().enumerate() { let t = (c + e as isize - r).clamp(0, n[ax] as isize - 1); a += wv * src[(q as isize + (t - c) * st[ax] as isize) as usize]; }
            pl[j * n[2] + k] = a; } });
        *f = o;
    }
}

// ---- marching cubes: bảng tự sinh. Mỗi mặt nối các cạnh bị cắt theo quy tắc chỉ phụ thuộc dấu 4 đỉnh của mặt (tách các
// đỉnh trong ở ca nhập nhằng), nên hai ô kề nhau luôn khớp: lưới luôn kín.
const CV: [[usize; 3]; 8] = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]];
const CE: [[usize; 2]; 12] = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
const CF: [[usize; 4]; 6] = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]; // nhìn từ ngoài: ngược kim đồng hồ
fn table() -> Vec<Vec<[u8; 3]>> {
    let ed = |a: usize, b: usize| CE.iter().position(|e| (e[0] == a && e[1] == b) || (e[0] == b && e[1] == a)).unwrap();
    (0..256usize).map(|m| {
        let ins = |v: usize| m >> v & 1 == 1; let mut nx = [usize::MAX; 12];
        for f in CF { for i in 0..4 {
            // đi vòng mặt; tại cạnh ngoài→trong bắt đầu đoạn, nối tới cạnh trong→ngoài kế tiếp (ôm quanh cụm đỉnh trong)
            let (a, b) = (f[i], f[(i + 1) % 4]);
            if !ins(a) && ins(b) { let mut j = (i + 1) % 4; while ins(f[(j + 1) % 4]) { j = (j + 1) % 4; }
                nx[ed(f[j], f[(j + 1) % 4])] = ed(a, b); }
        } }
        let mut out = vec![]; let mut seen = [false; 12];
        for s in 0..12 { if nx[s] == usize::MAX || seen[s] { continue; }
            let mut l = vec![]; let mut c = s; while !seen[c] { seen[c] = true; l.push(c); c = nx[c]; }
            // chọn cách chia tam giác không có đường chéo nằm trên mặt ô (trùng cạnh của ô bên cạnh → cạnh 4 mặt)
            let bad = |a: usize, b: usize| CF.iter().any(|f| [a, b].iter().all(|&e| CE[e].iter().all(|v| f.contains(v))));
            while l.len() > 3 { let n = l.len();
                let i = (0..n).find(|&i| !bad(l[(i + n - 1) % n], l[(i + 1) % n])).unwrap_or(0); // cắt tai i
                out.push([l[(i + n - 1) % n] as u8, l[(i + 1) % n] as u8, l[i] as u8]); l.remove(i); }
            out.push([l[0] as u8, l[2] as u8, l[1] as u8]); }
        out
    }).collect()
}

fn mc(f: &[f32], n: [usize; 3], lo: [f32; 3], p: f32) -> (Vec<[f32; 3]>, Vec<[u32; 3]>) {
    let tb = table(); let id = |i: usize, j: usize, k: usize| (i * n[1] + j) * n[2] + k; let st = [n[1] * n[2], n[2], 1];
    // đỉnh: mỗi cạnh lưới bị cắt một đỉnh, đánh số theo (ô·3 + trục)
    let sl: Vec<Vec<(usize, [f32; 3])>> = (0..n[0]).into_par_iter().map(|i| { let mut o = vec![];
        for j in 0..n[1] { for k in 0..n[2] { let q = id(i, j, k); let a = f[q]; let g = [i, j, k];
            for x in 0..3 { if g[x] + 1 < n[x] { let b = f[q + st[x]]; if (a < 0.0) != (b < 0.0) {
                let t = (a / (a - b)).clamp(0.0005, 0.9995); let mut v = [0f32; 3];
                for c in 0..3 { v[c] = lo[c] + p * (g[c] as f32 + if c == x { t } else { 0.0 }); }
                o.push((q * 3 + x, v)); } } } } } o }).collect();
    let all: Vec<(usize, [f32; 3])> = sl.into_iter().flatten().collect();
    let keys: Vec<usize> = all.iter().map(|e| e.0).collect();
    let find = |k: usize| keys.binary_search(&k).unwrap() as u32;
    let t: Vec<Vec<[u32; 3]>> = (0..n[0] - 1).into_par_iter().map(|i| { let mut o = vec![];
        for j in 0..n[1] - 1 { for k in 0..n[2] - 1 {
            let mut m = 0; for (b, v) in CV.iter().enumerate() { if f[id(i + v[0], j + v[1], k + v[2])] < 0.0 { m |= 1 << b; } }
            if m == 0 || m == 255 { continue; }
            let mut e = [u32::MAX; 12];
            for tr in &tb[m] { let mut r = [0u32; 3]; for c in 0..3 { let g = tr[c] as usize;
                if e[g] == u32::MAX { let (a, b) = (CV[CE[g][0]], CV[CE[g][1]]); let x = (0..3).find(|&x| a[x] != b[x]).unwrap();
                    e[g] = find(id(i + a[0].min(b[0]), j + a[1].min(b[1]), k + a[2].min(b[2])) * 3 + x); } r[c] = e[g]; } o.push(r); }
        } } o }).collect();
    (all.into_iter().map(|e| e.1).collect(), t.into_iter().flatten().collect())
}

fn vol(v: &[[f32; 3]], t: &[u32; 3]) -> f64 { let g = |i: u32| v[i as usize].map(|x| x as f64); let (a, b, c) = (g(t[0]), g(t[1]), g(t[2]));
    (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0 }

/// Bỏ khối rời nhỏ hơn min_mm3; trả về số khối còn lại. Mặt kín bên trong (lỗ rỗng) có thể tích âm: gộp theo trị tuyệt đối.
fn prune(v: &mut Vec<[f32; 3]>, t: &mut Vec<[u32; 3]>, min: f64) -> usize {
    let mut u: Vec<u32> = (0..v.len() as u32).collect();
    fn root(u: &mut [u32], mut a: u32) -> u32 { while u[a as usize] != a { u[a as usize] = u[u[a as usize] as usize]; a = u[a as usize]; } a }
    for f in t.iter() { let a = root(&mut u, f[0]); for k in 1..3 { let b = root(&mut u, f[k]); u[b as usize] = a; } }
    let r: Vec<u32> = (0..v.len() as u32).map(|i| root(&mut u, i)).collect();
    let mut w = vec![0f64; v.len()]; for f in t.iter() { w[r[f[0] as usize] as usize] += vol(v, f); }
    t.retain(|f| w[r[f[0] as usize] as usize].abs() >= min);
    let mut m = vec![u32::MAX; v.len()]; let mut nv = vec![];
    for f in t.iter_mut() { for k in f.iter_mut() { let i = *k as usize; if m[i] == u32::MAX { m[i] = nv.len() as u32; nv.push(v[i]); } *k = m[i]; } }
    *v = nv; w.iter().filter(|x| **x >= min).count()
}

/// Luồng rayon nhận việc lồng nhau trong lúc chờ, mỗi tầng giữ vài mảng [f32; N]: ngăn xếp mặc định 2 MB thỉnh thoảng tràn.
fn pool() { static O: std::sync::Once = std::sync::Once::new(); O.call_once(|| { let _ = rayon::ThreadPoolBuilder::new().stack_size(64 << 20).build_global(); }); }

/// # Safety: con trỏ và kích thước do geo.py cấp.
#[no_mangle] pub unsafe extern "C" fn vg_build(code: *const i32, imm: *const f32, nc: usize, nreg: usize, tabm: *const f32, tabd: *const f32, nt: usize,
        lo: *const f32, dim: *const u32, p: f32, sigma: f32, min: f32, lip: f32, bodies: *mut u32) -> *mut Solid {
    pool();
    let code: Vec<[i32; 5]> = raw(code, nc * 5).chunks(5).map(|c| [c[0], c[1], c[2], c[3], c[4]]).collect(); let imm = raw(imm, nc);
    let mut off = 0; let tabs: Vec<Tab> = raw(tabm, nt * 9).chunks(9).map(|m| { let n = [m[6] as usize, m[7] as usize, m[8] as usize]; let l = n[0] * n[1] * n[2];
        let d = raw(tabd.add(off), l).to_vec(); off += l; Tab { k: [m[0], m[1], m[2], m[3], m[4], m[5]], n, d } }).collect();
    let l = raw(lo, 3); let lo = [l[0], l[1], l[2]]; let d = raw(dim, 3); let n = [d[0] as usize, d[1] as usize, d[2] as usize];
    let mut f = vec![3f32; n[0] * n[1] * n[2]]; let ptr = f.as_mut_ptr() as usize;
    let bn = [n[0].div_ceil(B), n[1].div_ceil(B), n[2].div_ceil(B)];
    let half = p * B as f32 * 0.5 * 1.7321;
    (0..bn[0] * bn[1] * bn[2]).into_par_iter().for_each_init(|| vec![[0f32; N]; nreg.max(1)], |regs, b| {
        let o = [b / (bn[1] * bn[2]) * B, b / bn[2] % bn[1] * B, b % bn[2] * B];
        let h = [B.min(n[0] - o[0]), B.min(n[1] - o[1]), B.min(n[2] - o[2])];
        let c: Vec<f32> = (0..3).map(|a| lo[a] + p * (o[a] as f32 + 0.5 * B as f32)).collect();
        run(&code, imm, &tabs, &c[0..1], &c[1..2], &c[2..3], 1, regs); let v = regs[0][0];
        let fill = if v.abs() > half * lip + 3.0 { Some(v.clamp(-3.0, 3.0)) } else { None };
        if fill.is_none() { let (mut x, mut y, mut z) = ([0f32; N], [0f32; N], [0f32; N]); let mut m = 0;
            for i in 0..h[0] { for j in 0..h[1] { for k in 0..h[2] { x[m] = lo[0] + p * (o[0] + i) as f32; y[m] = lo[1] + p * (o[1] + j) as f32; z[m] = lo[2] + p * (o[2] + k) as f32; m += 1; } } }
            run(&code, imm, &tabs, &x, &y, &z, m, regs); }
        let mut m = 0; for i in 0..h[0] { for j in 0..h[1] { for k in 0..h[2] {
            let e = fill.unwrap_or_else(|| { let q = regs[0][m]; if q.is_nan() { 3.0 } else { q.clamp(-3.0, 3.0) } }); m += 1;
            let q = ((o[0] + i) * n[1] + o[1] + j) * n[2] + o[2] + k;
            // SAFETY: mỗi khối ghi vùng riêng
            unsafe { *(ptr as *mut f32).add(q) = e; } } } }
    });
    blur(&mut f, n, sigma);
    for i in 0..n[0] { for j in 0..n[1] { for k in 0..n[2] { if i == 0 || j == 0 || k == 0 || i + 1 == n[0] || j + 1 == n[1] || k + 1 == n[2] { f[(i * n[1] + j) * n[2] + k] = 3.0; } } } }
    let (mut v, mut t) = mc(&f, n, lo, p); *bodies = prune(&mut v, &mut t, min as f64) as u32;
    Box::into_raw(Box::new(Solid { lo, p, n, f, v, t }))
}
#[no_mangle] pub unsafe extern "C" fn vg_size(s: *const Solid, o: *mut u64) { *o = (*s).v.len() as u64; *o.add(1) = (*s).t.len() as u64; }
#[no_mangle] pub unsafe extern "C" fn vg_mesh(s: *const Solid, v: *mut f32, t: *mut u32) {
    std::ptr::copy_nonoverlapping((*s).v.as_ptr() as *const f32, v, (*s).v.len() * 3); std::ptr::copy_nonoverlapping((*s).t.as_ptr() as *const u32, t, (*s).t.len() * 3); }
#[no_mangle] pub unsafe extern "C" fn vg_free(s: *mut Solid) { drop(Box::from_raw(s)); }

/// Độ sâu lún lớn nhất (mm) giữa mọi cặp khối cho mỗi tư thế. mat: [tư thế][khối][3×4]. out: [tư thế][cặp]. pairs: (i, j).
#[no_mangle] pub unsafe extern "C" fn vg_collide(s: *const *const Solid, ns: usize, mat: *const f32, np: usize, pairs: *const u32, nq: usize, out: *mut f32) {
    let s: Vec<&Solid> = raw(s, ns).iter().map(|p| &**p).collect(); let mat = raw(mat, np * ns * 12); let pr: Vec<[usize; 2]> = raw(pairs, nq * 2).chunks(2).map(|c| [c[0] as usize, c[1] as usize]).collect();
    let bb: Vec<[[f32; 3]; 2]> = s.par_iter().map(|s| { let mut b = [[1e9f32; 3], [-1e9f32; 3]]; for v in &s.v { for k in 0..3 { b[0][k] = b[0][k].min(v[k]); b[1][k] = b[1][k].max(v[k]); } } b }).collect();
    let o = std::slice::from_raw_parts_mut(out, np * nq);
    o.par_iter_mut().enumerate().for_each(|(e, r)| { let (q, [i, j]) = (e / nq, pr[e % nq]); let mut deep = 0f32;
        for (a, b) in [(i, j), (j, i)] {
            let (ma, mb) = (&mat[(q * ns + a) * 12..][..12], &mat[(q * ns + b) * 12..][..12]);
            // a → b: Rbᵀ (Ra x + ta − tb)
            let mut m = [0f32; 12]; for r in 0..3 { for c in 0..4 { let mut v = 0.0; for k in 0..3 { v += mb[k * 4 + r] * (ma[k * 4 + c] - if c == 3 { mb[k * 4 + 3] } else { 0.0 }); } m[r * 4 + c] = v; } }
            let tf = |v: &[f32; 3]| [0, 1, 2].map(|r| m[r * 4] * v[0] + m[r * 4 + 1] * v[1] + m[r * 4 + 2] * v[2] + m[r * 4 + 3]);
            let (mut l, mut h) = ([1e9f32; 3], [-1e9f32; 3]);
            for c in 0..8 { let w = tf(&[0, 1, 2].map(|k| bb[a][c >> k & 1][k])); for k in 0..3 { l[k] = l[k].min(w[k]); h[k] = h[k].max(w[k]); } }
            if (0..3).any(|k| l[k] > bb[b][1][k] || h[k] < bb[b][0][k]) { break; }
            let g = s[b]; for v in &s[a].v { let w = tf(v); if (0..3).all(|k| w[k] > bb[b][0][k] && w[k] < bb[b][1][k]) {
                deep = deep.max(-tri(&g.f, &g.n, [0, 1, 2].map(|k| (w[k] - g.lo[k]) / g.p))); } }
        } *r = deep; });
}

/// Đếm điểm ảnh theo khối nhìn thấy trước nhất, cộng qua các hướng nhìn. dirs: [d, u, w] × số hướng. out: [tư thế][khối].
#[no_mangle] pub unsafe extern "C" fn vg_visible(s: *const *const Solid, ns: usize, mat: *const f32, np: usize, dirs: *const f32, nd: usize, res: f32, out: *mut u32) {
    let s: Vec<&Solid> = raw(s, ns).iter().map(|p| &**p).collect(); let mat = raw(mat, np * ns * 12); let ds = raw(dirs, nd * 9);
    let r: Vec<Vec<u32>> = (0..np * nd).into_par_iter().map(|e| { let (q, d) = (e / nd, &ds[(e % nd) * 9..][..9]); let w = 1200usize; let c = w as f32 / 2.0;
        let mut z = vec![1e9f32; w * w]; let mut id = vec![u32::MAX; w * w];
        for (i, g) in s.iter().enumerate() { let m = &mat[(q * ns + i) * 12..][..12];
            let pv: Vec<[f32; 3]> = g.v.iter().map(|v| { let x = [0, 1, 2].map(|r| m[r * 4] * v[0] + m[r * 4 + 1] * v[1] + m[r * 4 + 2] * v[2] + m[r * 4 + 3]);
                let dt = |k: usize| x[0] * d[k] + x[1] * d[k + 1] + x[2] * d[k + 2]; [dt(3) / res + c, dt(6) / res + c, dt(0)] }).collect();
            for t in &g.t { let [a, b, h] = t.map(|k| pv[k as usize]); let ar = (b[0] - a[0]) * (h[1] - a[1]) - (b[1] - a[1]) * (h[0] - a[0]); if ar.abs() < 1e-9 { continue; }
                let mn = |k: usize| a[k].min(b[k]).min(h[k]).ceil().max(0.0) as usize; let mx = |k: usize| a[k].max(b[k]).max(h[k]).floor().min(w as f32 - 1.0);
                for y in mn(1)..=(mx(1).max(-1.0) + 1.0) as usize { if y as f32 > mx(1) { break; } for x in mn(0)..=(mx(0).max(-1.0) + 1.0) as usize { if x as f32 > mx(0) { break; }
                    let (px, py) = (x as f32, y as f32);
                    let u = ((b[0] - px) * (h[1] - py) - (b[1] - py) * (h[0] - px)) / ar; let v = ((h[0] - px) * (a[1] - py) - (h[1] - py) * (a[0] - px)) / ar; let t = 1.0 - u - v;
                    if u >= -1e-5 && v >= -1e-5 && t >= -1e-5 { let k = u * a[2] + v * b[2] + t * h[2]; let o = y * w + x; if k < z[o] { z[o] = k; id[o] = i as u32; } } } } } }
        let mut n = vec![0u32; ns]; for i in id { if i != u32::MAX { n[i as usize] += 1; } } n }).collect();
    let o = std::slice::from_raw_parts_mut(out, np * ns); o.fill(0);
    for (e, n) in r.iter().enumerate() { for i in 0..ns { o[e / nd * ns + i] += n[i]; } }
}
