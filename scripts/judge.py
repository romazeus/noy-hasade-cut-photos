"""Which cuts may be shown: CUTS_DIR/evidence.json -> CUTS_DIR/passed.json. A photo that does not pass keeps its white ground.

The limits were frozen on 2026-12-31 before the sample that tested them was drawn. On all 1,819 photos: 1,465 pass; of 200 of those looked at
fresh, 6 were wrong (3%, 1.1 to 6.4). They are not to be tuned on photos they are then judged by."""
import json,os
W=os.environ['CUTS_DIR']
RULES=[('amb_t','>',15),('hole_eaten','>',.01),('v_cut','>',.05),('frame','>',.15),('lost','>',.28),('iou','<',.8),('apart_near','>',.015)]
def why(e): return 'no product found' if e.get('none') else next((k for k,op,v in RULES if (e[k]>v if op=='>' else e[k]<v)),None)
if __name__=='__main__':
    E=json.load(open(W+'/evidence.json')); ok=sorted(n for n,e in E.items() if why(e) is None); json.dump(ok,open(W+'/passed.json','w')); print(len(ok),'of',len(E))
