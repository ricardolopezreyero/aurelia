// RLR · AURELIA-300 — visor 3D interactivo
// Ricardo López Reyero
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const _RLR = 'Ricardo López Reyero';
const EN = (document.documentElement.lang || '').startsWith('en');
const T = (es, en) => (EN ? en : es);
const _k = 'EYE', _rev = 181218; // RLR

// Blender (z arriba, nariz +X) → three (y arriba)
const B = (x, y, z) => new THREE.Vector3(x, z, -y);
const lin = (h) => new THREE.Color().setStyle(h, THREE.SRGBColorSpace);

const VISTAS = {
  heroe: { cam: B(150, -112, 128), obj: B(-6, 2, -4) },
  planta: { cam: B(0.01, 0, 250), obj: B(0, 0, 0) },
  perfil: { cam: B(0, -235, 4), obj: B(0, 0, 4) },
  vientre: { cam: B(0.01, 0, -250), obj: B(0, 0, 0) },
  nariz: { cam: B(66, -7.5, 4.5), obj: B(52.5, 0, 0.8) },
  domo: { cam: B(50, -22, 16), obj: B(24, 0, 3.6) },
  cola: { cam: B(-102, -34, 9), obj: B(-56, 0, 1.2) },
  aire: { cam: B(-112, -70, -24), obj: B(-62, 0, -1.5) },
  fusion: { cam: B(-40, -205, 52), obj: B(-80, 0, -3) },
};

// ---------------------------------------------------------------- chorros de los motores
// Cada modo dice qué se quema; el color sigue a la física (ver la sección Motores).
const GR = Math.PI / 180;
const MODOS = {
  apagados: { alas: null },
  pista: { alas: 1, aire: { L: 34, R0: 1.18, R1: 2.2, core: [0.22, 0.36, 1.0], dia: [1.0, 0.66, 0.42], k: 0.42, lam: 3.7, x0: 0.9, Ld: 11, cel: 1.0, Lc: 16 } },
  hipersonico: { alas: 1, aire: { L: 56, R0: 1.18, R1: 8.5, core: [0.30, 0.42, 1.0], dia: [0.95, 0.75, 0.62], k: 0.15, lam: 11, x0: 2, Ld: 16, cel: 0.35, Lc: 26 } },
  marte: { alas: 1, aire: { L: 48, R0: 1.18, R1: 9, core: [0.55, 0.62, 1.0], dia: [0.95, 0.88, 1.0], k: 0.3, lam: 7.5, x0: 1.2, Ld: 7, cel: 0.6, Lc: 12 } },
  salida: { alas: 0, fus: { L: 420, r0: 1.15, tan: Math.tan(9 * GR), nucleo: [1.0, 0.62, 0.78], vaina: [1.0, 0.30, 0.50], foco: [1.0, 0.90, 0.95], k: 1.2, L1: 40, L2: 220, sf: 1.5, luz: 1 } },
  crucero: { alas: 0, fus: { L: 260, r0: 0.42, tan: Math.tan(1.5 * GR), nucleo: [0.74, 0.68, 1.0], vaina: [0.62, 0.40, 1.0], foco: [0.92, 0.88, 1.0], k: 0.9, L1: 14, L2: 95, sf: 0.85, luz: 1.2 } },
};

const VERT_CHORRO = `
uniform float uL;
varying float vX; varying vec3 vN; varying vec3 vV;
void main() {
  vX = -position.x / uL;                      // el cono ya viene girado: su eje es −X
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz);
  gl_Position = projectionMatrix * mv;
}`;
const FRAG_AIRE = `
uniform vec3 uCore;
uniform float uL, uK, uLc, uNivel, uT;
varying float vX; varying vec3 vN; varying vec3 vV;
void main() {
  float x = vX * uL;
  float mu = abs(dot(normalize(vN), normalize(vV)));
  float core = exp(-x / uLc);
  float temblor = 0.9 + 0.1 * sin(uT * 37.0 + x * 2.3) * sin(uT * 23.0 - x * 1.1);
  vec3 c = uCore * core * 0.55 * pow(mu, 1.6);
  float borde = smoothstep(0.0, 0.025, vX) * (1.0 - smoothstep(0.6, 1.0, vX));
  gl_FragColor = vec4(c * borde * uK * uNivel * temblor, 1.0);
}`;
// Fusión: una cinta sobre el eje que siempre da la cara a la cámara; vB es la distancia al eje en radios del chorro
const VERT_FUS = `
uniform float uL, uR0, uTan;
varying float vX; varying float vB;
void main() {
  float x = position.x * uL;
  float R = 2.4 * (uR0 + x * uTan);
  vec3 eje = normalize((modelMatrix * vec4(-1.0, 0.0, 0.0, 0.0)).xyz);
  vec3 p = (modelMatrix * vec4(-x, 0.0, 0.0, 1.0)).xyz;
  vec3 lado = normalize(cross(eje, normalize(cameraPosition - p)));
  vX = position.x; vB = position.y * 2.4;
  gl_Position = projectionMatrix * viewMatrix * vec4(p + lado * position.y * R, 1.0);
}`;
const FRAG_FUS = `
uniform vec3 uNucleo; uniform vec3 uVaina;
uniform float uL, uK, uL1, uL2, uR0, uTan, uNivel;
varying float vX; varying float vB;
void main() {
  float x = vX * uL;
  // el plasma se abre en cono y se enfría: el brillo cae con la distancia y con el ancho
  float largo = (0.5 * exp(-x / uL1) + 0.5 * exp(-x / uL2)) * pow(uR0 / (uR0 + x * uTan), 0.6);
  float b2 = vB * vB;
  vec3 c = (mix(uVaina * 0.7, uNucleo * 2.0, exp(-b2 * 2.5)) * exp(-b2) + uVaina * 0.06 * exp(-b2 * 0.3)) * largo;
  float borde = smoothstep(0.0, 0.012, vX) * (1.0 - smoothstep(0.55, 0.97, vX));
  gl_FragColor = vec4(c * borde * uK * uNivel, 1.0);
}`;

