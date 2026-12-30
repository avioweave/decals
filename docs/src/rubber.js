// Deterministic rubber deposition in meters. Coordinates go right and forward
// from the near threshold. The CPU output works without a canvas or WebGL.
import * as THREE from 'three';

export const RUNWAY_PROFILES = Object.freeze({
  grassRoots: { length:650, width:18, count:14, span:2.05, tire:.14, trail:21, density:.26, wheels:1 },
  regional:   { length:1350,width:30, count:54, span:3.45, tire:.22, trail:69, density:.35, wheels:1 },
  jet:        { length:2450,width:45, count:96, span:5.9, tire:.32, trail:177,density:.41, wheels:2 },
  heavy:      { length:3550,width:60, count:154,span:10.6,tire:.41, trail:265,density:.46, wheels:2 }
});
export const RUBBER_TYPES=['touchdown','brake','scuff','burnout','donut','drift','pivot'];
const limit=(v,a,b)=>Math.max(a,Math.min(b,v));
function random(seed){
  let n=seed|0;
  return ()=>{n=Math.imul(1664525,n)+1013904223|0;return (n>>>0)/4294967296;};
}
function check(v,a,b){if(!Number.isFinite(v)||v<a||v>b)throw new RangeError('Expected '+a+' to '+b);return v;}

/** Returns individual tire traces. Paths use [across, down, pressure] in meters. */
export function tirePlan(options={}){
  const {type='touchdown',profile='regional',seed=47,condition='used',reverse=false}=options;
  const p=RUNWAY_PROFILES[profile], air=type==='touchdown';
  const retention={clean:.16,light:.45,used:1,builtUp:1.55}[condition];
  if(!RUBBER_TYPES.includes(type)||!p||typeof retention!=='number')throw new RangeError('Unknown tire preset');
  const rand=random(seed), normal=()=>rand()+rand()+rand()+rand()-2;
  const length=check(options.length??(air?p.length:({brake:28,burnout:16,scuff:6,pivot:6}[type]??14)),1,8000);
  const width=check(options.width??(air?p.width:({brake:5,burnout:5,scuff:6,pivot:6}[type]??14)),1,150);
  const count=check(options.count??(air?p.count:1),0,800);
  const tracks=[];
  function stroke(points,tire,density){
    const path=points.map(([x,y,a])=>[reverse?-x:x,reverse?length-y:y,limit(a*retention*density,0,.98)]);
    tracks.push({path,tire});
  }
  for(let i=0;i<count;i++){
    if(air){
      const aim=limit(options.aim??Math.min(310,length*.153),0,length);
      const early=i%11===0;
      const start=limit(aim*(1+(early?-.5+.21*normal():.23*normal())),0,length);
      const x0=normal()*Math.min(width*.105,2.3),yaw=normal()*.009;
      const trail=Math.min(length-start,p.trail*(.57+rand()*.93));
      const span=p.span*(.79+.37*rand());
      const load=p.density*(.64+.6*rand());
      for(const side of [-1,1]){
        const lag=rand()*trail*.042;
        for(let axle=0;axle<p.wheels;axle++){
          const x=x0+side*(span/2+axle*p.tire*1.49);
          const path=[];
          for(let j=0;j<=50;j++){
            const t=j/50, s=t*trail;
            const pressure=(.8+.2*rand())*(.54*Math.exp(-14*t)+.46*Math.exp(-2.8*t))*(1-t*t);
            path.push([x+yaw*s+.03*Math.sin(s*.064),start+lag+s,pressure]);
          }
          stroke(path,p.tire,load);
        }
      }
    }else{
      const offset=(rand()-.5)*.55;
      for(const side of type==='scuff'||type==='pivot'?[1]:[-1,1]){
        const path=[];
        for(let j=0;j<=110;j++){
          const t=j/110;
          let x=side*.76+offset, y=length*(.06+.88*t), a=.8;
          if(type==='donut'||type==='pivot'||type==='scuff'){
            const angle=t*({donut:7.4,pivot:2.6,scuff:1.19}[type])+i*.53-.6;
            const r=Math.min(width,length)*.286+(type==='donut'?side*.73:0);
            x=offset+r*Math.sin(angle)+.14*t;y=length/2+r*Math.cos(angle);
            a=.78*Math.sin(Math.PI*t)**.45;
          }else if(type==='drift'){
            x+=width*.27*Math.sin(t*5.2-2);
            a=.9*Math.sin(Math.PI*t)**.4;
          }else if(type==='brake'){
            x+=t*t*.55;a=Math.sqrt(t)*(.78+.18*Math.sin(121*t))*(1-t**19);
          }else{
            x+=.14*Math.sin(5*t);a=(.47+.5*Math.exp(-4*t))*(1-t**3);
          }
          path.push([x,y,a*(.81+.19*rand())]);
        }
        stroke(path,type==='scuff'?.32:.24,1);
      }
    }
  }
  return {width,length,tracks,type,reverse};
}

