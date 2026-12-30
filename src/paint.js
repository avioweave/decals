// WebGLRenderer enhancement for MeshStandardMaterial, including BatchedMesh and line runs.
import { ShaderChunk } from 'three';

export const PAINT_AGE = Object.freeze({ new: 0, light: .22, medium: .52, heavy: .84 });
const unit = n => Math.max(0, Math.min(1, n));
export function ageValue(v) {
  const n = PAINT_AGE[v] ?? v;
  if (!Number.isFinite(n)) throw new RangeError('Expected paint age name or numeric wear');
  return unit(n);
}

// Camera-relative reconstruction includes instance and batch transforms. No repeated
// local UV damage on identical arrows. All layers share chips so a hole reveals asphalt.
const mask = `
varying vec4 avB;
uniform sampler2D avEdges;
uniform vec4 avTracks[8];
uniform vec2 avWeights[8];
uniform float avWear, avReturn, avSeed;
float avHash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
  p3 += dot(p3,p3.yzx+33.33);
  return fract((p3.x+p3.y)*p3.z);
}
float avNoise(vec2 p) {
  vec2 q=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(avHash(q),avHash(q+vec2(1.,0.)),f.x),
             mix(avHash(q+vec2(0.,1.)),avHash(q+1.),f.x),f.y);
}
`;
const chips = `
vec2 avWorld=(cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz).xz;
vec2 avGround=avWorld+vec2(7.,13.)*avSeed;
float avFoot=max(length(dFdx(avGround)),length(dFdy(avGround)));
float avDist=avB.z>0. ? min(avB.z-abs(avB.x),min(avB.y,avB.w-avB.y)) : .12*texture2D(avEdges,avB.xy).r;
float avUse=0.;
for(int lane=0;lane<8;lane++){
  vec2 seg=avTracks[lane].zw-avTracks[lane].xy;
  vec2 offset=avWorld-avTracks[lane].xy;
  float t=clamp(dot(offset,seg)/max(.000001,dot(seg,seg)),0.,1.);
  float d=length(offset-t*seg);
  avUse=max(avUse,avWeights[lane].y*(1.-smoothstep(.06,1.,d/max(.001,avWeights[lane].x))));
}
float avAge=clamp(avWear*(1.+avUse*.93),0.,1.);
float avGrit=mix(avNoise(avGround*126.),.5,smoothstep(.005,.025,avFoot));
float avPits=mix(avNoise(avGround*37.),.5,smoothstep(.021,.085,avFoot));
float avLarge=avNoise(avGround*3.);
float avField=.26*avLarge+.27*avNoise(avGround*10.)+.26*avPits+.21*avGrit;
// Irregular receding front plus thin branching fractures. Edges go first.
float avChip=avAge*(.18+.82*avAge)*(.003+.128*pow(1.-avField,2.)+.012*avGrit);
float avRim=1.-smoothstep(.0,.085,avDist);
float avFeather=.0015+min(.012,.35*avFoot);
float avCover=smoothstep(-avFeather,avFeather,avDist-avChip);
float avCrack=abs(avNoise(7.*avGround+avPits*.28)-.5);
avCover*=1.-(1.-smoothstep(0.,.012,avCrack))*smoothstep(.18,.63,avAge*.88+.16*avRim)
   *(1.-smoothstep(.004,.04,avFoot));
avCover*=smoothstep(-.044,.044,avField-.56*avAge*avAge);
avCover=mix(1.,avCover,smoothstep(0.,.12,avAge));
diffuseColor.a*=avCover;
diffuseColor.rgb*=(1.-avAge*(.18+.39*(1.-avField)))*(.87+.13*smoothstep(0.,.004,avDist-avChip));
`;

// Inject inside Three's native spot loop AFTER cone, distance, cookies and shadows.
// This is a tunable visual approximation, not a measured retroreflectance curve.
const retroGLSL = `
if (directLight.visible) {
  float alignEye = clamp(dot(geometryViewDir,directLight.direction),0.,1.);
  float incidence = max(0., dot(geometryNormal,directLight.direction));
  float lobe = exp(-235.*(1.-alignEye))+.12*exp(-29.*(1.-alignEye));
  reflectedLight.directDiffuse += diffuseColor.rgb * directLight.color * avReturn *
    (1.-avUse*avAge*.63) * lobe * smoothstep(.0,.055,incidence) * (.72+.56*avGrit);
}
`;
export function applyRoadPaint(material, {wear=0, wet=0, retro=1, seed=1, atlas, traffic=[]}={}) {
  const age=ageValue(wear);
  if (![wet, retro, seed].every(Number.isFinite)) throw new RangeError('Bad paint settings');
  if (traffic.length>8) throw new RangeError('Use up to eight wear strips per library');
  const tracks=new Float32Array(32), weights=new Float32Array(16);
  traffic.forEach(({from,to,width=.4,strength=1},i)=>{
    if (from?.length!==2 || to?.length!==2 || ![...from,...to,width,strength].every(Number.isFinite) || width<=0)
      throw new RangeError('Expected a world XZ segment and positive width');
    tracks.set([...from,...to],4*i);
    weights.set([width/2,unit(strength)],2*i);
  });
  const uniforms = {
    avEdges:{value:atlas}, avTracks:{value:tracks}, avWeights:{value:weights},
    avWear: {value:age}, avSeed:{value:seed%997},
    avReturn:{value:Math.max(0,retro)*(1-.78*age)*(1-.76*unit(wet))}
  };
  if (age>0) {
    // Depth testing keeps stacked colors in physical order from grazing views.
    material.alphaTest=.45;
    material.alphaToCoverage=true;
  }
  material.customProgramCacheKey=()=>'avioweave-beads-1';
  material.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,uniforms);
    shader.vertexShader='attribute vec4 avBoundary; varying vec4 avB;\n'+shader.vertexShader
      .replace('#include <begin_vertex>','#include <begin_vertex>\navB=avBoundary;');
    const lights=ShaderChunk.lights_fragment_begin;
    const start=lights.indexOf('getSpotLightInfo(');
    const at=lights.indexOf('RE_Direct(',start);
    if (start<0 || at<0 || at>lights.indexOf('unroll_loop_end',start))
      throw new Error('Unsupported Three.js spot-light shader layout');
    shader.fragmentShader=mask+shader.fragmentShader
      .replace('#include <alphatest_fragment>',chips+'\n#include <alphatest_fragment>')
      .replace('#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+.16*avAge+.08*(avGrit-.5),.08,1.);')
      .replace('#include <lights_fragment_begin>',lights.slice(0,at)+retroGLSL+lights.slice(at));
  };
  return material;
}
