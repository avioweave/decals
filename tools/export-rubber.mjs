// Generate black rubber RGBA decals directly from the simulation. Node 22+.
import { deflateSync, crc32 } from 'node:zlib';
import { mkdirSync, writeFileSync } from 'node:fs';
import { rubberMask, RUNWAY_PROFILES, RUBBER_TYPES } from '../src/rubber.js';

const dir = process.argv[2] || 'out/rubber';
mkdirSync(dir,{recursive:true});
const u32 = n => { const b=Buffer.alloc(4); b.writeUInt32BE(n); return b; };
function chunk(name,data) {
  const body=Buffer.concat([Buffer.from(name), data]);
  return Buffer.concat([u32(data.length),body,u32(crc32(body))]);
}
const manifest = {};
function exportMask(name,opts){
  const {data,w,h,width,length,start}=rubberMask(opts);
  const raw=Buffer.alloc(h*(1+4*w));
  for(let r=0;r<h;r++)for(let c=0;c<w;c++){
    const i=r*(1+4*w)+1+c*4;
    raw[i]=23;raw[i+1]=22;raw[i+2]=21;raw[i+3]=data[(h-r-1)*w+c];
  }
  const file=name+'.png';
  writeFileSync(dir+'/'+file,Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
    chunk('IHDR',Buffer.concat([u32(w),u32(h),Buffer.from([8,6,0,0,0])])),
    chunk('IDAT',deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]));
  manifest[file]={width_m:width,length_m:length,near_edge_m:start,forward:'bottom to top',opts};
}
for(const [profile,p] of Object.entries(RUNWAY_PROFILES)){
  for(const condition of ['light','used','builtUp']){
    exportMask(profile+'-'+condition,{profile,condition,pixels:768,rows:4096});
  }
  exportMask(profile+'-single',{profile,aim:5,count:1,width:p.span*2,extent:p.trail*1.55+6,pixels:512,rows:2048});
}
for(const type of RUBBER_TYPES.slice(1)){
  for(const count of [1,4])exportMask(type+'-'+count,{type,count,pixels:1024,rows:2048});
}
writeFileSync(dir+'/manifest.json',JSON.stringify(manifest,null,2)+'\n');
