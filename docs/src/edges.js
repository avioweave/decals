// Narrow-band distance to the *polygon perimeter*, including counters. No
// triangulation diagonals. Each library stores only the layers it draws.
import * as THREE from 'three';
import { parsePath } from './catalog.js';

export class EdgeAtlas {
  constructor(catalog) {
    const count = catalog.items.reduce((n,item)=>n+item.layers.length,0);
    this.cols=Math.ceil(Math.sqrt(count));
    this.size=this.cols*160;
    this.slots=new Map();
    this.data=new Uint8Array(this.size*this.size).fill(255);
    this.texture=new THREE.DataTexture(this.data,this.size,this.size,THREE.RedFormat);
    this.texture.minFilter=this.texture.magFilter=THREE.LinearFilter;
    this.texture.needsUpdate=true;
  }
  slot(layer, rings) {
    if(this.slots.has(layer)) return this.slots.get(layer);
    const i=this.slots.size;
    if(i>=this.cols*this.cols) throw new Error('Build the paint library after registering catalog entries');
    const left=160*(i%this.cols)+2, top=160*Math.floor(i/this.cols)+2;
    const pts=rings.flat(), xs=pts.map(p=>p[0]), ys=pts.map(p=>p[1]);
    const x0=Math.min(...xs), y0=Math.min(...ys);
    const dx=Math.max(.0001,(Math.max(...xs)-x0)/155),dy=Math.max(.0001,(Math.max(...ys)-y0)/155);
    const uv=(x,y)=>[(left+.5+(x-x0)/dx)/this.size,(top+.5+(y-y0)/dy)/this.size,0,0];
    for(const ring of rings) for(let j=0;j<ring.length;j++){
      const [x,y]=ring[j], [a,b]=ring[(j+1)%ring.length],u=a-x,v=b-y;
      const lo=Math.max(0,Math.floor((Math.min(x,a)-x0-.12)/dx));
      const hi=Math.min(155,Math.ceil((Math.max(x,a)-x0+.12)/dx));
      const end=Math.min(155,Math.ceil((Math.max(y,b)-y0+.12)/dy));
      for(let r=Math.max(0,Math.floor((Math.min(y,b)-y0-.12)/dy));r<=end;r++)
        for(let c=lo;c<=hi;c++){
          const X=x0+c*dx-x,Y=y0+r*dy-y;
          const t=THREE.MathUtils.clamp((X*u+Y*v)/(u*u+v*v||1),0,1);
          const k=(top+r)*this.size+left+c;
          const dist=Math.sqrt((X-u*t)**2+(Y-v*t)**2);
          this.data[k]=Math.min(this.data[k],Math.round(255*dist/.12));
        }
    }
    this.slots.set(layer,uv);
    this.texture.needsUpdate=true;
    return uv;
  }
}

// Keep the public flat layerGeometry API. The runtime adds a top and a wall
// per boundary segment. Side normals point out of CCW exteriors and into holes.
export function paintGeometry(base,layer,atlas,height){
  const rings=parsePath(layer.path),coord=atlas.slot(layer,rings);
  const pos=base.attributes.position, p=[], n=[], uv=[],edge=[],idx=Array.from(base.index.array);
  function vertex(x,y,h,normal){
    p.push(x,h,-y);n.push(...normal);uv.push(x/4,y/4);edge.push(...coord(x,y));
  }
  for(let i=0;i<pos.count;i++)vertex(pos.getX(i),-pos.getZ(i),height,[0,1,0]);
  if(height>0)for(const ring of rings)for(let i=0;i<ring.length;i++){
    const [x,y]=ring[i],[a,b]=ring[(i+1)%ring.length],length=Math.hypot(a-x,b-y);
    if(length<1e-6)continue;
    const j=p.length/3,normal=[(b-y)/length,0,(a-x)/length];
    for(const h of [0,height]){vertex(x,y,h,normal);vertex(a,b,h,normal);}
    idx.push(j,j+1,j+2,j+2,j+1,j+3);
  }
  return new THREE.BufferGeometry().setIndex(idx)
    .setAttribute('position',new THREE.Float32BufferAttribute(p,3))
    .setAttribute('normal',new THREE.Float32BufferAttribute(n,3))
    .setAttribute('uv',new THREE.Float32BufferAttribute(uv,2))
    .setAttribute('avBoundary',new THREE.Float32BufferAttribute(edge,4));
}
