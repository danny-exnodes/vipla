# Nghiên cứu "Dust" cho quy trình VPII Tusker — 2026-12-20

> Loại: nghiên cứu, chỉ đọc. Không cài đặt, không tải mô hình, không sửa mã.
> Nguồn yêu cầu: Danny gửi link Facebook https://www.facebook.com/share/p/1AA5fxeNCM/?mibextid=wwXIfr

## Tóm tắt

- **Bài Facebook:** chỉ đọc được tiêu đề (phần thân bị cắt, cần đăng nhập): *"Model 9B viết file Python để dựng vật thể 3D, chạy local trên 1 GPU"*, đăng ở nhóm "Nghiên AI". Không đọc được nội dung chi tiết, không có link nào hiện ra.
- **"Dust" ở đây gần như chắc chắn là Dust của Sandflow** (ra mắt 15/12/2026): họ mô hình 2B/4B/9B (tinh chỉnh từ Qwen3.5) nhận 1–4 ảnh, bảng ba mặt có kích thước, hoặc câu chữ, và **viết ra một chương trình Python (thư viện Sand3D)**. Chạy chương trình đó thì ra GLB/STL. Tiêu đề bài viết khớp đúng mô tả này. DUSt3R (Naver) và Dust.tt **không** khớp tiêu đề.
- **Chạy được trên máy hiện tại:** bản 9B int8 cần khoảng 12 GB VRAM trên RTX 30 trở lên, tức vừa RTX 5070 Ti 16 GB. Có node ComfyUI chính thức và hỗ trợ Windows. Yêu cầu thêm 32 GB RAM hệ thống và ComfyUI ≥ 0.47.0.
- **Chặn lớn nhất là giấy phép:** trọng số Dust theo **CC BY-NC 4.0, không cho dùng thương mại**. Tusker là sản phẩm thương mại nên **không được đưa Dust vào quy trình sản xuất** nếu chưa có giấy phép thương mại riêng từ Sandflow (chưa thấy kênh liên hệ giấy phép nào). Ngược lại, thư viện Sand3D (Apache-2.0), bộ dữ liệu (CC BY 4.0) và node ComfyUI (Apache-2.0) đều dùng thương mại được.
- **Về kỹ thuật, Dust không giải quyết đúng vấn đề của bước 2.** Dust dựng vật thể bằng các khối nguyên thủy theo tham số (hộp, đùn, xoay, vát, khoét) trong **một lần chạy**. Kết quả mạnh ở đồ vật cứng và chi tiết CAD đơn lẻ. Nhà phát triển ghi rõ: "cụm lắp ráp lớn và ảnh rối hỏng nhiều hơn", "người, sinh vật hiếm khi ra đẹp". Một robot dạng người đầy chi tiết như Tusker rơi đúng vào vùng yếu. Điểm F1@2 % trên vật thể thường chỉ 0,475. Dự kiến ra một khối "lắp gạch" thô, mất silhouette, chứ không giữ được khe, đĩa khớp, mép giáp. Đây là dự đoán **chưa kiểm chứng**.
- **Giá trị thật nằm ở ý tưởng "3D-as-code", không nằm ở mô hình.** Quy trình hiện tại đã sinh khung và giáp bằng mã (manifold3d). Hai thứ dùng lại được mà không vướng giấy phép: (a) thư viện Sand3D (fillet, chamfer, pocket, hole, shell, xuất STL), (b) để Claude viết mã chi tiết cơ khí từng mảnh theo ảnh concept. Theo bảng của chính Sandflow, Claude Opus 5.5 đạt 0,485 trên 3DCodeBench, cao hơn Dust 9B (0,475).
- **Đề xuất:** không tích hợp Dust vào sản xuất. Nếu muốn thử, chỉ làm thí nghiệm R&D nhỏ sau khi Danny chấp nhận rủi ro giấy phép (xem §6), hoặc tốt hơn là thử phương án Claude + Sand3D/manifold3d cho 1 mảnh giáp.

## 1. Link Facebook

| Mục | Kết quả |
|---|---|
| Truy cập | WebFetch đọc được tiêu đề và tên trang. Phần thân bị cắt (Facebook đòi đăng nhập). |
| Tiêu đề | "Model 9B viết file Python để dựng vật thể 3D, chạy local trên 1 GPU" |
| Trang đăng | "Nghiên AI (một phiên bản mới của cộng đồng Nghiện AI)" |
| Link hoặc tên công cụ trong bài | Không thấy trong phần đọc được |