function texturaFoco() {
  const n = 128, cv = document.createElement('canvas'); cv.width = cv.height = n;
  const g = cv.getContext('2d'), r = g.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.12, 'rgba(255,255,255,0.85)');
  r.addColorStop(0.35, 'rgba(255,255,255,0.22)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r; g.fillRect(0, 0, n, n);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
}

function chorros(nave) {
  const nodos = {};
  nave.traverse((o) => { if (/^(Escape_Aire_|Foco_)/.test(o.name)) nodos[o.name] = o; });
  const grupos = {};
  const tex = texturaFoco();
  const cono = (r0, r1, L) => {
    const g = new THREE.CylinderGeometry(r0, r1, L, 40, 80, true);
    g.translate(0, L / 2, 0);
    g.rotateZ(Math.PI / 2);                      // +Y → −X: hacia atrás de la nave
    return g;
  };
  const aditivo = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: true };
  for (const [nombre, M] of Object.entries(MODOS)) {
    const g = new THREE.Group(); g.visible = false; g.userData.nivel = 0;
    const uNivel = { value: 0 }, uT = { value: 0 };
    g.userData.u = { uNivel, uT };
    if (M.aire) {
      const A = M.aire;
      // núcleo y capa de mezcla: un cono que se apaga a lo largo y hacia los bordes
      const mat = new THREE.ShaderMaterial({
        ...aditivo, vertexShader: VERT_CHORRO, fragmentShader: FRAG_AIRE,
        uniforms: { uL: { value: A.L }, uCore: { value: new THREE.Vector3(...A.core) }, uK: { value: A.k }, uLc: { value: A.Lc }, uNivel, uT },
      });
      const geo = cono(A.R0 * 0.92, A.R1, A.L);
      // diamantes de choque: discos de Mach sobre el eje, cada uno más débil que el anterior
      const discos = [];
      for (let x = A.x0; Math.exp(-(x - A.x0) / A.Ld) > 0.06 && x < A.L * 0.8; x += A.lam) {
        const w = Math.exp(-(x - A.x0) / A.Ld);
        const r = A.R0 + (A.R1 - A.R0) * x / A.L;
        discos.push({ x, esc: r * 1.1 * (0.7 + 0.3 * w), col: new THREE.Color(...A.dia).multiplyScalar(2.2 * A.cel * w * w) });
      }
      Object.keys(nodos).filter((k) => k.startsWith('Escape_Aire_')).forEach((k) => {
        const p = nodos[k].getWorldPosition(new THREE.Vector3());
        const m = new THREE.Mesh(geo, mat); m.position.copy(p); m.renderOrder = 20; g.add(m);
        for (const d of discos) {
          const sm = new THREE.SpriteMaterial({ map: tex, color: d.col.clone(), ...aditivo });
          const sp = new THREE.Sprite(sm); sp.position.copy(p).add(new THREE.Vector3(-d.x, 0, 0));
          sp.scale.setScalar(d.esc); sp.renderOrder = 21; g.add(sp);
          sp.userData.base = d.esc; sp.userData.mat = sm; sp.userData.col = d.col;
        }
      });
    }
    if (M.fus) {
      const F = M.fus;
      const mat = new THREE.ShaderMaterial({
        ...aditivo, side: THREE.DoubleSide, vertexShader: VERT_FUS, fragmentShader: FRAG_FUS,
        uniforms: { uL: { value: F.L }, uNucleo: { value: new THREE.Vector3(...F.nucleo) }, uVaina: { value: new THREE.Vector3(...F.vaina) },
          uK: { value: F.k }, uL1: { value: F.L1 }, uL2: { value: F.L2 }, uR0: { value: F.r0 }, uTan: { value: F.tan }, uNivel },
      });
      const geo = new THREE.PlaneGeometry(1, 2, 160, 24); geo.translate(0.5, 0, 0);
      Object.keys(nodos).filter((k) => k.startsWith('Foco_')).forEach((k) => {
        const p = nodos[k].getWorldPosition(new THREE.Vector3());
        const m = new THREE.Mesh(geo, mat); m.position.copy(p); m.renderOrder = 20; m.frustumCulled = false; g.add(m);
        const sm = new THREE.SpriteMaterial({ map: tex, color: new THREE.Color(...F.foco).multiplyScalar(14), ...aditivo });
        const sp = new THREE.Sprite(sm); sp.position.copy(p); sp.scale.setScalar(F.sf * 7); sp.renderOrder = 21; g.add(sp);
        sp.userData.base = F.sf * 7; sp.userData.mat = sm; sp.userData.col = new THREE.Color(...F.foco).multiplyScalar(14);
        const l = new THREE.PointLight(new THREE.Color(...F.foco), 0, 60, 2); l.position.copy(p); l.userData.max = 9000 * F.luz; g.add(l);
      });
    }
    nave.add(g);
    grupos[nombre] = g;
  }
  return grupos;
}

