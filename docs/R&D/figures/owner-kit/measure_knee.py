"""Đo cơ cấu gối từ video kit của Danny (IMG_3589.mp4). Toạ độ đọc bằng mắt trên khung hình phóng 3 lần.
Chuẩn hoá theo e = khoảng cách hai chốt trên khối gối (P1 = chốt lớn phía sau, P2 = chốt nhỏ phía trước).
So với mô hình tay quay - con trượt: tay quay e, thanh L, đường trượt cách P1 một đoạn d."""
import json, math
import numpy as np
# t, P1, P2, D(hộp có chấm, cố định trên đùi), ray đùi (gần gối -> phía hông), F(đầu trụ trước), C(mép tấm gân trước, phía gối), N,K (hai mốc trên ống chân)
R=[
(3.4,(353,698),(457,647),(357,480),((228,543),(130,305)),(420,430),(394,367),(430,960),(567,1020)),
(5.0,(444,726),(564,684),(458,509),((330,555),(250,318)),(545,465),(510,380),(482,1002),(617,1082)),
(5.8,(530,685),(645,624),(490,463),((372,547),(235,318)),(575,412),(525,335),(602,957),(742,1037)),
(7.5,(641,699),(728,602),(517,508),((437,630),(235,480)),(588,418),(502,372),(773,940),(913,1022)),
(9.2,(775,493),(835,373),(598,340),((553,490),(310,410)),(640,240),(540,215),(943,697),(1080,787)),
(11.7,(794,476),(772,342),(550,480),((590,590),(365,660)),(530,360),(432,392),(1000,578),(1128,686)),
(13.3,(806,548),(780,415),(566,592),((630,680),(425,800)),(545,480),(440,520),(1007,643),(1132,751)),
(15.0,(812,495),(787,362),(590,612),((690,675),(530,850)),(570,480),(467,552),(1015,595),(1138,706)),
(16.7,(714,478),(688,342),(515,648),((710,560),(540,890)),(500,500),(405,580),(920,582),(1053,698)),
(17.6,(667,461),(643,326),(500,658),((685,545),(560,900)),(470,500),(380,585),(875,568),(1010,687)),
(19.6,(583,433),(563,292),(472,668),((625,520),(600,900)),(395,470),(350,575),(792,555),(924,673)),
]
v=lambda a,b:np.array(b,float)-np.array(a,float)
ang=lambda w:math.degrees(math.atan2(-w[1],w[0]))
rows=[]
for t,P1,P2,D,(r0,r1),F,C,N,K in R:
    e=np.linalg.norm(v(P1,P2)); u=v(r0,r1); u/=np.linalg.norm(u)
    p=v(P1,P2)-v(P1,P2).dot(u)*u; n=p/np.linalg.norm(p)
    if t>16: n=np.array([-u[1],u[0]]); n=n if n[0]<0 else -n   # gập sâu: mặt trước đùi ở bên trái ảnh
    b=ang(v(P1,P2)); s=ang(v(N,K)); a=ang(u)
    rows.append(dict(t=t,block_shin=b-s,thigh_block=(a-b)%360,D=v(P1,D).dot(u)/e,
      F=v(P1,F).dot(u)/e,d=v(P1,F).dot(n)/e,link=np.linalg.norm(v(P2,F))/e,C=v(P1,C).dot(u)/e))
b0,a0=rows[0]["block_shin"],rows[0]["thigh_block"]
for r in rows:
    r["g1"]=r["block_shin"]-b0; r["g2"]=r["thigh_block"]-a0; r["g"]=r["g1"]+r["g2"]
# khớp mô hình: F(phi)=cos phi + sqrt(L^2-(d-sin phi)^2)
best=min(((sum((math.cos(f)+math.sqrt(max(L*L-(d-math.sin(f))**2,0))-r["F"])**2 for r in rows for f in [math.radians(r["thigh_block"])]),L,d)
  for L in np.arange(1.2,2.4,.02) for d in np.arange(.8,2.0,.02)))
sse,L,d=best
for r in rows:
    f=math.radians(r["thigh_block"]); r["F_model"]=math.cos(f)+math.sqrt(max(L*L-(d-math.sin(f))**2,0))
print("t    khối/ống  đùi/khối  tổng   D/e   F/e  môhình  d/e  thanh/e  C/e")
for r in rows: print(f"{r['t']:<5}{r['g1']:7.0f}{r['g2']:9.0f}{r['g']:8.0f}{r['D']:7.2f}{r['F']:6.2f}{r['F_model']:7.2f}{r['d']:6.2f}{r['link']:7.2f}{r['C']:7.2f}")
print(f"khớp nhất: L={L:.2f}e d={d:.2f}e RMS={math.sqrt(sse/len(rows)):.3f}e; đo TB thanh={np.mean([r['link'] for r in rows]):.2f}±{np.std([r['link'] for r in rows]):.2f}")
json.dump(dict(rows=rows,fit=dict(L=L,d=d,rms=math.sqrt(sse/len(rows)))),open("measure_knee.json","w",encoding="utf-8"),indent=1,ensure_ascii=False)
