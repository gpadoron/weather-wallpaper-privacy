import json
from lib import *
def render(sites,out,cols=4):
    data=[]
    for s in sites:
        c=Cv(s['k']); s['f'](c); data.append(dict(id=s['id'],ops=c.out()))
    html='''<html><body style="margin:0;background:#222"><div id=w style="display:flex;flex-wrap:wrap"></div><script>
const D=%s;
function run(cv,ops){const g=cv.getContext('2d');const sky=g.createLinearGradient(0,0,0,440);sky.addColorStop(0,'#8fb4d9');sky.addColorStop(1,'#dce8f2');g.fillStyle=sky;g.fillRect(0,0,360,480);
g.fillStyle='#cdd5dc';g.fillRect(0,300,360,140);g.fillStyle='#8a8f94';g.fillRect(0,440,360,40);
let p=new Path2D();let fs='#fff',ss='#fff',lw=1;
for(const o of ops){const c=o[0];const a=o.slice(1);
if(c=='save')g.save();else if(c=='restore')g.restore();else if(c=='pv'){}
else if(c=='set'){if(a[0]=='fillStyle')fs=a[1];else if(a[0]=='strokeStyle')ss=a[1];else if(a[0]=='lineWidth')lw=a[1];else if(a[0]=='lineCap')g.lineCap=a[1];}
else if(c=='beginPath')p=new Path2D();else if(c=='closePath')p.closePath();else if(c=='moveTo')p.moveTo(a[0],a[1]);else if(c=='lineTo')p.lineTo(a[0],a[1]);
else if(c=='quadraticCurveTo')p.quadraticCurveTo(a[0],a[1],a[2],a[3]);
else if(c=='ellipse'){p.ellipse(a[0],a[1],a[2],a[3],a[4],a[5],a[6])}
else if(c=='fillRect'){g.fillStyle=fs;g.fillRect(a[0],a[1],a[2],a[3])}
else if(c=='fill'){g.fillStyle=fs;g.fill(p)}else if(c=='stroke'){g.strokeStyle=ss;g.lineWidth=lw;g.stroke(p)}}}
for(const d of D){const w=document.createElement('div');w.style.cssText='width:360px;margin:4px;color:#fff;font:11px sans-serif';w.innerHTML=d.id;const cv=document.createElement('canvas');cv.width=360;cv.height=480;w.appendChild(cv);document.getElementById('w').appendChild(w);run(cv,d.ops);}
</script></body></html>'''%json.dumps(data)
    with open(out+".html","w",encoding="utf-8") as f: f.write(html)
