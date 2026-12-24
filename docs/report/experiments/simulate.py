"""Thí nghiệm bổ sung cho báo cáo: loại trừ từng luật, độ nhạy ngưỡng, mô phỏng nhiễu/che khuất/góc quay."""
import json, sys, contextlib
from pathlib import Path
import numpy as np
from app.pipeline import squat
from app.pipeline.pose import PoseSequence
from tests import skeleton
B = Path(sys.argv[1]); R = {}
vids = ["racked","side","raise","demo","goblet","wiki"]
truth = {"racked":5,"side":6,"raise":6}
def load(v):
    z=np.load(B/f"{v}.npz"); return PoseSequence(z["times"],z["points"],z["visibility"])
P={v:load(v) for v in vids}
@contextlib.contextmanager
def patch(**k):
    old={n:getattr(squat,n) for n in k}
    for n,v in k.items(): setattr(squat,n,v)
    try: yield
    finally:
        for n,v in old.items(): setattr(squat,n,v)
def run(p):
    r=squat.analyze(p); return r.reason or len(r.reps)
inf=1e9
ab={"Đầy đủ":{}, "Bỏ giới hạn nghiêng thân":dict(MAX_TRUNK_LEAN_DEG=inf),"Bỏ ROM gối tối thiểu":dict(MIN_KNEE_ROM_DEG=-inf),
"Bỏ ROM hông tối thiểu":dict(MIN_HIP_ROM_DEG=-inf),"Bỏ độ hạ hông":dict(MIN_HIP_DROP=-inf),"Bỏ giới hạn cổ chân":dict(MAX_ANKLE_TRAVEL=inf),
"Bỏ kiểm tra góc quay":dict(MAX_SIDE_VIEW_RATIO=inf),"Bỏ ngưỡng khớp thấy rõ":dict(MIN_USABLE_RATIO=0.0),
"Bỏ mọi điều kiện squat":dict(MAX_TRUNK_LEAN_DEG=inf,MIN_KNEE_ROM_DEG=-inf,MIN_HIP_ROM_DEG=-inf,MIN_HIP_DROP=-inf,MAX_ANKLE_TRAVEL=inf),
"Bỏ lọc làm trơn":dict(smooth=lambda v:v)}
R["ablation"]={}
for n,k in ab.items():
    with patch(**k): R["ablation"][n]={v:run(P[v]) for v in vids}
R["descent"]={}
for d in range(60,176,5):
    with patch(DESCENT_KNEE_DEG=float(d),ASCENT_KNEE_DEG=float(min(d+10,179))): R["descent"][d]={v:run(P[v]) for v in truth}
R["fps_real"]={}
for step in (1,2,3,4,5,6):
    R["fps_real"][round(15/step,2)]={v:run(PoseSequence(P[v].times[::step],P[v].points[::step],P[v].visibility[::step])) for v in truth}
# tỉ số vai/thân
R["view_ratio"]={}
for v in vids:
    p=P[v]; pts=np.where(p.visibility[...,None]>=.5,p.points,np.nan); side=squat._clearer_side(p.visibility[~np.isnan(p.points[:,0,0])])
    t=np.nanmedian(np.linalg.norm(pts[:,squat.SHOULDER[side]]-pts[:,squat.HIP[side]],axis=1))
    j=[pts[:,q[side]] for q in (squat.SHOULDER,squat.HIP,squat.KNEE,squat.ANKLE)]
    R["view_ratio"][v]=dict(ratio=float(np.nanmedian(abs(p.points[:,11,0]-p.points[:,12,0]))/t),usable=float((~np.isnan(np.stack(j)).any(axis=(0,2))).mean()))
# --- mô phỏng ---
rng=np.random.default_rng(2026)
def synth(noise,seed,reps=10,bottom=80,rep_s=3.0,trunk=.4):
    s=skeleton.side_view(skeleton.squat_angles(reps,bottom=bottom,rep_s=rep_s),trunk=trunk)
    n=np.random.default_rng(seed).normal(0,noise,s.points.shape); return PoseSequence(s.times,s.points+n,s.visibility)