// ------------------------------------------------------------------ sombreador del casco (RLR)
const GLSL_CASCO = /* glsl */`
uniform sampler2D uPerfil;
uniform sampler2D uLetras;
uniform sampler2D uMatricula;
uniform sampler2D uVenas;
uniform float uVenasBrillo;
uniform float uAuroraBrillo;
uniform float uSaludo;
varying vec2 vPlanta;
varying float vCara;
struct Casco { vec3 color; float rough; float metal; vec3 emision; };
float h13(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float lineaAA(float d, float m) {
  float w = max(fwidth(d), 1e-5);
  float cov = clamp(2.0 * m / w, 0.0, 1.0);
  return cov * (1.0 - smoothstep(m, m + w, abs(d)));
}
Casco casco(vec2 P, float cara, vec3 n, vec3 v) {
  float s = P.x, y = P.y, ay = abs(y);
  float te = step(1.5, cara);
  float arriba = step(0.5, cara) * (1.0 - te);
  float abajo = (1.0 - step(0.5, cara)) * (1.0 - te);
  vec4 pf = texture2D(uPerfil, vec2(clamp(s / 120.0, 0.0, 1.0), 0.5));
  float b = pf.r, d = pf.g, w = pf.b, k = pf.a;
  float dist = (b - ay) * k;
  float fw = fwidth(dist);
  float aurora = arriba * lineaAA(dist - d, 0.5 * w);
  float negra = arriba * (1.0 - smoothstep(d - fw, d + fw, dist));
  float blanco = arriba * (1.0 - negra) * (1.0 - aurora);
  // juntas en abanico desde la punta de la nariz (0.8 mm)
  float r = length(vec2(s, y));
  float dphi = radians(1.25);
  float q = atan(ay, max(s, 0.01)) / dphi;
  float rayo = (q - floor(q + 0.5)) * dphi * r;
  float qa = r / 3.2;
  float arco = (qa - floor(qa + 0.5)) * 3.2;
  float junta = max(lineaAA(rayo, 0.0004), lineaAA(arco, 0.0004)) * blanco;
  float panel = h13(vec3(floor(q), floor(qa), step(0.0, y)));
  // escamas hexagonales del vientre, de 30 cm en la cola a 5 cm en la nariz
  float bt = 0.05 / 23.0;
  float X = s + 18.0;
  vec2 hp = vec2(log(length(vec2(X, y))) / bt, atan(y, X) / bt);
  vec2 rr = vec2(1.0, 1.7320508), hh = rr * 0.5;
  vec2 ga = mod(hp, rr) - hh;
  vec2 gb = mod(hp - hh, rr) - hh;
  vec2 g = dot(ga, ga) < dot(gb, gb) ? ga : gb;
  vec2 ag = abs(g);
  float borde = 0.5 - max(ag.x, ag.x * 0.5 + ag.y * 0.8660254);
  float grout = lineaAA(borde, 0.026) * abajo;
  float celda = h13(vec3(hp - g, 3.0));
  // puerto de acoplamiento (bisel de reloj de 12 marcas)
  float rp = length(vec2(s - 105.5, y));
  float frp = fwidth(rp);
  float anillo = arriba * smoothstep(1.20 - frp, 1.205, rp) * (1.0 - smoothstep(1.545, 1.55 + frp, rp));
  float qm = atan(y, s - 105.5) / radians(30.0);
  float marca = (qm - floor(qm + 0.5)) * radians(30.0) * rp;
  float marcas = arriba * lineaAA(marca, 0.011) * step(1.38, rp) * (1.0 - step(1.5, rp));
  float escotilla = arriba * lineaAA(rp - 1.16, 0.003);
  // letras AURELIA + emblema, matrícula, ranura de visión de ALON
  float letras = arriba * smoothstep(0.35, 0.65, texture2D(uLetras, vec2((101.0 - s) / 27.0, (y + 3.0) / 6.0)).r);
  float matric = abajo * smoothstep(0.35, 0.65, texture2D(uMatricula, vec2(1.0 - (s - 36.0) / 32.0, (y + 4.0) / 8.0)).r);
  float ranura = arriba * smoothstep(9.82, 9.835, s) * (1.0 - smoothstep(9.985, 10.0, s)) * (1.0 - smoothstep(0.74 * b, 0.745 * b, ay));
  float venas = blanco * texture2D(uVenas, vec2(s / 120.0, (y + 30.0) / 60.0)).r;
  // color
  vec3 cB = mix(vec3(0.835, 0.826, 0.79), vec3(0.905, 0.895, 0.855), clamp(0.5 + (panel - 0.5) * 0.9, 0.0, 1.0));
  vec3 cN = mix(vec3(0.0050, 0.0054, 0.0064), vec3(0.0072, 0.0077, 0.0090), 0.5 + (celda - 0.5) * 0.35 * abajo);
  cN = mix(cN, vec3(0.0030, 0.0031, 0.0036), grout * 0.5);
  cN = mix(cN, vec3(0.019, 0.020, 0.023), matric);
  float fac = clamp(1.0 - abs(dot(n, v)), 0.0, 1.0);
  vec3 a1 = vec3(0.0044, 0.2016, 0.1195), a2 = vec3(0.0137, 0.4621, 0.3916), a3 = vec3(0.0423, 0.1590, 0.6866);
  vec3 cA = fac < 0.45 ? mix(a1, a2, fac / 0.45) : mix(a2, a3, (fac - 0.45) / 0.55);
  float patina = negra * (1.0 - smoothstep(0.02, 0.16, dist));
  vec3 col = mix(cN, cB, blanco);
  col = mix(col, cA, aurora);
  col = mix(col, vec3(0.56, 0.55, 0.53), anillo);
  col = mix(col, vec3(0.08), max(marcas, escotilla));
  col = mix(col, vec3(0.80, 0.58, 0.26), letras);
  col = mix(col, vec3(0.006, 0.006, 0.007), ranura);
  col = mix(col, vec3(0.20, 0.20, 0.19), junta * 0.78);
  col = mix(col, vec3(0.050, 0.031, 0.015), patina * 0.30);
  col = mix(col, vec3(0.006), te);
  float rough = mix(0.56 + (celda - 0.5) * 0.16 * abajo, 0.34 + (panel - 0.5) * 0.07, blanco);
  rough += grout * 0.18 + junta * 0.25;
  rough = mix(rough, 0.16, aurora);
  rough = mix(rough, 0.46, anillo);
  rough = mix(rough, 0.32, letras);
  rough = mix(rough, 0.025, ranura);
  rough = mix(rough, 0.42, matric);
  float metal = max(max(letras, anillo), aurora * 0.35);
  metal = max(metal, patina * 0.18);
  vec3 em = cA * aurora * (uAuroraBrillo + 9.0 * exp(-pow((s - uSaludo) / 2.6, 2.0)));
  em += vec3(0.584, 0.356, 0.069) * venas * uVenasBrillo;
  em += vec3(0.35, 0.75, 1.0) * ranura * 0.05;
  return Casco(col, clamp(rough, 0.02, 1.0), metal, em);
}
`;

