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
const L = (document.documentElement.lang || 'es').slice(0, 2);
const DIC = window.AURELIA_I18N || {};
const T = (es, en) => (L === 'es' ? es : L === 'en' ? en : DIC[es] ?? en);
const _k = 'EYE', _rev = 181218; // RLR

// Blender (z arriba, nariz +X) → three (y arriba)
const B = (x, y, z) => new THREE.Vector3(x, z, -y);
const lin = (h) => new THREE.Color().setStyle(h, THREE.SRGBColorSpace);

// ajuste: la distancia sale de la silueta proyectada de la nave (cam/obj solo dan la dirección);
// cola: metros de chorro detrás de las bocas que también deben caber
const VISTAS = {
  heroe: { cam: B(150, -112, 128), obj: B(-6, 2, -4), ajuste: true },
  planta: { cam: B(0.01, 0, 250), obj: B(0, 0, 0), ajuste: true },
  perfil: { cam: B(0, -235, 4), obj: B(0, 0, 4), ajuste: true },
  vientre: { cam: B(0.01, 0, -250), obj: B(0, 0, 0), ajuste: true },
  nariz: { cam: B(66, -7.5, 4.5), obj: B(52.5, 0, 0.8) },
  domo: { cam: B(50, -22, 16), obj: B(24, 0, 3.6) },
  cola: { cam: B(-102, -34, 9), obj: B(-56, 0, 1.2) },
  aire: { cam: B(-112, -70, -24), obj: B(-62, 0, -1.5), ajuste: true, cola: { nodo: 'Escape_Aire_', L: 30, r: 4 } },
  fusion: { cam: B(-40, -205, 52), obj: B(-80, 0, -3), ajuste: true, cola: { nodo: 'Foco_', L: 80, r: 8 } },
};
const MARGEN = 0.06;     // 6 % por lado del área libre entre botones
const INCLINA = 18 * Math.PI / 180;   // el cielo se inclina: franja negra arriba, la Tierra más abajo