/** Rasterize a whole field or a cropped meter window. Max within one tire,
 * optical accumulation between tires. Extra tread grooves at close range. */
export function rubberMask(options={}){
  const plan=tirePlan(options), rng=random((options.seed??47)+37);
  const start=check(options.start??0,0,plan.length);
  const length=check(options.extent??(plan.length-start),.01,plan.length-start);
  const w=check(options.pixels??512,16,4096),h=check(options.rows??(plan.type==='touchdown'?2048:1024),16,4096);
  if(!Number.isInteger(w)||!Number.isInteger(h))throw new RangeError('Integer resolution required');
  const sx=w/plan.width,sy=h/length;
  const data=new Uint8Array(w*h), tireMask=new Uint8Array(w*h), touched=[];
  for(const {path,tire} of plan.tracks){
    const radius=tire*.5;
    for(let j=1;j<path.length;j++){
      const [x,y,p]=path[j-1], [a,b,q]=path[j],u=a-x,v=b-y;
      const aa=.53*(Math.abs(v)/sx+Math.abs(u)/sy)/(Math.hypot(u,v)||1);
      const margin=radius+aa;
      const left=Math.max(0,Math.floor((Math.min(x,a)-margin)*sx+w/2));
      const right=Math.min(w-1,Math.ceil((Math.max(x,a)+margin)*sx+w/2));
      const bottom=Math.max(0,Math.floor((Math.min(y,b)-margin-start)*sy));
      const top=Math.min(h-1,Math.ceil((Math.max(y,b)+margin-start)*sy));
      for(let r=bottom;r<=top;r++)for(let c=left;c<=right;c++){
        const X=(c+.5-w/2)/sx-x,Y=(r+.5)/sy+start-y;
        const t=limit((X*u+Y*v)/(u*u+v*v||1),0,1);
        const d=Math.sqrt((X-u*t)**2+(Y-v*t)**2);
        if(d>margin)continue;
        const coverage=limit((margin-d)/(2*aa||1),0,1);
        const groove=.86+.14*Math.cos(3*Math.PI*d/radius);
        const k=r*w+c,val=Math.round(255*(p+(q-p)*t)*coverage*groove*(.73+.27*rng()));
        if(val>tireMask[k]){if(!tireMask[k])touched.push(k);tireMask[k]=val;}
      }
    }
    for(const k of touched){
      data[k]+=Math.round((255-data[k])*tireMask[k]/255);
      tireMask[k]=0;
    }
    touched.length=0;
  }
  return {data,w,h,width:plan.width,length,start};
}

/** Plane centered in X, near edge at z=-start, traveling toward -Z. */
export function createRubberLayer(opts={}){
  const {data,w,h,width,length,start}=rubberMask(opts);
  const texture=new THREE.DataTexture(data,w,h,THREE.RedFormat);
  texture.minFilter=THREE.LinearMipmapLinearFilter;texture.magFilter=THREE.LinearFilter;
  texture.generateMipmaps=true;texture.needsUpdate=true;
  // alphaMap reads green, so use a compact red texture through a swizzle.
  const mat=new THREE.MeshStandardMaterial({color:0x171615,roughness:opts.roughness??.78,
    opacity:opts.opacity??.85,alphaMap:texture,depthWrite:false,transparent:true,
    polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-5});
  mat.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <alphamap_fragment>',
    'diffuseColor.a *= texture2D(alphaMap,vAlphaMapUv).r;');};
  const mesh=new THREE.Mesh(new THREE.PlaneGeometry(width,length).rotateX(-Math.PI/2),mat);
  mesh.receiveShadow=true;mesh.position.set(0,opts.lift??.005,-start-length/2);
  mesh.renderOrder=2;
  mesh.dispose=()=>{texture.dispose();mat.dispose();mesh.geometry.dispose();};
  return mesh;
}