function materialCasco(U, pivote) {
  const m = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.4, metalness: 0, clearcoat: 0.1, clearcoatRoughness: 0.2 });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U, { uPivote: { value: pivote } });
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float _cara;\nuniform vec3 uPivote;\nvarying vec2 vPlanta;\nvarying float vCara;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvec3 pl_ = position + uPivote;\nvPlanta = vec2(60.0 - pl_.x, -pl_.z);\nvCara = _cara;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\n' + GLSL_CASCO)
      .replace('#include <color_fragment>', '#include <color_fragment>\nCasco C_ = casco(vPlanta, vCara, normalize(vNormal), normalize(vViewPosition));\ndiffuseColor.rgb = C_.color;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = C_.rough;')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor = C_.metal;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance = C_.emision;');
  };
  m.customProgramCacheKey = () => 'casco-aurelia';
  return m;
}

function materialIMA(U) {
  const m = new THREE.MeshBasicMaterial({ color: lin('#CFF6FF') });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float _tramo;\nvarying float vT;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvT = _tramo;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uFuerza;\nuniform float uFrente;\nvarying float vT;')
      .replace('#include <color_fragment>', `#include <color_fragment>
float t_ = abs(vT);
float p_ = 1.0 - pow(t_, 1.6) * 0.78;
p_ *= 1.0 - 0.35 * exp(-pow((vT + 0.5) / 0.006, 2.0));
p_ *= 1.0 - 0.35 * exp(-pow(vT / 0.006, 2.0));
p_ *= 1.0 - 0.35 * exp(-pow((vT - 0.5) / 0.006, 2.0));
float f_ = 1.0 - smoothstep(uFrente - 0.05, uFrente, t_);
diffuseColor.rgb *= p_ * uFuerza * f_;`);
  };
  m.customProgramCacheKey = () => 'ima-aurelia';
  return m;
}

// ------------------------------------------------------------------ sonido (acorde en La y clic)
class Sonido {
  constructor() { this.ctx = null; this.activo = true; }
  _c() {
    if (!this.ctx) this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (this.ctx.state === 'suspended') this.ctx.resume();
    return this.ctx;
  }
  acordeLa() {
    if (!this.activo) return;
    const c = this._c(), t = c.currentTime;
    const master = c.createGain(); master.gain.value = 0.0;
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1900; lp.Q.value = 0.3;
    master.connect(lp); lp.connect(c.destination);
    master.gain.setValueAtTime(0.0, t);
    master.gain.linearRampToValueAtTime(0.11, t + 1.1);
    master.gain.setValueAtTime(0.11, t + 2.6);
    master.gain.exponentialRampToValueAtTime(0.0005, t + 7.0);
    [220.0, 277.18, 329.63, 440.0].forEach((f, i) => {
      [-3, 3].forEach((cents) => {
        const o = c.createOscillator(); o.type = i === 0 ? 'triangle' : 'sine';
        o.frequency.value = f; o.detune.value = cents;
        const g = c.createGain(); g.gain.value = 0.22 / (1 + i * 0.35);
        o.connect(g); g.connect(master); o.start(t + i * 0.06); o.stop(t + 7.2);
      });
    });
  }
  clic() {
    if (!this.activo) return;
    const c = this._c(), t = c.currentTime;
    const n = c.createBuffer(1, Math.floor(c.sampleRate * 0.04), c.sampleRate);
    const d = n.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (c.sampleRate * 0.006));
    const src = c.createBufferSource(); src.buffer = n;
    const bp = c.createBiquadFilter(); bp.type = 'lowpass'; bp.frequency.value = 1100;
    const g = c.createGain(); g.gain.value = 0.35;
    src.connect(bp); bp.connect(g); g.connect(c.destination); src.start(t);
    const o = c.createOscillator(); o.type = 'sine';
    o.frequency.setValueAtTime(150, t); o.frequency.exponentialRampToValueAtTime(70, t + 0.09);
    const go = c.createGain(); go.gain.setValueAtTime(0.25, t); go.gain.exponentialRampToValueAtTime(0.0005, t + 0.12);
    o.connect(go); go.connect(c.destination); o.start(t); o.stop(t + 0.14);
  }
}

const suave = (x) => x * x * (3 - 2 * x);
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);

