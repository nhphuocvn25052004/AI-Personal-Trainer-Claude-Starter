import sys,json; import numpy as np
from app.pipeline import squat; from app.schemas import build_result; from app.pipeline.pose import PoseSequence; from tests import skeleton
def flag(code,i,**k):
    s=skeleton.side_view(skeleton.squat_angles(5,**k)); s=PoseSequence(s.times,s.points+np.random.default_rng(i).normal(0,.004,s.points.shape),s.visibility)
    r=build_result(s,squat.analyze(s)); o={x.code:len(x.rep_indexes) for x in r.observations}; return o.get(code,0),r.rep_count
R={"depth":[],"ext":[]}
for b in np.arange(26,60,3.0):
    t=[flag("depth_above_parallel",i,bottom=b) for i in range(30)]; lean=np.radians((180-b)*.65); h=.2*np.cos(lean)/.25*100
    R["depth"].append(dict(x=float(h),bottom=float(b),flag=sum(a for a,_ in t)/sum(n for _,n in t),n=sum(n for _,n in t)))
for tp in range(153,173,2):
    t=[flag("incomplete_extension",i,top=float(tp)) for i in range(30)]; n=sum(n for _,n in t); R["ext"].append(dict(x=tp,flag=sum(a for a,_ in t)/max(n,1),n=n))
json.dump(R,open(sys.argv[1],"w"))
for k,v in R.items(): print(k,[(round(r["x"],1),round(r["flag"],3),r["n"]) for r in v])
