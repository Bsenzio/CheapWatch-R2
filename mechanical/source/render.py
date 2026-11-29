import FreeCAD as App, json
d=App.openDocument("D:/AltiumProjects/CheapWatch R2/3D_Enclosure/CheapWatchR2_Enclosure.FCStd")
out={}
def sl(norm,pos):
    r={}
    for o in d.Objects:
        polys=[]
        try:
            for w in o.Shape.slice(App.Vector(*norm),pos):
                polys.append([[p.x,p.y,p.z] for p in w.discretize(Deflection=0.05)])
        except Exception as e: pass
        r[o.Name]=polys
    return r
out["y27"]=sl((0,1,0),27.0); out["y26"]=sl((0,1,0),26.0); out["z2"]=sl((0,0,1),1.8); out["z38"]=sl((0,0,1),3.8); out["z5"]=sl((0,0,1),5.0)
json.dump(out,open("_sl.json","w"))
