import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {loadCatalog, createLineRuns, createDecalLayer, rubberMask, tirePlan, decalSVG,
  createRubberLayer, parsePath, MaterialLibrary} from '../src/index.js';
const cat=loadCatalog(JSON.parse(fs.readFileSync(new URL('../catalog/catalog.json',import.meta.url))));
test('HOV offset measured normal to every side',()=>{
  const [out,inside]=parsePath(cat.byId.get('hov-diamond').layers[0].path);
  for (const [x,y] of inside){
    const d=out.map(([a,b],i)=>{
      const [c,e]=out[(i+1)%out.length];
      return Math.abs((c-a)*(y-b)-(e-b)*(x-a))/Math.hypot(c-a,e-b);
    });
    assert.ok(Math.abs(Math.min(...d)-.1524)<.001);
  }
});
test('shield legend is optional and stripe matches physical outline',()=>{
  for(const id of ['route-shield-66','route-shield-495']){
    const plain=cat.byId.get(id),legend=cat.byId.get(id+'-legend');
    assert.ok(plain.layers[2].area_m2 < legend.layers[2].area_m2);
    const [blue,red]=plain.layers.map(l=>parsePath(l.path).flat());
    const divider=Math.min(...red.map(p=>p[1]))-Math.max(...blue.map(p=>p[1]));
    const rim=plain.size_m[0]/2-Math.max(...blue.map(p=>p[0]));
    assert.ok(Math.abs(divider-rim)<.002);
    assert.ok(blue.length>30);
    assert.match(decalSVG(cat,id),/fill-rule="evenodd"/);
  }
});
test('thermoplastic is raised, flat override works, and dashed ends have edge coordinates',()=>{
  for(const target of [0,3]){
    const g=createDecalLayer(cat,[{catalog_id:'hov-diamond'}],{thicknessMM:target});
    const b=g.children[0], a=b.geometry.attributes;
    assert.ok(a.avBoundary);
    assert.ok(Math.abs(Math.max(...Array.from(a.position.array).filter((_,i)=>i%3===1))-target/1000)<1e-5);
    b.dispose();g.userData.materials.dispose();
  }
  const l=createLineRuns(cat,[{style:'lane-dashed-white',points:[[0,0],[0,-30]]}]);
  const a=l.children[0].geometry.attributes;
  assert.equal(a.avBoundary.count,a.position.count);
  assert.ok(a.avBoundary.getW(0)>3);
});
test('new, light and heavy paint compile spot response at the native light loop',()=>{
  for(const wear of ['new','light','heavy']){
    const lib=new MaterialLibrary(cat,{wear,traffic:[{from:[1,-2],to:[1,4]}]});
    const sh={vertexShader:'#include <begin_vertex>',fragmentShader:'#include <alphatest_fragment>\n#include <lights_fragment_begin>',uniforms:{}};
    lib.get('paint','mutcd_white').onBeforeCompile(sh);
    assert.match(sh.fragmentShader,/float alignEye/);
    assert.match(sh.fragmentShader,/avChip/);
    assert.equal(sh.uniforms.avTracks.value[2],1);
    lib.dispose();
  }
});
test('touchdowns have paired tires, early arrivals, a heavy initial strike and a fading runout',()=>{
  const p=tirePlan({profile:'regional',seed:3});
  assert.ok(p.tracks.some(t=>t.path[0][1]<p.length*.1));
  assert.equal(p.tracks.length,108);
  for (const {path} of p.tracks) {
    assert.ok(path[0][2]>path[20][2]*3);
    assert.equal(path.at(-1)[2],0);
  }
  const o={type:'touchdown',profile:'heavy',count:16,pixels:96,rows:512};
  const mask=rubberMask(o).data;
  assert.deepEqual(mask,rubberMask(o).data);
  const sum=a=>a.reduce((x,y)=>x+y,0);
  assert.ok(sum(mask)>sum(rubberMask({...o,condition:'clean'}).data));
  assert.equal(sum(rubberMask({...o,count:0}).data),0);
  const obj=createRubberLayer({type:'donut',pixels:64,rows:64});
  assert.ok(sum(obj.material.alphaMap.image.data)>0);
  obj.dispose();
});