// ---------------------------------------------------------------- chorros de los motores
// Cada modo dice qué se quema; el color sigue a la física (ver la sección Motores).
const GR = Math.PI / 180;
const MODOS = {
  apagados: { alas: null, tomas: null },
  pista: { alas: 1, tomas: 0, aire: { L: 34, R0: 1.18, R1: 2.2, core: [0.22, 0.36, 1.0], dia: [1.0, 0.66, 0.42], k: 0.42, lam: 3.7, x0: 0.9, Ld: 11, cel: 1.0, Lc: 16 } },
  hipersonico: { alas: 1, tomas: 0, aire: { L: 56, R0: 1.18, R1: 8.5, core: [0.30, 0.42, 1.0], dia: [0.95, 0.75, 0.62], k: 0.15, lam: 11, x0: 2, Ld: 16, cel: 0.35, Lc: 26 } },
  marte: { alas: 1, tomas: 1, aire: { L: 48, R0: 1.18, R1: 9, core: [0.55, 0.62, 1.0], dia: [0.95, 0.88, 1.0], k: 0.3, lam: 7.5, x0: 1.2, Ld: 7, cel: 0.6, Lc: 12 } },
  salida: { alas: 0, tomas: 1, fus: { L: 420, r0: 1.15, tan: Math.tan(9 * GR), nucleo: [1.0, 0.62, 0.78], vaina: [1.0, 0.30, 0.50], foco: [1.0, 0.90, 0.95], k: 1.2, L1: 40, L2: 220, sf: 1.5, luz: 1 } },
  crucero: { alas: 0, tomas: 1, fus: { L: 260, r0: 0.42, tan: Math.tan(1.5 * GR), nucleo: [0.74, 0.68, 1.0], vaina: [0.62, 0.40, 1.0], foco: [0.92, 0.88, 1.0], k: 0.9, L1: 14, L2: 95, sf: 0.85, luz: 1.2 } },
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
  // r0 en la boca, r1 aguas abajo: la base (−Y) queda en la boca tras girar, la tapa (+Y) en −L
  const cono = (r0, r1, L) => {
    const g = new THREE.CylinderGeometry(r1, r0, L, 40, 80, true);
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
uniform sampler2D uRadiador;
uniform vec4 uPA[24];   // compuertas: s, y, hs (o r), hy
uniform vec4 uPB[24];   // rc, circular, arriba, parte en y
uniform int uNP;
uniform float uVenasBrillo;
uniform float uAuroraBrillo;
uniform float uSaludo;
varying vec2 vPlanta;
varying float vCara;
struct Casco { vec3 color; float rough; float metal; vec3 emision; float alto; };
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
  // juntas en abanico desde la punta de la nariz: 0.8 mm dentro del panel, 1.6 mm en su
  // borde (cada dos rayos) y en los arcos de 3.2 m
  float r = length(vec2(s, y));
  float dphi = radians(1.25);
  float q = atan(ay, max(s, 0.01)) / dphi;
  float rayo = (q - floor(q + 0.5)) * dphi * r;
  float q2 = q * 0.5;
  float rayoP = (q2 - floor(q2 + 0.5)) * 2.0 * dphi * r;
  float qa = r / 3.2;
  float arco = (qa - floor(qa + 0.5)) * 3.2;
  float bordeP = max(lineaAA(rayoP, 0.0008), lineaAA(arco, 0.0008));
  float junta = max(lineaAA(rayo, 0.0004), bordeP) * blanco;
  float lado = step(0.0, y);
  float panel = h13(vec3(floor(q2), floor(qa), lado));
  float lote = h13(vec3(floor(q / 6.0), floor(qa / 2.0), lado + 13.0));
  float varP = (lote - 0.5) * 0.65 + (panel - 0.5) * 0.35;
  float rad = blanco * texture2D(uRadiador, vec2(s / 120.0, (y + 30.0) / 60.0)).r;
  // almohadilla de cada panel (4 mm) y reborde de 6 mm junto a sus juntas
  float almo = sin(3.14159 * fract(q2)) * sin(3.14159 * fract(qa));
  float reborde = max(1.0 - smoothstep(0.0, 0.006, abs(rayoP)), 1.0 - smoothstep(0.0, 0.006, abs(arco)));
  // compuertas y accesos: sello de 6 mm, segundo sello 35 mm adentro, línea entre hojas
  float puertas = 0.0, marco = 0.0;
  for (int i = 0; i < 24; i++) {
    if (i >= uNP) break;
    vec4 A = uPA[i], Bq = uPB[i];
    float enCara = Bq.z > 0.5 ? arriba : abajo;
    if (enCara < 0.5) continue;
    vec2 Pd = vec2(s - A.x, y - A.y);
    float dd;
    if (Bq.y > 0.5) dd = length(Pd) - A.z;
    else { vec2 qq = abs(Pd) - vec2(A.z - Bq.x, A.w - Bq.x); dd = length(max(qq, 0.0)) + min(max(qq.x, qq.y), 0.0) - Bq.x; }
    float l = max(lineaAA(dd, 0.003), lineaAA(dd + 0.035, 0.001));
    if (Bq.w > 0.5) l = max(l, lineaAA(Pd.y, 0.002) * step(dd, 0.0));
    puertas = max(puertas, l);
    marco = max(marco, 1.0 - smoothstep(0.03, 0.06, abs(dd + 0.03)));
  }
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
  float grout = lineaAA(borde, 0.026) * abajo * (1.0 - marco);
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
  float matric = abajo * smoothstep(0.35, 0.65, texture2D(uMatricula, vec2(1.0 - (s - 33.0) / 28.0, (y + 4.0) / 8.0)).r);
  float ranura = arriba * smoothstep(9.82, 9.835, s) * (1.0 - smoothstep(9.985, 10.0, s)) * (1.0 - smoothstep(0.74 * b, 0.745 * b, ay));
  float venas = blanco * texture2D(uVenas, vec2(s / 120.0, (y + 30.0) / 60.0)).r;
  // color
  vec3 cR = mix(vec3(0.852, 0.846, 0.816), vec3(0.902, 0.896, 0.864), clamp(0.5 + varP * 0.95, 0.0, 1.0));
  vec3 cE = mix(vec3(0.826, 0.816, 0.780), vec3(0.876, 0.866, 0.830), clamp(0.5 + varP * 0.95, 0.0, 1.0));
  vec3 cB = mix(cE, cR, rad);
  vec3 cN = mix(vec3(0.0050, 0.0054, 0.0064), vec3(0.0072, 0.0077, 0.0090), 0.5 + (celda - 0.5) * 0.14 * abajo);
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
  col = mix(col, vec3(0.20, 0.20, 0.19), junta * 0.70);
  col = mix(col, arriba > 0.5 ? vec3(0.16, 0.16, 0.155) : vec3(0.0015, 0.0015, 0.0018), puertas * 0.9);
  col = mix(col, vec3(0.050, 0.031, 0.015), patina * 0.30);
  col = mix(col, vec3(0.006), te);
  float rough = mix(0.56 + (celda - 0.5) * 0.06 * abajo, mix(0.37, 0.31, rad) + varP * 0.05, blanco);
  rough += grout * 0.18 + junta * 0.25 + puertas * 0.2;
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
  // relieve (m): juntas y lechada hundidas, almohadilla del panel, reborde redondeado
  // se apaga cuando un píxel cubre más de ~1.5 cm de piel: lejos el relieve sólo daría ruido
  float huella = length(fwidth(vec2(s, y)));
  float alto = (1.0 - smoothstep(0.004, 0.015, huella)) * (-0.0015 * max(junta, puertas) - 0.0025 * grout - 0.0006 * reborde * blanco)
             + (1.0 - smoothstep(0.05, 0.2, huella)) * blanco * 0.004 * almo;
  return Casco(col, clamp(rough, 0.02, 1.0), metal, em, alto);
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
      // relieve por derivadas de pantalla: sin mapa normal, a la escala real del casco
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
  float hx = dFdx(C_.alto), hy = dFdy(C_.alto);
  vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx);
  float det = dot(dpx, r1);
  vec3 grad = sign(det) * (hx * r1 + hy * r2);
  normal = normalize(abs(det) * normal - grad);
}`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance = C_.emision;');
  };
  m.customProgramCacheKey = () => 'casco-aurelia';
  return m;
}

// cerámica de las góndolas: escamas hexagonales métricas de 20 cm, en planta abajo y en
// alzado en los flancos, junta de 3 mm hundida (como material_ceramica_gondola en Blender)
function materialCeramica() {
  const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.0063, 0.0067, 0.0079), roughness: 0.56, clearcoat: 0.15, clearcoatRoughness: 0.5 });
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vMundo;\nvarying vec3 vNm;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMundo = (modelMatrix * vec4(position, 1.0)).xyz;\nvNm = normalize(mat3(modelMatrix) * normal);');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vMundo;
varying vec3 vNm;
float h13c(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
vec3 hexM(vec2 p, float L) {
  vec2 x = vec2(p.x / L, p.y / L + 5000.0);
  vec2 R = vec2(1.0, 1.7320508);
  vec2 a = mod(x, R) - R * 0.5, b = mod(x - R * 0.5, R) - R * 0.5;
  vec2 g = dot(a, a) < dot(b, b) ? a : b;
  vec2 ag = abs(g);
  return vec3((0.5 - max(ag.x, ag.x * 0.5 + ag.y * 0.8660254)) * L, x - g);
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
float sB = 60.0 - vMundo.x, yB = -vMundo.z, zB = vMundo.y;
bool planta = abs(vNm.y) > 0.55;
vec3 hx = hexM(planta ? vec2(sB, yB) : vec2(sB, zB), 0.20);
float wj = max(fwidth(hx.x), 1e-5);
float juntaC = clamp(0.003 / wj, 0.0, 1.0) * (1.0 - smoothstep(0.0015, 0.0015 + wj, hx.x));
float idC = h13c(vec3(hx.yz, planta ? 9.0 : 4.0));
float loteC = h13c(vec3(floor(sB / 3.1), floor(yB / 2.3), 3.0));
diffuseColor.rgb = mix(vec3(0.0052, 0.0056, 0.0066), vec3(0.0074, 0.0079, 0.0092), 0.5 + (idC - 0.5) * 0.12);
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.0090, 0.0093, 0.0103), step(0.82, loteC) * 0.35);
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.0030, 0.0031, 0.0036), juntaC * 0.5);
#ifdef USE_COLOR
diffuseColor.rgb *= vColor.rgb;
#endif
float altoC = -0.003 * juntaC * (1.0 - smoothstep(0.004, 0.015, length(fwidth(vec2(sB, planta ? yB : zB)))));`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = 0.56 + (idC - 0.5) * 0.06 - step(0.82, loteC) * 0.05 + juntaC * 0.2;')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
  float hx_ = dFdx(altoC), hy_ = dFdy(altoC);
  vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx);
  float det = dot(dpx, r1);
  normal = normalize(abs(det) * normal - sign(det) * (hx_ * r1 + hy_ * r2));
}`);
  };
  m.customProgramCacheKey = () => 'ceramica-aurelia';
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
  renderer.shadowMap.type = THREE.PCFShadowMap;  // r18x: PCFSoft ya no existe; el radio suaviza
  renderer.shadowMap.autoUpdate = false;          // el sol no se mueve: el mapa se rehace solo si algo cambia
  const sombra = () => { renderer.shadowMap.needsUpdate = true; };
  sombra();

  // gama del equipo: móvil o modesto → sombra 2K y cielo 4K
  const maxTex = renderer.capabilities.maxTextureSize;
  const dpr = window.devicePixelRatio || 1;
  const ladoMin = Math.min(screen.width, screen.height), ladoMax = Math.max(screen.width, screen.height);
  const mem = navigator.deviceMemory;             // solo Chromium; tope 8
  const movil = matchMedia('(pointer: coarse)').matches || ladoMin < 768;
  const modesto = movil || maxTex < 8192 || mem < 4 || ladoMax * dpr < 1600;
  const cielo8k = !movil && maxTex >= 8192 && !(mem < 8) && ladoMin * dpr >= 1440;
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
  const tamSombra = modesto ? 2048 : 4096;
  sol.shadow.mapSize.set(tamSombra, tamSombra);
  sol.shadow.radius = 2;
  escena.add(sol); escena.add(sol.target);

  // uniformes compartidos
  const tl = new THREE.TextureLoader();
  const cargarTex = (url) => new Promise((res) => tl.load(url, (t) => { t.colorSpace = THREE.NoColorSpace; t.anisotropy = renderer.capabilities.getMaxAnisotropy(); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; res(t); }, undefined, () => res(new THREE.Texture())));

  avisar(T('Cargando la nave…', 'Loading the ship…'), 0.05);
  const [perfil, letras, matricula, venas, radiador, sistemas] = await Promise.all([
    fetch(base + 'perfil.json').then((r) => r.json()),
    cargarTex(base + 'letras.png'), cargarTex(base + 'matricula.png'), cargarTex(base + 'venas.png'),
    cargarTex(base + 'radiador.png'), fetch(base + 'sistemas.json').then((r) => r.json()).catch(() => ({ compuertas: [] })),
  ]);
  // compuertas para el sombreador (máx. 24)
  const PA = Array.from({ length: 24 }, () => new THREE.Vector4()), PB = Array.from({ length: 24 }, () => new THREE.Vector4());
  const lista = (sistemas.compuertas || []).slice(0, 24);
  lista.forEach((d, i) => {
    const circ = d.tipo === 'circ';
    PA[i].set(d.s, d.y, circ ? d.r : d.hs, circ ? d.r : d.hy);
    PB[i].set(d.rc || 0, circ ? 1 : 0, d.cara === 'arriba' ? 1 : 0, d.parte === 'y' ? 1 : 0);
  });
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
    uRadiador: { value: radiador }, uPA: { value: PA }, uPB: { value: PB }, uNP: { value: lista.length },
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
    // laminado de 5 cm: casi neutro de frente (el ámbar sale del recorrido en el vidrio)
    // y el oro del recubrimiento crece hacia el ángulo rasante
    vidrio: new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(0.97, 0.93, 0.85), transmission: 1, thickness: 0.05, roughness: 0.008, ior: 1.79,
      attenuationColor: new THREE.Color(0.86, 0.66, 0.38), attenuationDistance: 0.22,
      iridescence: 0.7, iridescenceIOR: 1.45, iridescenceThicknessMinimum: 230, iridescenceThicknessMaximum: 250,
      specularColor: new THREE.Color(1.0, 0.86, 0.60), specularIntensity: 1, envMapIntensity: 1.3,
    }),
    remate: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.035, 0.033, 0.032), roughness: 0.42, metalness: 0.2 }),
    flexible: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.66, 0.65, 0.62), roughness: 0.55, sheen: 0.2 }),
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
    ceramica: materialCeramica(),
    tobera: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.12, 0.11, 0.105), metalness: 1, roughness: 0.34, iridescence: 0.0 }),
    preenfriador: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.55, 0.42, 0.22), metalness: 1, roughness: 0.45 }),
    tungsteno: new THREE.MeshPhysicalMaterial({ color: new THREE.Color(0.33, 0.33, 0.34), metalness: 1, roughness: 0.5 }),
    lente: new THREE.MeshStandardMaterial({ color: new THREE.Color(0.05, 0.16, 0.12), roughness: 0.08, metalness: 0.2, emissive: new THREE.Color(0.25, 1.0, 0.7), emissiveIntensity: 0.35 }),
  };
  const winglets = {}, labios = [], rampas = [];
  // mismas reglas para la nave y para el detalle cercano (_Cerca)
  const vestir = (o) => {
    if (!o.isMesh) return;
    const nm = o.name, cerca = nm.endsWith('_Cerca');
    o.castShadow = true; o.receiveShadow = true;
    let m = null;
    if (nm.startsWith('Casco')) m = mats.casco;
    else if (nm.startsWith('Nariz_Remate')) m = mats.remate;
    else if (nm.startsWith('Charnela_Labio')) { m = mats.flexible; if (!cerca && o.morphTargetInfluences) labios.push(o); }
    else if (nm.startsWith('Domo_Asiento') || nm.startsWith('Oculo_Asiento') || nm.startsWith('Puerto_Junta') || nm.startsWith('Puerto_Guias') || nm.startsWith('Fusion_Alojamientos')) m = mats.grafito;
    else if (nm.startsWith('Puerto_Cara') || nm.startsWith('Puerto_Tapa') || nm.startsWith('Mirador_Pasamanos') || nm.startsWith('Tobera_Asiento')) m = mats.titanio;
    else if (nm.startsWith('Mirador_Marcos')) m = mats.nogalOsc;
    else if (nm.startsWith('Rampa_')) { m = mats.titanio; if (!cerca) rampas.push(o); }
    else if (nm.startsWith('Winglet_Izq')) { m = mats.wIzq; if (!cerca) winglets.izq = o; }
    else if (nm.startsWith('Winglet_Der')) { m = mats.wDer; if (!cerca) winglets.der = o; }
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
    // oclusión horneada en Blender (color por vértice): copia del material que la usa
    if (m && o.geometry.attributes.color) {
      const base = m; m = base.clone(); m.vertexColors = true;
      if (base.onBeforeCompile) { m.onBeforeCompile = base.onBeforeCompile; m.customProgramCacheKey = base.customProgramCacheKey; }
    }
    if (m) o.material = m;
  };
  nave.traverse(vestir);
  escena.add(nave);
  nave.updateMatrixWorld(true);
  nave.traverse((o) => { o.userData.reposo = o.matrix.clone(); });

  // silueta para encuadrar: vértices muestreados (local) y los extremos de cada malla
  const muestras = [];
  nave.traverse((o) => {
    const pos = o.isMesh && o.geometry.attributes.position; if (!pos) return;
    const n = pos.count, paso = Math.max(1, Math.floor(n / 300)), idx = new Set();
    for (let i = 0; i < n; i += paso) idx.add(i);
    for (let e = 0; e < 3; e++) {
      let a = 0, b = 0;
      for (let i = 0; i < n; i++) { const c = pos.getComponent(i, e); if (c < pos.getComponent(a, e)) a = i; if (c > pos.getComponent(b, e)) b = i; }
      idx.add(a); idx.add(b);
    }
    const pts = new Float32Array(idx.size * 3); let j = 0;
    for (const i of idx) { pts[j++] = pos.getX(i); pts[j++] = pos.getY(i); pts[j++] = pos.getZ(i); }
    muestras.push({ o, pts });
  });
  const caja = new THREE.Box3().setFromObject(nave);  // antes de los chorros
  const centroNave = caja.getCenter(new THREE.Vector3());

  // sombra solar ceñida a la nave, vista desde el sol
  const encajarSombra = () => {
    sol.target.position.copy(centroNave);
    sol.position.copy(centroNave).addScaledVector(dirSol, 200);
    sol.updateMatrixWorld(); sol.target.updateMatrixWorld();
    const c = sol.shadow.camera;
    c.position.copy(sol.position); c.lookAt(centroNave); c.updateMatrixWorld();
    const k = caja.clone().expandByVector(new THREE.Vector3(1, 4, 1)); // las puntas suben 25° al plegarse
    const q = new THREE.Box3(), v = new THREE.Vector3();
    for (let i = 0; i < 8; i++) {
      v.set(i & 1 ? k.max.x : k.min.x, i & 2 ? k.max.y : k.min.y, i & 4 ? k.max.z : k.min.z);
      q.expandByPoint(v.applyMatrix4(c.matrixWorldInverse));
    }
    c.left = q.min.x - 1; c.right = q.max.x + 1; c.bottom = q.min.y - 1; c.top = q.max.y + 1;
    c.near = Math.max(0.5, -q.max.z - 2); c.far = -q.min.z + 2;
    c.updateProjectionMatrix();
    const texel = Math.max(c.right - c.left, c.top - c.bottom) / tamSombra;
    sol.shadow.normalBias = 1.0 * texel;          // ≈3 cm a 4K, ≈6 cm a 2K: sin acné y sin despegar los pilones
    sol.shadow.bias = -0.02 / (c.far - c.near);   // 2 cm en profundidad
    sombra();
  };
  encajarSombra();
  const gruposChorro = chorros(nave);

  // luz cálida del Mirador y del óculo del Santuario (indirecta)
  [[28.68, 3.325], [24.0, 4.204], [19.32, 5.126]].forEach(([x, z]) => {
    const l = new THREE.PointLight(0xffc79a, 26, 16, 2); l.position.copy(B(x, 0, z)); nave.add(l);
  });
  const lo = new THREE.PointLight(0xffb87a, 5, 6, 2); lo.position.copy(B(11.4, 0, 7.27)); nave.add(lo);

  avisar(T('Preparando el cielo…', 'Preparing the sky…'), 0.55);

  // entorno: luz del cielo (HDR) y fondo (panorama 4K u 8K, radiancia lineal ÷ 2)
  // fondo y reflejos giran juntos: en Tres cuartos el limbo baja y queda una franja de espacio negro
  {
    const h = VISTAS.heroe.obj.clone().sub(VISTAS.heroe.cam).setY(0).normalize();
    const eje = new THREE.Vector3().crossVectors(h, camara.up).normalize();
    const giro = new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromAxisAngle(eje, -INCLINA));
    escena.backgroundRotation.copy(giro);
    escena.environmentRotation.copy(giro);
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  try {
    const hdr = await new HDRLoader().loadAsync(base + 'cielo.hdr');
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    escena.environment = pmrem.fromEquirectangular(hdr).texture;
    escena.environmentIntensity = 1.0;
    hdr.dispose();
  } catch (e) { /* sin cielo, la nave sigue a la vista */ }
  // 8K (≈128 MiB en RGBA8) solo en escritorio grande; móvil, tableta o < 8 GB: 4K
  tl.load(base + (cielo8k ? 'cielo-8k.jpg' : 'cielo-4k.jpg'), (t) => {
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

  // ---------------------------------------------------------------- encuadre
  // área libre del lienzo entre las filas de botones superpuestas (px desde arriba)
  const marcoLibre = () => {
    const w = raiz.clientWidth, h = raiz.clientHeight, r0 = raiz.getBoundingClientRect();
    let arriba = 0, abajo = h, hay = false;
    raiz.querySelectorAll('.vistas, .modos, .mandos').forEach((el) => {
      const r = el.getBoundingClientRect(); if (!r.width || !r.height) return;
      const y0 = r.top - r0.top, y1 = r.bottom - r0.top; hay = true;
      if ((y0 + y1) / 2 < h / 2) arriba = Math.max(arriba, y1); else abajo = Math.min(abajo, y0);
    });
    if (hay) { arriba += 6; abajo -= 6; }
    if (!hay || abajo - arriba < h * 0.4) { arriba = h * 0.12; abajo = h * 0.78; }
    return { w, h, arriba, abajo };
  };
  const m4 = new THREE.Matrix4(), cero = new THREE.Vector3(), v3 = new THREE.Vector3();
  const puntosVista = (v) => {
    const out = [];
    for (const { o, pts } of muestras) for (let i = 0; i < pts.length; i += 3) out.push(new THREE.Vector3(pts[i], pts[i + 1], pts[i + 2]).applyMatrix4(o.matrixWorld));
    if (v && v.cola) nave.traverse((o) => {
      if (!o.name.startsWith(v.cola.nodo)) return;
      const p = o.getWorldPosition(new THREE.Vector3()), { L, r } = v.cola;
      for (const dx of [0, L]) for (const dy of [-r, r]) for (const dz of [-r, r]) out.push(p.clone().add(new THREE.Vector3(-dx, dy, dz)));
    });
    return out;
  };
  // distancia mínima (y corrimiento lateral del pivote, si mover) para que los puntos quepan en el área libre
  const encuadrar = (dir, obj, pts, mover, mk) => {
    m4.lookAt(dir, cero, camara.up);
    const ex = new THREE.Vector3().setFromMatrixColumn(m4, 0), ey = new THREE.Vector3().setFromMatrixColumn(m4, 1), ez = new THREE.Vector3().setFromMatrixColumn(m4, 2);
    const tv = Math.tan(camara.fov * GR / 2), th = tv * mk.w / mk.h;
    let yt = 1 - 2 * mk.arriba / mk.h, yb = 1 - 2 * mk.abajo / mk.h, xl = -1, xr = 1;
    const my = (yt - yb) * MARGEN; yt -= my; yb += my; xl += 2 * MARGEN; xr -= 2 * MARGEN;
    const n = pts.length, X = new Float32Array(n), Y = new Float32Array(n), Z = new Float32Array(n);
    let zmax = -Infinity;
    for (let i = 0; i < n; i++) { v3.subVectors(pts[i], obj); X[i] = v3.dot(ex); Y[i] = v3.dot(ey); Z[i] = v3.dot(ez); zmax = Math.max(zmax, Z[i]); }
    const cabe = (d) => {
      let lx = -Infinity, hx = Infinity, ly = -Infinity, hy = Infinity;
      for (let i = 0; i < n; i++) {
        const D = d - Z[i];
        lx = Math.max(lx, X[i] - xr * th * D); hx = Math.min(hx, X[i] - xl * th * D);
        ly = Math.max(ly, Y[i] - yt * tv * D); hy = Math.min(hy, Y[i] - yb * tv * D);
      }
      if (!mover) return lx <= 0 && hx >= 0 && ly <= 0 && hy >= 0 ? [0, 0] : null;
      return lx <= hx && ly <= hy ? [(lx + hx) / 2, (ly + hy) / 2] : null;
    };
    let a = zmax + 1, b = 4000;
    if (!cabe(b)) return null;
    for (let k = 0; k < 40; k++) { const m = (a + b) / 2; if (cabe(m)) b = m; else a = m; }
    const s = cabe(b);
    return { d: b, pivote: obj.clone().addScaledVector(ex, s[0]).addScaledVector(ey, s[1]) };
  };
  const colocar = (nombre, mk = marcoLibre()) => {
    const v = VISTAS[nombre];
    if (!v.ajuste) return { pos: v.cam.clone(), obj: v.obj.clone() };
    const dir = v.cam.clone().sub(v.obj).normalize();
    const r = encuadrar(dir, v.obj, puntosVista(v), true, mk);
    if (!r) return { pos: v.cam.clone(), obj: v.obj.clone() };
    controles.maxDistance = Math.max(420, r.d * 1.3);
    return { pos: r.pivote.clone().addScaledVector(dir, r.d), obj: r.pivote };
  };
  let vista = null, tocado = false, marco = null, alto = raiz.clientHeight;
  const destino = { pos: new THREE.Vector3(), obj: new THREE.Vector3() };

  // tamaño
  const ajustar = () => {
    const w = raiz.clientWidth, h = raiz.clientHeight;
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    composer.setPixelRatio(pr);
    camara.aspect = w / h;
    camara.updateProjectionMatrix();
    alto = h;
    if (!vista) return;
    const mk = marcoLibre();
    const igual = marco && mk.w === marco.w && mk.h === marco.h && mk.arriba === marco.arriba && mk.abajo === marco.abajo;
    if (!igual && VISTAS[vista].ajuste) {
      if (!tocado) {
        // sin mano del usuario: se vuelve a encuadrar (o se corrige el destino de la transición en curso)
        const dst = colocar(vista, mk); destino.pos.copy(dst.pos); destino.obj.copy(dst.obj);
        if (!anim.has('camara')) { camara.position.copy(dst.pos); controles.target.copy(dst.obj); }
      } else if (marco) {
        // con zoom manual: se conserva la proporción respecto al encuadre completo
        const dir = camara.position.clone().sub(controles.target), dist = dir.length(); dir.normalize();
        const pts = puntosVista(VISTAS[vista]);
        const d0 = encuadrar(dir, controles.target, pts, false, marco), d1 = encuadrar(dir, controles.target, pts, false, mk);
        if (d0 && d1) { camara.position.copy(controles.target).addScaledVector(dir, dist * d1.d / d0.d); controles.maxDistance = Math.max(controles.maxDistance, d1.d * 1.3); }
      }
    }
    marco = mk;
  };

  // ---------------------------------------------------------------- acciones
  // cada animación vive en un canal: una nueva en el mismo canal sustituye a la vieja (sin su «fin»)
  const sonido = new Sonido();
  const anim = new Map();
  const animar = (canal, dur, fn, fin) => anim.set(canal, { t0: performance.now(), dur, fn, fin });
  const ALAS_MS = 8000; // plegado completo, automático o manual: 8 s exactos
  let alas = 0, alasDestino = 0; // 0 = planas (espacio), 1 = arriba 25° (atmósfera)
  const ponerAlas = (k) => {
    alas = k;
    const a = THREE.MathUtils.degToRad(25) * k;
    if (winglets.izq) winglets.izq.rotation.x = a;
    if (winglets.der) winglets.der.rotation.x = -a;
    for (const l of labios) l.morphTargetInfluences[0] = k;   // el labio flexible se curva con ellos
    sombra();                                    // la geometría se mueve: el mapa solar se rehace
  };
  const moverAlas = (a) => {
    if (a === alasDestino) return;
    alasDestino = a;
    const de = alas, b = raiz.querySelector('[data-accion="atmosfera"]'); if (b) b.setAttribute('aria-pressed', a === 1);
    animar('alas', Math.max(400, ALAS_MS * Math.abs(a - de)), (x) => ponerAlas(de + (a - de) * ease(x)), () => sonido.clic());
  };
  // rampas de las tomas: abiertas en atmósfera, selladas en el espacio y con el cohete marciano
  let tomas = 0;
  const moverTomas = (a) => {
    const de = tomas;
    if (a === de || !rampas.length) return;
    animar('tomas', 2400, (x) => {
      tomas = de + (a - de) * ease(x);
      for (const r of rampas) r.rotation.z = THREE.MathUtils.degToRad((pivotes._rampas || {})[r.name] || 0) * tomas;
      sombra();
    });
  };
  let ranuraNivel = 0;            // 0 reposo … 1 ventanas de los láseres encendidas
  let modoActual = 'apagados';
  const vistos = new Set();
  const esFusion = (m) => !!MODOS[m].fus;
  const fundir = (nombre, a, dur) => {
    const g = gruposChorro[nombre], de = g.userData.nivel;
    if (a > 0) g.visible = true;
    animar('chorro:' + nombre, dur, (x) => { g.userData.nivel = de + (a - de) * suave(x); }, () => { if (a === 0) g.visible = false; });
  };
  const ponerModo = (nombre) => {
    if (!MODOS[nombre] || nombre === modoActual) return;
    const antes = modoActual; modoActual = nombre;
    raiz.querySelectorAll('[data-modo]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.modo === nombre));
    fundir(antes, 0, 900);
    const M = MODOS[nombre];
    if (esFusion(nombre) && !esFusion(antes)) {
      // antes de la primera perla, la luz corre por la ranura de los láseres
      sonido.acordeLa();
      UI.uFrente.value = 0;
      animar('ranura', 1600, (x) => { UI.uFrente.value = 0.02 + 1.04 * suave(x); ranuraNivel = Math.min(1, x * 1.4); });
      // la espera vive en el canal del chorro: si cambia el modo, la sustituye el apagado
      animar('chorro:' + nombre, 1200, () => {}, () => fundir(nombre, 1, 1400));
    } else {
      if (!esFusion(nombre)) { const de = ranuraNivel; animar('ranura', 1500, (x) => { ranuraNivel = de * (1 - suave(x)); }); }
      if (nombre !== 'apagados') fundir(nombre, 1, 1200);
    }
    if (M.alas !== null && M.alas !== undefined) moverAlas(M.alas);
    if (M.tomas !== null && M.tomas !== undefined) moverTomas(M.tomas);
    const fam = esFusion(nombre) ? 'fusion' : nombre === 'apagados' ? null : 'aire';
    if (fam && !vistos.has(fam)) { vistos.add(fam); irA(fam); }
  };
  raiz.querySelectorAll('[data-modo]').forEach((b) => b.addEventListener('click', () => ponerModo(b.dataset.modo)));
  const acciones = {
    atmosfera() { moverAlas(alasDestino >= 0.5 ? 0 : 1); },
    saludo() { animar('saludo', 3200, (x) => { U.uSaludo.value = -6 + 124 * x; }, () => { U.uSaludo.value = -50; }); },
    cotas(btn) { cotas.visible = !cotas.visible; raiz.classList.toggle('ver-cotas', cotas.visible); btn.setAttribute('aria-pressed', cotas.visible); },
    sonido(btn) { sonido.activo = !sonido.activo; btn.setAttribute('aria-pressed', sonido.activo); btn.setAttribute('aria-label', sonido.activo ? T('Silenciar', 'Mute') : T('Activar sonido', 'Turn sound on')); },
  };
  raiz.querySelectorAll('[data-accion]').forEach((b) => b.addEventListener('click', () => acciones[b.dataset.accion]?.(b)));

  // vistas con transición suave; las completas se encuadran por la silueta y el área libre
  function irA(nombre, ya) {
    const v = VISTAS[nombre]; if (!v) return;
    vista = nombre; tocado = false;
    const mk = marcoLibre(); marco = mk;
    const dst = colocar(nombre, mk); destino.pos.copy(dst.pos); destino.obj.copy(dst.obj);
    raiz.querySelectorAll('[data-vista]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.vista === nombre));
    if (ya) { anim.delete('camara'); camara.position.copy(destino.pos); controles.target.copy(destino.obj); controles.update(); return; }
    const c0 = camara.position.clone(), t0 = controles.target.clone();
    animar('camara', 1600, (x) => { const e = ease(x); camara.position.lerpVectors(c0, destino.pos, e); controles.target.lerpVectors(t0, destino.obj, e); });
  }
  raiz.querySelectorAll('[data-vista]').forEach((b) => b.addEventListener('click', () => irA(b.dataset.vista)));
  // la mano del usuario manda: se corta la transición y no se vuelve a encuadrar solo
  controles.addEventListener('start', () => { tocado = true; anim.delete('camara'); });
  new ResizeObserver(ajustar).observe(raiz);
  ajustar();
  irA('heroe', true);

  // ---------------------------------------------------------------- ciclo
  let visible = true, ultimo = performance.now(), acum = 0, cuadros = 0, holgura = 0, calentar = Infinity;
  new IntersectionObserver((e) => { visible = e[0].isIntersecting; }, { threshold: 0.01 }).observe(raiz);
  const reloj0 = performance.now();

  // ---------------------------------------------------------------- detalle cercano (LOD)
  // aurelia-cerca.glb, si existe: mallas «X_Cerca» que sustituyen a «X» al pasar de 100 px de diámetro (vuelven bajo 75)
  const pares = [];
  const cargarCerca = async () => {
    try {
      const url = base + 'aurelia-cerca.glb';
      const r = await fetch(url, { method: 'HEAD' });
      if (!r.ok || /text\/html/.test(r.headers.get('content-type') || '')) return;
      const g = await gltfL.loadAsync(url);
      g.scene.updateMatrixWorld(true);
      const finos = [];
      g.scene.traverse((o) => { if (o.name.endsWith('_Cerca') && !(o.parent && o.parent.name.endsWith('_Cerca'))) finos.push(o); });
      for (const fino of finos) {
        const basico = nave.getObjectByName(fino.name.slice(0, -6));
        if (!basico || !basico.parent) continue;
        fino.traverse(vestir);
        // relación fija con la pieza básica en reposo: si la básica se mueve (winglets), el detalle la sigue
        const rel = new THREE.Matrix4().copy(basico.userData.reposo || basico.matrix).invert()
          .multiply(new THREE.Matrix4().copy(basico.parent.matrixWorld).invert()).multiply(fino.matrixWorld);
        fino.removeFromParent();
        fino.matrixAutoUpdate = false; fino.visible = false;
        basico.parent.add(fino);
        const esfera = new THREE.Box3().setFromObject(basico).getBoundingSphere(new THREE.Sphere());
        pares.push({ basico, fino, rel, c: basico.worldToLocal(esfera.center.clone()), r: esfera.radius, cerca: false });
      }
    } catch (e) { /* sin detalle cercano: la nave básica basta */ }
  };
  const revisarLOD = () => {
    if (!pares.length) return;
    const tv = Math.tan(camara.fov * GR / 2);
    for (const p of pares) {
      p.basico.updateMatrix();
      p.fino.matrix.multiplyMatrices(p.basico.matrix, p.rel); p.fino.matrixWorldNeedsUpdate = true;
      v3.copy(p.c).applyMatrix4(p.basico.matrixWorld);
      const px = (p.r * alto) / (Math.max(0.01, v3.distanceTo(camara.position)) * tv);
      const cerca = p.cerca ? px > 75 : px > 100;
      if (cerca !== p.cerca) { p.cerca = cerca; p.fino.visible = cerca; p.basico.visible = !cerca; sombra(); }
    }
  };

  const ciclo = (ahora) => {
    requestAnimationFrame(ciclo);
    if (!visible || document.hidden) { ultimo = ahora; return; }
    const dt = ahora - ultimo; ultimo = ahora;
    for (const [k, a] of anim) {
      const x = Math.min(1, (ahora - a.t0) / a.dur);
      a.fn(x);
      if (x >= 1) { if (anim.get(k) === a) anim.delete(k); a.fin && a.fin(); }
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
    revisarLOD();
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
  // el detalle cercano llega después, sin estorbar el primer cuadro
  if (window.requestIdleCallback) requestIdleCallback(cargarCerca, { timeout: 4000 }); else setTimeout(cargarCerca, 1500);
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