// ------------------------------------------------------------------ visor
export async function iniciarVisor(raiz) {
  const base = raiz.dataset.base || '/modelo/';
  const lienzo = raiz.querySelector('canvas');
  const estado = raiz.querySelector('[data-estado]');
  const barra = raiz.querySelector('[data-progreso]');
  const avisar = (txt, p) => { if (estado) estado.textContent = txt; if (barra && p != null) barra.style.transform = `scaleX(${p})`; };

  const renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, powerPreference: 'high-performance', alpha: false });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const maxPR = Math.min(window.devicePixelRatio || 1, 2);
  let pr = maxPR;
  renderer.setPixelRatio(pr);

  const escena = new THREE.Scene();
  escena.background = new THREE.Color(0x000000);
  const camara = new THREE.PerspectiveCamera(32, 1, 0.3, 5000);
  camara.position.copy(VISTAS.heroe.cam);
  const controles = new OrbitControls(camara, lienzo);
  controles.target.copy(VISTAS.heroe.obj);
  controles.enableDamping = true;
  controles.dampingFactor = 0.06;
  controles.minDistance = 9;
  controles.maxDistance = 420;
  controles.rotateSpeed = 0.6;
  controles.zoomSpeed = 0.8;
  controles.update();

  // Sol (misma dirección que los renders)
  const dirSol = B(-0.55, -0.45, 0.62).normalize();
  const sol = new THREE.DirectionalLight(0xfffbf4, 5.5);
  sol.position.copy(dirSol.clone().multiplyScalar(200));
  sol.castShadow = true;
  sol.shadow.mapSize.set(4096, 4096);
  const sc = sol.shadow.camera; sc.left = -70; sc.right = 70; sc.top = 70; sc.bottom = -70; sc.near = 50; sc.far = 400;
  sol.shadow.bias = -0.0002; sol.shadow.normalBias = 0.06;
  escena.add(sol); escena.add(sol.target);

  // uniformes compartidos
  const tl = new THREE.TextureLoader();
  const cargarTex = (url) => new Promise((res) => tl.load(url, (t) => { t.colorSpace = THREE.NoColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy(); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; res(t); }, undefined, () => res(new THREE.Texture())));

  avisar(T('Cargando la nave…', 'Loading the ship…'), 0.05);
  const [perfil, letras, matricula, venas] = await Promise.all([
    fetch(base + 'perfil.json').then((r) => r.json()),
    cargarTex(base + 'letras.png'), cargarTex(base + 'matricula.png'), cargarTex(base + 'venas.png'),
  ]);
  const n = perfil.n, datos = new Uint16Array(n * 4);
  for (let i = 0; i < n; i++) {
    datos[4 * i] = THREE.DataUtils.toHalfFloat(perfil.b[i]);
    datos[4 * i + 1] = THREE.DataUtils.toHalfFloat(perfil.d[i]);
    datos[4 * i + 2] = THREE.DataUtils.toHalfFloat(perfil.w[i]);
    datos[4 * i + 3] = THREE.DataUtils.toHalfFloat(perfil.k[i]);
  }
  const texPerfil = new THREE.DataTexture(datos, n, 1, THREE.RGBAFormat, THREE.HalfFloatType);
  texPerfil.minFilter = texPerfil.magFilter = THREE.LinearFilter;
  texPerfil.wrapS = texPerfil.wrapT = THREE.ClampToEdgeWrapping;
  texPerfil.needsUpdate = true;

  const U = {
    uPerfil: { value: texPerfil }, uLetras: { value: letras }, uMatricula: { value: matricula }, uVenas: { value: venas },
    uVenasBrillo: { value: 0.3 }, uAuroraBrillo: { value: 0.75 }, uSaludo: { value: -50 },
  };
  const UI = { uFuerza: { value: 1.2 }, uFrente: { value: 1.06 } };

  // modelo
  const draco = new DRACOLoader();
  draco.setDecoderPath(raiz.dataset.draco || '/vendor/draco/');
  const gltfL = new GLTFLoader();
  gltfL.setDRACOLoader(draco);
  const [gltf, pivotes] = await Promise.all([
    new Promise((res, rej) => gltfL.load(base + 'aurelia.glb', res, (e) => { if (e.total) avisar(T('Cargando la nave…', 'Loading the ship…'), 0.05 + 0.45 * e.loaded / e.total); }, rej)),
    fetch(base + 'pivotes.json').then((r) => r.json()),
  ]);
  const nave = gltf.scene;
  const P = (nombre) => { const p = pivotes[nombre]; return p ? B(p[0], p[1], p[2]) : new THREE.Vector3(); };

  const mats = {
    casco: materialCasco(U, new THREE.Vector3()),
    wIzq: materialCasco(U, P('Winglet_Izq')),
    wDer: materialCasco(U, P('Winglet_Der')),
    gema: new THREE.MeshPhysicalMaterial({ color: 0x020203, roughness: 0.04, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.01, flatShading: true }),
    vidrio: new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(0.86, 0.70, 0.42), transmission: 1, thickness: 0.06, roughness: 0.012, ior: 1.79,
      iridescence: 1.0, iridescenceIOR: 1.45, iridescenceThicknessRange: [230, 250],
      specularColor: new THREE.Color(1.0, 0.80, 0.46), specularIntensity: 1, envMapIntensity: 1.3,
    }),
    champagne: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.80, 0.58, 0.26), metalness: 1, roughness: 0.32, clearcoat: 0.25, clearcoatRoughness: 0.2 }),
    titanio: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.62, 0.61, 0.58), metalness: 1, roughness: 0.4 }),
    grafito: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.035, 0.036, 0.040), metalness: 0.85, roughness: 0.42 }),
    cristal: new THREE.MeshPhysicalMaterial({ color: 0xf4f8ff, transmission: 1, thickness: 0.3, roughness: 0.02, ior: 1.79 }),
    roja: new THREE.MeshBasicMaterial({ color: new THREE.Color(1.0, 0.03, 0.015).multiplyScalar(40) }),
    verde: new THREE.MeshBasicMaterial({ color: new THREE.Color(0.02, 1.0, 0.22).multiplyScalar(40) }),
    ima: materialIMA(UI),
    nogal: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.13, 0.066, 0.032), roughness: 0.38, clearcoat: 0.35 }),
    nogalOsc: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.075, 0.038, 0.019), roughness: 0.45 }),
    lana: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.80, 0.74, 0.64), roughness: 0.95, sheen: 0.6, sheenColor: new THREE.Color(1, 0.95, 0.9) }),
    luzPiso: new THREE.MeshBasicMaterial({ color: new THREE.Color(0.0137, 0.4621, 0.3916).multiplyScalar(2.5) }),
    clara: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.42, 0.30, 0.19), roughness: 0.6 }),
    ceramica: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.030, 0.031, 0.034), roughness: 0.62, clearcoat: 0.15, clearcoatRoughness: 0.5 }),
    tobera: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.12, 0.11, 0.105), metalness: 1, roughness: 0.34, iridescence: 0.9, iridescenceIOR: 1.6, iridescenceThicknessRange: [180, 600] }),
    preenfriador: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.55, 0.42, 0.22), metalness: 1, roughness: 0.45 }),
    tungsteno: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.33, 0.33, 0.34), metalness: 1, roughness: 0.5 }),
    lente: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.05, 0.16, 0.12), roughness: 0.08, metalness: 0.2, emissive: new THREE.Color(0.25, 1.0, 0.7), emissiveIntensity: 0.35 }),
  };
  const winglets = {};
  nave.traverse((o) => {
    if (!o.isMesh) return;
    const nm = o.name;
    o.castShadow = true; o.receiveShadow = true;
    let m = null;
    if (nm.startsWith('Casco')) m = mats.casco;
    else if (nm.startsWith('Winglet_Izq')) { m = mats.wIzq; winglets.izq = o; }
    else if (nm.startsWith('Winglet_Der')) { m = mats.wDer; winglets.der = o; }
    else if (nm.startsWith('Nariz_Gema')) m = mats.gema;
    else if (nm.endsWith('_Vidrio') || nm.includes('_Vidrio')) { m = mats.vidrio; o.castShadow = false; }
    else if (nm.includes('_Aro')) m = mats.champagne;
    else if (nm.startsWith('Punta_Cristal')) { m = mats.cristal; o.castShadow = false; }
    else if (nm.startsWith('Luz_Nav_Izq')) m = mats.roja;
    else if (nm.startsWith('Luz_Nav_Der')) m = mats.verde;
    else if (nm.startsWith('IMA_Ranura')) { m = mats.ima; o.castShadow = false; }
    else if (nm.startsWith('Mirador_Cavidad')) m = mats.nogalOsc;
    else if (nm.startsWith('Mirador_Cubierta')) m = mats.nogal;
    else if (nm.startsWith('Mirador_Sillon')) m = mats.lana;
    else if (nm.startsWith('Mirador_Luz')) m = mats.luzPiso;
    else if (nm.startsWith('Oculo_Pozo')) m = mats.clara;
    else if (nm.startsWith('Puerto_Bisel')) m = mats.titanio;
    else if (nm.startsWith('Puerto_Marcas') || nm.startsWith('IMA_Divisor')) m = mats.grafito;
    else if (nm.startsWith('Gondola_')) m = mats.ceramica;
    else if (nm.startsWith('Toma_') || nm.startsWith('Tapon_') || nm.startsWith('Fusion_Inyector')) m = mats.grafito;
    else if (nm.startsWith('Labio_') || nm.startsWith('Divisor_') || nm.startsWith('Fusion_Pilon')) m = mats.titanio;
    else if (nm.startsWith('Preenfriador_')) m = mats.preenfriador;
    else if (nm.startsWith('Tobera_')) m = mats.tobera;
    else if (nm.startsWith('Fusion_Anillo')) m = mats.champagne;
    else if (nm.startsWith('Fusion_Coraza')) m = mats.tungsteno;
    else if (nm.startsWith('Fusion_Lentes')) { m = mats.lente; o.castShadow = false; }
    if (m) o.material = m;
  });
  escena.add(nave);
  nave.updateMatrixWorld(true);
  const gruposChorro = chorros(nave);

  // luz cálida del Mirador y del óculo del Santuario (indirecta)
  [[28.68, 3.325], [24.0, 4.204], [19.32, 5.126]].forEach(([x, z]) => {
    const l = new THREE.PointLight(0xffc79a, 26, 16, 2); l.position.copy(B(x, 0, z)); nave.add(l);
  });
  const lo = new THREE.PointLight(0xffb87a, 5, 6, 2); lo.position.copy(B(11.4, 0, 7.27)); nave.add(lo);

  avisar(T('Preparando el cielo…', 'Preparing the sky…'), 0.55);

  // entorno: luz del cielo (HDR) y fondo (panorama de 8K, radiancia lineal ÷ 2)
  const pmrem = new THREE.PMREMGenerator(renderer);
  try {
    const hdr = await new HDRLoader().loadAsync(base + 'cielo.hdr');
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    escena.environment = pmrem.fromEquirectangular(hdr).texture;
    escena.environmentIntensity = 1.0;
    hdr.dispose();
  } catch (e) { /* sin cielo, la nave sigue a la vista */ }
  const ancho8k = renderer.capabilities.maxTextureSize >= 8192 && Math.min(screen.width, screen.height) * (window.devicePixelRatio || 1) > 900;
  tl.load(base + (ancho8k ? 'cielo-8k.jpg' : 'cielo-4k.jpg'), (t) => {
    t.colorSpace = THREE.SRGBColorSpace;
    t.mapping = THREE.EquirectangularReflectionMapping;
    t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    escena.background = t;
    escena.backgroundIntensity = 2.0;
    raiz.classList.add('con-cielo');
  });

  // posproceso: brillo suave en el IMA, la aurora y las luces de navegación
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(escena, camara));
  // un píxel inválido no debe apagar el cuadro entero al pasar por el brillo
  composer.addPass(new ShaderPass({
    uniforms: { tDiffuse: { value: null } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform sampler2D tDiffuse; varying vec2 vUv; void main() { vec4 c = texture2D(tDiffuse, vUv); if (any(isnan(c)) || any(isinf(c))) c = vec4(0.0, 0.0, 0.0, 1.0); gl_FragColor = min(c, vec4(256.0)); }',
  }));
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.3, 0.5, 4.0);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());

  // cotas
  const cotas = new THREE.Group(); cotas.visible = false; escena.add(cotas);
  const matCota = new THREE.LineBasicMaterial({ color: lin('#C9A24A'), transparent: true, opacity: 0.95, depthTest: false });
  const etiquetas = [];
  const cota = (a, b, texto, tick) => {
    const g = new THREE.BufferGeometry().setFromPoints([a, b, a.clone().add(tick), a.clone().sub(tick), b.clone().add(tick), b.clone().sub(tick)]);
    g.setIndex([0, 1, 2, 3, 4, 5]);
    const l = new THREE.LineSegments(g, matCota); l.renderOrder = 10; cotas.add(l);
    const el = document.createElement('div'); el.className = 'cota'; el.textContent = texto;
    raiz.querySelector('[data-cotas]').appendChild(el);
    etiquetas.push({ el, p: a.clone().add(b).multiplyScalar(0.5) });
  };
  cota(B(60, -36, 0), B(-60, -36, 0), T('120 m de largo', '120 m long'), new THREE.Vector3(0, 1.6, 0));
  cota(B(-66, -30, 0), B(-66, 30, 0), T('60 m de envergadura', '60 m wingspan'), new THREE.Vector3(0, 1.6, 0));
  cota(B(-12, -36, -0.1), B(-12, -36, 12.0), T('12 m de espesor', '12 m thick'), new THREE.Vector3(1.6, 0, 0));

  // tamaño
  const ajustar = () => {
    const w = raiz.clientWidth, h = raiz.clientHeight;
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    composer.setPixelRatio(pr);
    camara.aspect = w / h;
    camara.updateProjectionMatrix();
  };
  new ResizeObserver(ajustar).observe(raiz);
  ajustar();

  // ---------------------------------------------------------------- acciones
  const sonido = new Sonido();
  const anim = [];
  const animar = (dur, fn, fin) => anim.push({ t0: performance.now(), dur, fn, fin });
  let alas = 0; // 0 = planas (espacio), 1 = arriba 25° (atmósfera)
  const ponerAlas = (k) => {
    alas = k;
    const a = THREE.MathUtils.degToRad(25) * k;
    if (winglets.izq) winglets.izq.rotation.x = a;
    if (winglets.der) winglets.der.rotation.x = -a;
  };
  let ranuraNivel = 0;            // 0 reposo … 1 ventanas de los láseres encendidas
  let modoActual = 'apagados';
  const vistos = new Set();
  const esFusion = (m) => !!MODOS[m].fus;
  const fundir = (g, a, dur) => {
    const de = g.userData.nivel;
    if (a > 0) g.visible = true;
    animar(dur, (x) => { g.userData.nivel = de + (a - de) * suave(x); }, () => { if (a === 0) g.visible = false; });
  };
  const ponerModo = (nombre) => {
    if (!MODOS[nombre] || nombre === modoActual) return;
    const antes = modoActual; modoActual = nombre;
    raiz.querySelectorAll('[data-modo]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.modo === nombre));
    fundir(gruposChorro[antes], 0, 900);
    const M = MODOS[nombre];
    if (esFusion(nombre) && !esFusion(antes)) {
      // antes de la primera perla, la luz corre por la ranura de los láseres
      sonido.acordeLa();
      UI.uFrente.value = 0;
      animar(1600, (x) => { UI.uFrente.value = 0.02 + 1.04 * suave(x); ranuraNivel = Math.min(1, x * 1.4); });
      setTimeout(() => { if (modoActual === nombre) fundir(gruposChorro[nombre], 1, 1400); }, 1200);
    } else {
      if (!esFusion(nombre)) { const de = ranuraNivel; animar(1500, (x) => { ranuraNivel = de * (1 - suave(x)); }); }
      if (nombre !== 'apagados') fundir(gruposChorro[nombre], 1, 1200);
    }
    if (M.alas !== null && M.alas !== undefined && Math.round(alas) !== M.alas) {
      const de = alas, a = M.alas;
      const b = raiz.querySelector('[data-accion="atmosfera"]'); if (b) b.setAttribute('aria-pressed', a === 1);
      animar(4000, (x) => ponerAlas(de + (a - de) * ease(x)), () => sonido.clic());
    }
    const fam = esFusion(nombre) ? 'fusion' : nombre === 'apagados' ? null : 'aire';
    if (fam && !vistos.has(fam)) { vistos.add(fam); irA(fam); }
  };
  raiz.querySelectorAll('[data-modo]').forEach((b) => b.addEventListener('click', () => ponerModo(b.dataset.modo)));
  const acciones = {
    atmosfera(btn) {
      const de = alas, a = de < 0.5 ? 1 : 0;
      btn.setAttribute('aria-pressed', a === 1);
      animar(8000, (x) => ponerAlas(de + (a - de) * ease(x)), () => sonido.clic());
    },
    saludo() { animar(3200, (x) => { U.uSaludo.value = -6 + 124 * x; }, () => { U.uSaludo.value = -50; }); },
    cotas(btn) { cotas.visible = !cotas.visible; raiz.classList.toggle('ver-cotas', cotas.visible); btn.setAttribute('aria-pressed', cotas.visible); },
    sonido(btn) { sonido.activo = !sonido.activo; btn.setAttribute('aria-pressed', sonido.activo); btn.setAttribute('aria-label', sonido.activo ? T('Silenciar', 'Mute') : T('Activar sonido', 'Turn sound on')); },
  };
  raiz.querySelectorAll('[data-accion]').forEach((b) => b.addEventListener('click', () => acciones[b.dataset.accion]?.(b)));

  // vistas con transición suave
  function irA(nombre) {
    const v = VISTAS[nombre]; if (!v) return;
    const c0 = camara.position.clone(), t0 = controles.target.clone();
    // en pantalla vertical los chorros no caben: la cámara se aleja
    const lejos = (nombre === 'aire' || nombre === 'fusion') && camara.aspect < 1 ? Math.min(2.4, 1.15 / camara.aspect) : 1;
    const destino = v.obj.clone().add(v.cam.clone().sub(v.obj).multiplyScalar(lejos));
    raiz.querySelectorAll('[data-vista]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.vista === nombre));
    animar(1600, (x) => { const e = ease(x); camara.position.lerpVectors(c0, destino, e); controles.target.lerpVectors(t0, v.obj, e); });
  }
  raiz.querySelectorAll('[data-vista]').forEach((b) => b.addEventListener('click', () => irA(b.dataset.vista)));

  // ---------------------------------------------------------------- ciclo
  let visible = true, ultimo = performance.now(), acum = 0, cuadros = 0, holgura = 0, calentar = Infinity;
  new IntersectionObserver((e) => { visible = e[0].isIntersecting; }, { threshold: 0.01 }).observe(raiz);
  const v3 = new THREE.Vector3();
  const reloj0 = performance.now();

  const ciclo = (ahora) => {
    requestAnimationFrame(ciclo);
    if (!visible || document.hidden) { ultimo = ahora; return; }
    const dt = ahora - ultimo; ultimo = ahora;
    for (let i = anim.length - 1; i >= 0; i--) {
      const a = anim[i], x = Math.min(1, (ahora - a.t0) / a.dur);
      a.fn(x);
      if (x >= 1) { anim.splice(i, 1); a.fin && a.fin(); }
    }
    // respiración de la ranura en reposo: 12 por minuto
    const t = (ahora - reloj0) / 1000;
    const resp = 0.78 + 0.22 * Math.sin(2 * Math.PI * 0.2 * t);
    UI.uFuerza.value = THREE.MathUtils.lerp(1.4 * resp, 9.0, ranuraNivel);
    for (const g of Object.values(gruposChorro)) {
      if (!g.visible) continue;
      const n = g.userData.nivel;
      g.userData.u.uNivel.value = n; g.userData.u.uT.value = t;
      g.children.forEach((c) => {
        if (c.isSprite) { const k = n * (0.93 + 0.07 * Math.sin(t * 61.0)); c.userData.mat.color.copy(c.userData.col).multiplyScalar(k); c.scale.setScalar(c.userData.base * (0.75 + 0.25 * n)); }
        else if (c.isPointLight) c.intensity = c.userData.max * n;
      });
    }
    controles.update();
    composer.render();
    if (cotas.visible) {
      const w = raiz.clientWidth, h = raiz.clientHeight;
      for (const e of etiquetas) {
        v3.copy(e.p).project(camara);
        e.el.style.transform = `translate(-50%,-50%) translate(${(v3.x * 0.5 + 0.5) * w}px,${(-v3.y * 0.5 + 0.5) * h}px)`;
        e.el.style.opacity = v3.z < 1 ? 1 : 0;
      }
    }
    // calidad adaptable: la fluidez manda, la nitidez cede
    acum += dt; cuadros++;
    if (ahora < calentar) { acum = 0; cuadros = 0; }
    else if (acum > 1000) {
      const fps = (cuadros * 1000) / acum;
      if (fps < 50 && pr > 0.6) { pr = Math.max(0.6, pr * 0.82); renderer.setPixelRatio(pr); ajustar(); holgura = 0; }
      else if (fps > 58 && pr < maxPR) { if (++holgura >= 3) { pr = Math.min(maxPR, pr * 1.1); renderer.setPixelRatio(pr); ajustar(); holgura = 0; } }
      acum = 0; cuadros = 0;
    }
  };
  // materiales compilados antes de mostrarla: sin cuadros negros al llegar
  avisar(T('Puliendo los materiales…', 'Polishing the materials…'), 0.85);
  try { if (renderer.compileAsync) await renderer.compileAsync(escena, camara); } catch (e) { /* se compilan al vuelo */ }
  controles.update();
  composer.render();
  calentar = performance.now() + 2500;
  avisar(T('Listo', 'Ready'), 1);
  raiz.classList.add('listo');
  requestAnimationFrame(ciclo);
  return { irA, acciones };
}

// arranque perezoso: el visor carga cuando se asoma a la pantalla
const raices = document.querySelectorAll('[data-visor]');
raices.forEach((r) => {
  const io = new IntersectionObserver((e) => {
    if (e[0].isIntersecting) {
      io.disconnect();
      iniciarVisor(r).catch((err) => {
        const s = r.querySelector('[data-estado]');
        if (s) s.textContent = T('Este navegador no pudo abrir el visor 3D.', 'This browser could not open the 3D viewer.');
        r.classList.add('fallo');
        console.error(err);
      });
    }
  }, { rootMargin: '300px' });
  io.observe(r);
});
// RLR · fin del visor