Kết luận về danh tính là **suy luận từ tiêu đề**: 9B tham số, viết Python, dựng vật thể 3D, chạy local một GPU, cộng thêm thời điểm (Dust ra 15/12/2026, bài chia sẻ ngay sau đó). Không có ứng viên nào khác khớp cả bốn điểm này.

## 2. Các ứng viên tên "Dust"

| Ứng viên | Là gì | Khớp tiêu đề bài? | Liên quan quy trình |
|---|---|---|---|
| **Dust (Sandflow)** | LLM 2B/4B/9B viết chương trình Sand3D Python, chạy ra mesh 3D | **Có**, khớp hoàn toàn | Bước 2 (dựng khối) và phần nào bước 3 (sinh chi tiết bằng mã) |
| DUSt3R / MASt3R (Naver Labs) | Dựng đám điểm 3D và tư thế máy ảnh từ nhiều ảnh, không cần hiệu chỉnh máy ảnh | Không (không viết Python, không phải 9B) | Có thể dùng quét bản in thử. Giấy phép NC. |
| VGGT (Meta) | Cùng họ "feed-forward 3D reconstruction", kế tiếp DUSt3R | Không | Có bản checkpoint thương mại. Dùng được để quét bản in thử. |
| Dust.tt | Nền tảng xây agent AI cho doanh nghiệp (SaaS) | Không | Gần như không liên quan: điều phối quy trình đã làm bằng Claude Code. **Chưa kiểm chứng** trong phiên này (không mở trang). |

## 3. Dust (Sandflow): chi tiết

### 3.1 Nó làm gì

