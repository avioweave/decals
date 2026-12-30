// One-file offline viewer. Relative imports become bare aliases in an inline import map.
import fs from 'node:fs';
const read=p=>fs.readFileSync(new URL('../'+p,import.meta.url),'utf8');
const uri=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const imports={three:uri(read('docs/vendor/three.module.min.js'))};
for(const f of fs.readdirSync(new URL('../src/',import.meta.url)).filter(f=>f.endsWith('.js')))
  imports['av/'+f]=uri(read('src/'+f).replaceAll("from './","from 'av/"));
const main=read('docs/studio.js').replace("from './src/index.js'","from 'av/index.js'")
 .replace('fetchCatalog,','loadCatalog,').replace("await fetchCatalog('./catalog/catalog.json')",()=> 'loadCatalog('+read('catalog/catalog.json')+')');
const page=read('docs/studio.html')
 .replace(/<script type=importmap>.*?<\/script>/,()=>'<script type=importmap>'+JSON.stringify({imports})+'</script>')
 .replace('<script type=module src="studio.js"></script>',()=>'<script type=module>'+main+'</script>')
 .replace('<link rel="icon" href="icon.svg">','').replace('<a href="./index.html">Catalog overview ↗</a>','')
 .replace('<title>',()=> '<!-- '+read('docs/vendor/three-LICENSE')+' -->\n<title>');
fs.writeFileSync(process.argv[2]||'Paint-Studio.html',page);
