import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {decalSVG} from '../src/svg.js';
import {loadCatalog} from '../src/catalog.js';
const catalog=loadCatalog(JSON.parse(readFileSync(new URL('../catalog/catalog.json',import.meta.url))));
let n=0;
for(const item of catalog.items){
  if(item.tags.includes('documentation')||item.tags.includes('alias')||item.id==='lane-restriction-arrow-only-combo')continue;
  const folder=new URL('../svg/'+item.category+'/',import.meta.url);
  mkdirSync(folder,{recursive:true});
  const file=new URL(item.id+'.svg',folder);
  const content=decalSVG(catalog,item);
  if(process.argv.includes('--check')){
    if(readFileSync(file,'utf8')!==content)throw new Error('Stale '+file);
  }else writeFileSync(file,content);
  n++;
}
console.log(n+' SVGs');