def stats(make,n=30,truth_reps=10,bottom=80):
    e=[];a=[]
    for i in range(n):
        r=squat.analyze(make(i)); c=len(r.reps); e.append(c-truth_reps); a+= [x.min_knee_angle_deg-bottom for x in r.reps]
    e=np.array(e); return dict(mae=float(abs(e).mean()),over=int(e[e>0].sum()),under=int(-e[e<0].sum()),exact=float((e==0).mean()),bias=float(np.mean(a)) if a else None,amae=float(np.mean(np.abs(a))) if a else None,n=n)
R["noise"]={}
for s in (0,.0025,.005,.0075,.01,.0125,.015,.02,.025,.03):
    d={"filter":stats(lambda i:synth(s,i))}
    with patch(smooth=lambda v:v): d["nofilter"]=stats(lambda i:synth(s,i))
    R["noise"][s]=d
R["tempo"]={}
for t in (.4,.5,.6,.8,1.0,1.5,2,3,5,8,11,13): R["tempo"][t]=stats(lambda i:synth(.004,i,rep_s=t))
R["depth"]={}
for b in (40,60,80,100,110,120,130,135,140,145): R["depth"][b]=stats(lambda i:synth(.004,i,bottom=b),bottom=b)
def occl(rate,i,block):
    p=synth(.004,i); g=np.random.default_rng(1000+i); n=len(p.times); m=np.zeros(n,bool)
    while m.mean()<rate: k=g.integers(0,n); m[k:k+block]=True
    p.points[m]=np.nan; p.visibility[m]=0; return p
R["occl"]={b:{r:stats(lambda i:occl(r,i,b)) for r in (0,.05,.1,.2,.3)} for b in (1,3,5,10)}
# góc lệch camera: chiếu trực giao, bề rộng vai thật 0.18 (đơn vị chiều cao ảnh), thân 0.25
def yaw(deg,i,bottom=80):
    p=synth(.002,i,bottom=bottom); q=p.points.copy(); c=q[:,24:25,0].copy()
    q[...,0]=c+(q[...,0]-c)*np.cos(np.radians(deg)); q[:,12,0]=q[:,11,0]+.18*np.sin(np.radians(deg)); return PoseSequence(p.times,q,p.visibility)
R["yaw"]={}
for d in range(0,65,5):
    s={b:stats(lambda i:yaw(d,i,b),n=10,bottom=b) for b in (60,80,100)}
    s["refused"]=float(np.mean([squat.analyze(yaw(d,i)).reason=="side_view_required" for i in range(10)])); R["yaw"][d]=s
    with patch(MAX_SIDE_VIEW_RATIO=inf): s["nocheck"]={b:stats(lambda i:yaw(d,i,b),n=10,bottom=b) for b in (60,80,100)}
R["neg"]={}
for n,f in {"Đứng yên":lambda i:synth(.004,i,bottom=174),"Nhún gối nhẹ (145°)":lambda i:synth(.004,i,bottom=145),"Cúi nhặt vật":lambda i:synth(.004,i,bottom=110,trunk=1.15)}.items():
    c=[len(squat.analyze(f(i)).reps) for i in range(100)]; R["neg"][n]=dict(false=int(sum(c)),videos=int(sum(x>0 for x in c)),n=100)
json.dump(R,open(B/"exp.json","w"),ensure_ascii=False,indent=1,default=float)
sig={}
for v in truth:
    p=P[v]; pts=np.where(p.visibility[...,None]>=.5,p.points,np.nan); side=squat._clearer_side(p.visibility[~np.isnan(p.points[:,0,0])])
    j=[pts[:,q[side]] for q in (squat.SHOULDER,squat.HIP,squat.KNEE,squat.ANKLE)]; t=float(np.nanmedian(np.linalg.norm(j[0]-j[1],axis=1)))
    s=squat._signals(p.times,j,t); from_=squat.joint_angle(j[1],j[2],j[3])
    np.savez(B/f"sig_{v}.npz",t=s.times,knee=s.knee,hip=s.hip,trunk=s.trunk,h=s.hip_height,raw=from_,side=side)
