// Export the actual catalog polygons, including the embedded FHWA outlines.
export function decalSVG(catalog,item,{bearing=0,palette={},layers=null,diameter=null}={}){
  if(typeof item==='string')item=catalog.byId.get(item);
  if(!item)throw new RangeError('Unknown decal');
  if(!Number.isFinite(bearing))throw new RangeError('Expected degrees');
  const [w,h]=item.size_m, theta=bearing*Math.PI/180;
  const scale=diameter==null?1:diameter/Math.max(w,h);
  if(!Number.isFinite(scale)||scale<=0)throw new RangeError('Invalid scale');
  const W=Math.abs(w*Math.cos(theta))+Math.abs(h*Math.sin(theta))+.002;
  const H=Math.abs(w*Math.sin(theta))+Math.abs(h*Math.cos(theta))+.002;
  const px=1536/Math.max(W,H);
  const paths=item.layers.map(({color,path},i)=>{
    if(layers&&!layers.includes(i))return '';
    const fill=palette[color]??('#'+catalog.colors[color].srgb.map(c=>c.toString(16).padStart(2,'0')).join(''));
    if(!/^#[a-f0-9]{6}$/i.test(fill)||!/^[MLZ0-9e .+-]+$/.test(path))throw new Error('Invalid SVG attributes');
    return '  <path fill="'+fill+'" d="'+path+'"/>';
  }).join('\n');
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+[-W/2,-H/2,W,H].join(' ')+
    '" width="'+Math.round(W*px)+'" height="'+Math.round(H*px)+'" data-width-m="'+(scale*W).toFixed(5)+'" data-height-m="'+(scale*H).toFixed(5)+'">\n'+
    '<g fill-rule="evenodd" transform="rotate('+bearing+') scale(1 -1)">\n'+paths+'\n</g>\n</svg>\n';
}