- **Đầu vào:** 1 ảnh; tối đa 4 ảnh quanh vật thể (không cần khai báo góc); một "reference sheet" nhiều góc có thể kèm nhãn và đường kích thước; câu mô tả; hoặc 4 ảnh 512×512 render từ một mesh hay CAD có sẵn theo góc cố định ([codrops](https://tympanus.net/codrops/discover/dust/), [HF model card](https://huggingface.co/Sandflow/dust-research-v1-9b)).
- **Header JSON:** `form` (`parts` mỗi phần một hàm, hoặc `flat` một khối CAD), `joints` (khai báo bản lề, trượt), `bbox` / `largest_dimension` (kích thước đích). Theo nhà phát triển, "phần lớn kết quả nằm trong 10 % trên mọi trục" của bbox ([HF](https://huggingface.co/Sandflow/dust-research-v1-9b)).
- **Đầu ra:** một chương trình Python Sand3D: phần assembly ở đầu, mỗi bộ phận một hàm có tên, kích thước theo mm, trục z hướng lên. Sửa một con số rồi chạy lại là ra biến thể ([sandflow.ai/dust](https://sandflow.ai/dust/)).
- **Cách huấn luyện:** SFT trên hơn 110 nghìn chương trình Sand3D, rồi RL với phần thưởng tính theo tính hợp lệ, tính liên thông, tỉ lệ tuyệt đối, hình dáng và bề ngoài ([arXiv 2612.20963](https://arxiv.org/abs/2612.20963)).

### 3.2 Sand3D (thư viện)

- Chạy trên `bpy` (Blender làm thư viện Python), Python 3.13 hoặc 3.11 ([GitHub sand3d](https://github.com/Sandflow-ai/sand3d)).
- Thao tác: extrude, revolve, sweep, loft, hull; cut, join, intersect, split, hole, pocket, fillet, chamfer, shell, bend, twist, taper ([GitHub sand3d](https://github.com/Sandflow-ai/sand3d)).
- Xuất: GLB, STL, OBJ, URDF, USD, IFC. **Không có STEP.** Trang không nói gì về việc mesh có kín nước hay manifold hay không (**chưa kiểm chứng**). Điểm này quan trọng vì bước 3 của dự án dùng manifold3d.
- Giấy phép **Apache-2.0**, dùng thương mại được.

### 3.3 Chất lượng (số liệu đều do nhà phát triển tự đo)

| Benchmark (F1@2 %, một lần chạy) | Dust 2B | Dust 4B | Dust 9B | Claude Opus 5.5 | GPT-6.2 Sol |
|---|---|---|---|---|---|
| 3DCodeBench (đồ vật thường, 4 ảnh) | 0,452 | 0,467 | 0,475 | 0,485 | 0,537 |
| CADBench (1 ảnh xám chi tiết máy) | 0,686 | 0,694 | 0,712 | 0,777 | 0,959 |
| Sand3D-Bench (gần phân phối huấn luyện) | 0,627 | 0,663 | 0,666 | 0,625 | 0,717 |

Nguồn: [comfyui-wiki](https://comfyui-wiki.com/en/news/2026-12-16-dust), [sandflow.ai/dust](https://sandflow.ai/dust/). Sandflow tự công bố, chưa có đánh giá độc lập.

**Hạn chế được nêu:** người, động vật, sinh vật hiếm khi ra đẹp; cụm lắp ráp lớn và ảnh rối hỏng nhiều hơn; không có texture ảnh; vài phần trăm chương trình chạy lỗi; chỉ chạy một lần, chưa có vòng tự sửa lỗi ([GitHub comfyui-dust](https://github.com/Sandflow-ai/comfyui-dust), [press](https://sandflow.ai/press/dust-9b/)). Không nguồn nào nói về khả năng giữ chi tiết nhỏ.

**So với Hunyuan3D 2.1 (nhận định, chưa kiểm chứng trên Tusker):**

| Tiêu chí | Hunyuan3D 2.1 (hiện dùng) | Dust 9B |
|---|---|---|
| Kiểu biểu diễn | Trường ẩn, ra mesh hữu cơ, trơn | Ghép khối nguyên thủy có tham số |
| Silhouette tổng | Khá sát concept | Dự kiến thô hơn, đơn giản hóa |
| Cạnh sắc, mặt phẳng, vát | Bị làm tròn ("cơ bắp") | Có sẵn (chamfer/fillet theo đúng định nghĩa) |
| Khe, đĩa khớp, mép giáp nhỏ | Mất | Chỉ có nếu mô hình "nghĩ" ra. Một lần chạy cho cả robot gần như chắc sẽ bỏ qua. |
| Lỗi hình kiểu "ống cong thành vòng" | Có | Kiểu lỗi khác: bộ phận đặt sai, thiếu bộ phận, chương trình không chạy |
| Robot dạng người, nhiều bộ phận | Làm được | Nằm trong vùng yếu đã công bố |
| Sửa được | Không (mesh) | Có (sửa số trong mã) |

### 3.4 Phần cứng, Windows, ComfyUI

| File trọng số | Dung lượng | VRAM gợi ý | Vừa 5070 Ti 16 GB? |
|---|---|---|---|
| 9B int8_convrot (mặc định) | 9,5 GB | 12 GB+ (RTX 30 trở lên) | Có |
| 9B w4a8_gptq | 6,9 GB | 10–11 GB | Có |
| 4B int8_convrot | 4,6 GB | 8–9 GB | Có |
| 2B bf16 | 4,4 GB | dưới 8 GB, chạy được CPU | Có |
| 9B bf16 | 18,8 GB | 24 GB+ | **Không** |

Nguồn: [GitHub comfyui-dust](https://github.com/Sandflow-ai/comfyui-dust), [comfyui-wiki](https://comfyui-wiki.com/en/news/2026-12-16-dust). Bản lượng tử hóa được cho là lệch ≤ 0,02 so với bf16 (tự công bố).

- **Node ComfyUI:** `Sandflow-ai/comfyui-dust` (Apache-2.0) gồm 4 node: Dust Views, Dust Generate (Image), Dust Generate (Text), Sand3D Execute. GLB ra ở `ComfyUI/output/3d/`. Cần ComfyUI ≥ 0.47.0. Trang sandflow.ai lại trỏ tới `github.com/Chat3D-Team/dust-comfyui`. Hai địa chỉ không khớp nhau, repo `Sandflow-ai/comfyui-dust` đã được xác nhận tồn tại.
- **RAM hệ thống:** yêu cầu 32 GB. RAM thực tế của máy dự án: `?`, cần kiểm tra.
- **Windows:** được hỗ trợ (cần VC++ Redistributable x64). Trên Windows, sandbox chỉ còn bước kiểm mã trước khi chạy cộng với process dùng một lần, không có cách ly bubblewrap.
- **Môi trường cài đặt:** lần chạy đầu, Sand3D Execute tự tải môi trường Python khoảng 410 MB vào `%LOCALAPPDATA%\comfyui_dust\`, tức **nằm ngoài `en-gunpla/env/`**. Điều này vi phạm quy tắc "mọi thứ cài trong env/" nếu không chuyển đường dẫn. Chưa thấy biến cấu hình để đổi chỗ (**chưa kiểm chứng**).
- **Phiên bản ComfyUI đang dùng** (lấy từ claude-film-lab): `?`, chưa kiểm tra xem có ≥ 0.47.0 không.

### 3.5 Giấy phép

| Thành phần | Giấy phép | Thương mại |
|---|---|---|
| Trọng số Dust 2B/4B/9B | CC BY-NC 4.0 ([HF](https://huggingface.co/Sandflow/dust-research-v1-9b)) | **Không** |
| Node comfyui-dust | Apache-2.0 | Có |
| Thư viện Sand3D | Apache-2.0 | Có |
| Bộ dữ liệu Sand3D, Organic | CC BY 4.0 ([press](https://sandflow.ai/press/dust-9b/)) | Có (ghi công) |
| Mô hình nền Qwen3.5-9B | Apache-2.0 | Có |

- Trang chính thức và thông cáo báo chí không có giá, API trả phí hay liên hệ giấy phép thương mại. Chỉ có email báo chí press@sandflow.ai và danh sách chờ ứng dụng "Try 3D-as-Code".
- Việc **đầu ra** (mã hoặc mesh do mô hình NC sinh ra) có bị ràng buộc NC hay không là vùng xám pháp lý. **Cần hỏi tư vấn pháp lý**, không tự kết luận. Thận trọng nhất: coi như mọi đầu ra của Dust không được đưa vào sản phẩm.

### 3.6 Độ trưởng thành

Ra mắt 15/12/2026, tức mới 5 ngày. Bản tên "dust-research-v1". Repo node khoảng 134 sao. Paper chỉ có trên arXiv, chưa qua bình duyệt. Chưa có đánh giá độc lập. **Mức trưởng thành: thấp, giai đoạn nghiên cứu.**

## 4. DUSt3R / MASt3R / VGGT (để đủ bối cảnh)

- **Làm gì:** từ 2 tới N ảnh thật, dựng đám điểm hoặc độ sâu và tư thế máy ảnh, không cần hiệu chỉnh máy ảnh. Đây là **tái tạo** cảnh có thật, không phải **sinh** hình mới.
- **Không hợp cho bước 2:** các góc front/back/side của concept do Qwen-Image vẽ không nhất quán hình học giữa các ảnh, mà phương pháp tái tạo lại giả định đó là một vật thể thật. Kết quả dự kiến là đám điểm rách hoặc lệch (**chưa kiểm chứng**, suy luận từ nguyên lý).
- **Có thể hợp cho việc "đo bản in thử so với bản vẽ"**, nhưng ở cỡ mô hình in resin (vài cm) độ chính xác mm của các mô hình này **chưa kiểm chứng**. Photogrammetry cổ điển hoặc máy quét có thể đáng tin hơn.
- **Giấy phép:** DUSt3R và MASt3R đều CC BY-NC-SA 4.0, không thương mại; checkpoint còn kèm điều khoản của các bộ dữ liệu huấn luyện ([naver/dust3r](https://github.com/naver/dust3r), [naver/mast3r](https://github.com/naver/mast3r)). VGGT có bản **VGGT-1B-Commercial** cho dùng thương mại, trừ mục đích quân sự, tải cần đăng ký ([HF VGGT-1B-Commercial](https://huggingface.co/facebook/VGGT-1B-Commercial)). Chưa đọc trực tiếp văn bản LICENSE.

## 5. Có cắm được vào quy trình không?

| Chỗ cắm | Khả thi kỹ thuật | Lợi ích dự kiến | Rủi ro | Kết luận |
|---|---|---|---|---|
| Thay bước 2: 4 góc concept → Dust → khối cả robot | Chạy được | Cạnh sắc, mặt phẳng, có tham số | Robot dạng người và cụm lớn là vùng yếu đã công bố; silhouette thô; giấy phép NC | **Không nên** |
| Bổ sung bước 2: cắt từng mảnh (đĩa vai, giáp gối, mũ) từ concept → Dust → chi tiết có tham số, ghép lên khối Hunyuan | Khả thi hơn (gần CADBench, hợp với `form=parts` + `bbox`) | Có thể lấy lại đĩa khớp, mép vát | Giấy phép NC; Sand3D có thể ra mesh không manifold; công ghép | Chỉ đáng làm **thí nghiệm R&D** |
| Render 4 góc mesh Hunyuan → Dust ("mesh → code") để trừu tượng hóa thành khối cứng | Có hỗ trợ đầu vào kiểu này | Biến khối "cơ bắp" thành khối mặt phẳng | Mất thêm chi tiết; NC | Thử phụ, ưu tiên thấp |
| Bước 3 (sinh giáp bằng mã): dùng **thư viện Sand3D** (không dùng mô hình) | Có, Apache-2.0 | fillet, chamfer, pocket, shell sẵn có | Phụ thuộc `bpy` (khoảng 410 MB); trùng vai trò với manifold3d (Rule 7: không trộn hai hệ) | Chỉ cân nhắc nếu manifold3d thiếu thao tác. Hiện chưa có bằng chứng thiếu. |
| Bước 3: **Claude viết mã chi tiết cơ khí** theo ảnh crop concept (manifold3d) | Có, không phát sinh giấy phép | Theo số của Sandflow, ngang hoặc hơn Dust 9B | Tốn token; vẫn là một lần chạy nếu không có vòng render-so-sánh | **Đề xuất thử trước** |
| Quét bản in thử → đo sai lệch | DUSt3R/MASt3R (NC) hoặc VGGT-Commercial | Vòng phản hồi bản in | Độ chính xác mm chưa rõ | Để sau, khi đã có bản in |
| Điều phối bằng Dust.tt | — | Không đáng kể | Thêm SaaS, dữ liệu ra ngoài | **Không** |

## 6. Đề xuất bước thử nhỏ nhất

**Phương án A (không vướng giấy phép, ưu tiên):** chọn 1 mảnh giáp có chi tiết cơ khí rõ trong concept (ví dụ đĩa khớp vai). Crop ảnh concept, để Claude viết mã manifold3d cho mảnh đó với kích thước lấy theo khối Hunyuan. Render rồi so trực quan với crop concept, sau đó lặp 2–3 vòng. Thước đo: chi tiết (khe, đĩa, mép) có hiện ra không; "độ chính xác nhìn thấy" của vùng đó có tăng không. Chi phí: khoảng 1 phiên làm việc, 0 đồng, không cài gì.

**Phương án B (Dust, chỉ R&D, cần Danny duyệt trước):**
1. Danny xác nhận chấp nhận dùng mô hình CC BY-NC 4.0 cho thử nghiệm nội bộ, với cam kết **không đưa đầu ra vào sản phẩm**. Việc dùng nội bộ trong công ty thương mại có được tính là "non-commercial" hay không cũng là vùng xám, nên hỏi tư vấn pháp lý hoặc hỏi thẳng Sandflow.
2. Kiểm tra trước: RAM máy ≥ 32 GB; ComfyUI ≥ 0.47.0; cách đưa cache `%LOCALAPPDATA%\comfyui_dust\` vào `en-gunpla/env/`.
3. Cài node `Sandflow-ai/comfyui-dust` và tải `dust-research-v1-9b_w4a8_gptq` (6,9 GB) hoặc int8 (9,5 GB) vào `env/`.
4. Chạy 2 ca: (i) 4 góc concept của cả robot với `form=parts`, `bbox` theo kích thước khối hiện tại; (ii) 1 mảnh đã crop (cùng mảnh với phương án A).
5. Đo bằng thước đo "độ chính xác nhìn thấy" hiện có, so với `mesh_concept_hy_s7.glb` và với phương án A. Kiểm thêm mesh có manifold không (manifold3d nhận được không).

Chi phí B: khoảng nửa ngày, khoảng 10 GB ổ đĩa, 0 đồng tiền phí.
Tiêu chí bỏ: nếu ca (ii) không tốt hơn phương án A rõ rệt thì dừng, vì đằng nào cũng không dùng được thương mại.

## 7. Câu hỏi mở

- RAM hệ thống của máy: `?`
- Phiên bản ComfyUI trong `env/`: `?`
- Sandflow có bán giấy phép thương mại không: `?` (chưa tìm thấy)
- Mesh xuất từ Sand3D có manifold hay kín nước không: `?`
- Đầu ra của mô hình CC BY-NC có bị ràng buộc NC không: cần tư vấn pháp lý.

## Nguồn

- Bài Facebook (chỉ đọc được tiêu đề): https://www.facebook.com/share/p/1AA5fxeNCM/?mibextid=wwXIfr
- Trang dự án Dust: https://sandflow.ai/dust/
- Thông cáo: https://sandflow.ai/press/dust-9b/
- Paper: https://arxiv.org/abs/2612.20963
- Model card 9B: https://huggingface.co/Sandflow/dust-research-v1-9b
- Bộ sưu tập HF: https://huggingface.co/collections/Sandflow/dust
- Node ComfyUI: https://github.com/Sandflow-ai/comfyui-dust
- Thư viện Sand3D: https://github.com/Sandflow-ai/sand3d
- Bài Codrops: https://tympanus.net/codrops/discover/dust/
- ComfyUI Wiki: https://comfyui-wiki.com/en/news/2026-12-16-dust
- DUSt3R: https://github.com/naver/dust3r
- MASt3R: https://github.com/naver/mast3r
- VGGT bản thương mại: https://huggingface.co/facebook/VGGT-1B-Commercial
