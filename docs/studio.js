import * as T from 'three';
import {fetchCatalog,createDecalLayer,decalSVG,asphaltTexture,createRubberLayer,
  RUNWAY_PROFILES,RUBBER_TYPES,rubberMask} from './src/index.js';
const $=s=>document.getElementById(s),v=s=>+$(s).value,on=s=>$(s).checked;
const cat=await fetchCatalog('./catalog/catalog.json');
const stage=$('stage'),scene=new T.Scene(),renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
stage.prepend(renderer.domElement);
const hemi=new T.HemisphereLight(0xeef6ff,0xb8b2a3),sun=new T.DirectionalLight(0xfff4e2);
scene.add(hemi,sun);
const lamps=[-1,1].map(side=>{
  const lamp=new T.SpotLight(0xfff5dc,0,100,.27,.7,2);
  lamp.position.set(side*.65,.69,10);scene.add(lamp,lamp.target);return lamp;
});
const asphalt=asphaltTexture(512);asphalt.repeat.set(200,200);
const ground=new T.Mesh(new T.PlaneGeometry(1200,1200).rotateX(-Math.PI/2),
  new T.MeshStandardMaterial({map:asphalt,roughness:.92}));
scene.add(ground);
let layer,mode='paint',active,selected,options,preview,name,raf;
for(const group of ['marking','parking','airport','utility']){
  const opt=document.createElement('optgroup'); opt.label=group.toUpperCase();
  for(const item of cat.items.filter(s=>s.category===group&&!s.tags.includes('alias')&&s.id!=='lane-restriction-arrow-only-combo').sort((a,b)=>a.id.localeCompare(b.id)))
    opt.append(new Option(item.id,item.id));
  $('shape').append(opt);
}
$('shape').value='route-shield-495';
for(const k of RUBBER_TYPES)$('kind').add(new Option(k,k));
$('profile').value='regional';
const names={mutcd_white:'White',shield_red:'Red',mutcd_blue:'Blue',faa_yellow:'Airfield yellow'};
function controls(){
  selected=cat.byId.get($('shape').value);
  $('traffic').checked=selected.category!=='airport';
  $('layers').replaceChildren();
  selected.layers.forEach((l,i)=>{
    const label=document.createElement('label');
    const hex='#'+cat.colors[l.color].srgb.map(c=>c.toString(16).padStart(2,'0')).join('');
    label.innerHTML='<input type=checkbox checked id="show'+i+'"><span>Layer '+(i+1)+' · '+(names[l.color]||l.color)+'</span><input aria-label="Layer color" type=color id="color'+i+'" value="'+hex+'">';
    $('layers').append(label);
  });
  $('thick').value=cat.materials[selected.material].thickness_mm??1.2;
  $('options').textContent='';
  for(const [key,title] of [['rose-','Compass'],['helipad-','Helipad'],['route-shield-','Shield']]){
    const b=document.createElement('button');b.textContent=title;
    b.onclick=()=>{$('shape').value=key==='rose-'?'rose-faceted-16':key==='helipad-'?'helipad-hospital':'route-shield-495';controls();schedule();};
    $('options').append(b);
  }
}
function profile(){
  const p=RUNWAY_PROFILES[$('profile').value],air=$('kind').value==='touchdown';
  $('runway').hidden=!air;$('passesN').value=air?p.count:1;$('len').value=p.length;
}
function switchTo(m){
  mode=m;
  for(const s of ['paint','rubber'])$(s).classList.toggle('sel',s===m);
  $('tires').hidden=m==='paint';$('panel').hidden=m==='rubber';
  $('save').textContent=m==='paint'?'Save clean SVG':'Save transparent rubber PNG';
  $('note').textContent=m==='paint'?'Clean SVG with the selected layers, colors, bearing and scale. Wear is a runtime effect.':'PNG covers the entire selected surface. Its bottom edge is the near threshold.';
  schedule();
}
const fmt=x=>x.toFixed(2);
function draw(){
  raf=null;
  if(layer){
    scene.remove(layer);
    if(layer.isGroup){layer.children.forEach(b=>b.dispose());layer.userData.materials.dispose();}
    else layer.dispose();
  }
  const W=stage.clientWidth,H=stage.clientHeight,aspect=W/H,seed=v('seed')||0;
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.setSize(W,H,false);
  const rubber=mode==='rubber',night=!rubber&&$('view').selectedIndex===2,wet=!rubber&&on('wet');
  let width,height;
  if(!rubber){
    const sc=v('scale')/100,deg=v('bearing'),age=v('wear')/100;
    const colors={...cat.colors},palette={};
    const layers=[];
    selected.layers.forEach((l,i)=>{
      if(!on('show'+i))return;
      const c='tint'+i,hex=$('color'+i).value;
      colors[c]={srgb:hex.slice(1).match(/../g).map(x=>parseInt(x,16))};
      palette[c]=hex;layers.push({...l,color:c});
    });
    active={...selected,layers};
    const lib={...cat,colors,items:[active],byId:new Map([[active.id,active]])};
    const traffic=on('traffic')?[-.76,.76].map(x=>({from:[x+v('lane')/100,-60],to:[x+v('lane')/100,60],width:.52})):[];
    layer=createDecalLayer(lib,[{catalog_id:active.id,x:0,z:0,rotation_deg:deg,scale:sc}],
      {thicknessMM:v('thick'),materialOptions:{wear:age,retro:on('beads')?1:0,wet:+wet,seed,traffic}});
    const [w,h]=active.size_m,a=Math.abs(Math.cos(deg*Math.PI/180)),b=Math.abs(Math.sin(deg*Math.PI/180));
    width=(w*a+h*b)*sc;height=(w*b+h*a)*sc;
    preview=decalSVG(lib,active,{palette,bearing:deg,diameter:Math.max(w,h)*sc});
    name=active.id;
    $('amount').value=v('wear')+'%';$('mm').value=v('thick')+' mm';
    $('offset').value=fmt(v('lane')/100)+' m';$('degrees').value=deg+'°';$('factor').value=fmt(sc)+'×';
  }else{
    const type=$('kind').value,profile=$('profile').value,p=RUNWAY_PROFILES[profile],air=type==='touchdown';
    name=air?profile+'-touchdown':type;
    options={type,profile,count:v('passesN'),condition:$('condition').value,seed};
    $('passes').value=options.count;
    const opt={...options};
    if(air){
      opt.length=options.length=Math.max(100,Math.min(8000,v('len')||p.length));
      opt.reverse=options.reverse=on('reverse');
      if(on('crop')){
        const aim=Math.min(310,opt.length*.153);
        opt.extent=Math.min(opt.length,aim*.96+p.trail*.85);
        opt.start=Math.max(0,Math.min(opt.length-opt.extent,aim*.3));
        if(opt.reverse)opt.start=opt.length-opt.extent-opt.start;
      }
    }
    layer=createRubberLayer(opt);
    width=layer.geometry.parameters.width;height=layer.geometry.parameters.height;
    layer.position.z=0;
    if(air){layer.scale.x=Math.max(1,height*.74/width);width*=layer.scale.x;}
  }
  scene.add(layer);
  hemi.intensity=night?.085:1.28;sun.intensity=night?0:2.06;sun.position.set(-4,6,4);
  ground.material.roughness=wet?.28:.91;ground.material.color.setScalar(wet?.54:1);
  const span=Math.max(height,width/aspect,.42)*1.19;
  const low=!rubber&&$('view').selectedIndex===1;
  let camera;
  if(night||low){
    const d=night?Math.max(7,height*.56+width*1.65/aspect):span*1.35;
    camera=new T.PerspectiveCamera(night?32:44,aspect,.01,500);
    camera.position.set(low?d*.29:0,night?1.22:d*.55,d);
    if(low)sun.position.set(-4,1,3);
  }else{
    camera=new T.OrthographicCamera(-span*aspect/2,span*aspect/2,span/2,-span/2,.01,200);
    camera.position.set(0,80,0);camera.up.set(0,0,-1);
  }
  for(const lamp of lamps){
    lamp.intensity=night?1.04*camera.position.z**2:0;
    lamp.position.z=camera.position.z-.63;
  }
  camera.lookAt(0,0,0);
  renderer.render(scene,camera);
  $('readout').textContent=name+'  ·  '+(rubber&&options.type==='touchdown'?
    options.length+' m runway · width exaggerated for inspection':fmt(width)+' × '+fmt(height)+' m');
}
function schedule(){if(!raf)raf=requestAnimationFrame(draw);}
function save(blob,suffix){
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name+suffix;a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),3000);
}
$('save').onclick=()=>{
  if(mode==='paint'){save(new Blob([preview],{type:'image/svg+xml'}),'.svg');return;}
  const {w,h,data}=rubberMask({...options,pixels:1024,rows:4096});
  const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
  const ctx=canvas.getContext('2d'),img=ctx.createImageData(w,h);
  for(let i=0;i<data.length;i++){const j=4*((h-1-Math.floor(i/w))*w+i%w);
    img.data[j]=23;img.data[j+1]=22;img.data[j+2]=21;img.data[j+3]=data[i];}
  ctx.putImageData(img,0,0);canvas.toBlob(b=>save(b,'.png'));
};
$('snapshot').onclick=()=>renderer.domElement.toBlob(b=>save(b,'-preview.png'));
$('paint').onclick=()=>switchTo('paint');$('rubber').onclick=()=>switchTo('rubber');
$('shuffle').onclick=()=>{$('seed').value=Math.floor(Math.random()*99000);schedule();};
$('ages').onclick=e=>{if(e.target.dataset.age){$('wear').value=e.target.dataset.age;schedule();}};
document.querySelector('aside').oninput=e=>{
  if(e.target.id==='shape')controls();
  if(['kind','profile'].includes(e.target.id))profile();
  schedule();
};
controls();profile();new ResizeObserver(schedule).observe(stage);schedule();
