// RLR · AURELIA-300 · visor de la galería · Ricardo López Reyero
// Cielo de estrellas en las secciones y en el visor; al cambiar de imagen, un salto
// hiperespacial y la imagen que emerge. Pantalla completa, presentación, tira de
// miniaturas, descarga en alta y liga directa a cada imagen (#ver/<id>).
(() => {
  "use strict";
  const _RLR = "Ricardo López Reyero";
  const _k = "EYE", _rev = 181218;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const L = (document.documentElement.lang || "es").slice(0, 2);
  const DIC = window.AURELIA_I18N || {};
  const T = (es, en) => (L === "es" ? es : L === "en" ? en : DIC[es] ?? en);
  const QUIETO = matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.documentElement.classList.add("js-visor");

  // ------------------------------------------------ cielo de estrellas (túnel suave en 3D)
  const TONOS = ["255,255,255", "255,246,230", "214,228,255", "255,228,196", "200,240,236"];
  class Cielo {
    constructor(lienzo, { n = 700, vel = 0.02 } = {}) {
      this.c = lienzo; this.g = lienzo.getContext("2d"); this.n = n; this.vel = vel;
      this.empuje = 0; this.mx = 0; this.my = 0; this.tmx = 0; this.tmy = 0; this.t = 0; this.activo = false;
      this.medir();
      if (n === "auto") n = Math.min(1500, Math.max(250, Math.round(this.c.clientWidth * this.c.clientHeight / 1900)));
      this.s = Array.from({ length: n }, () => this.estrella());
      addEventListener("resize", () => { this.medir(); if (!this.activo) this.pintar(0); });
    }
    medir() {
      const r = Math.min(window.devicePixelRatio || 1, 1.5);
      this.r = r;
      this.w = this.c.width = Math.max(1, Math.round(this.c.clientWidth * r));
      this.h = this.c.height = Math.max(1, Math.round(this.c.clientHeight * r));
    }
    estrella(z) {
      const e = { x: (Math.random() * 2 - 1) * 1.6, y: (Math.random() * 2 - 1) * 1.6, z: z ?? (0.05 + Math.random() * 0.95),
        c: TONOS[(Math.random() * TONOS.length) | 0], f: 0.5 + Math.random() * 2.5, ph: Math.random() * 6.283 };
      e.pz = e.z;
      return e;
    }
    saltar(f = 1) { if (!QUIETO) this.empuje = Math.max(this.empuje, f); }
    pintar(dt) {
      const { g, w, h } = this;
      g.clearRect(0, 0, w, h);
      this.mx += (this.tmx - this.mx) * 0.05; this.my += (this.tmy - this.my) * 0.05;
      const cx = w / 2 - this.mx * w * 0.025, cy = h / 2 - this.my * h * 0.025, fov = Math.max(w, h) * 0.3;
      const v = QUIETO ? 0 : this.vel + this.empuje * 1.5;
      this.empuje *= Math.pow(0.93, dt * 60);
      if (this.empuje < 0.01) this.empuje = 0;
      this.t += dt;
      const raya = this.empuje > 0.06;
      g.lineCap = "round";
      for (let i = 0; i < this.s.length; i++) {
        let e = this.s[i];
        e.pz = e.z; e.z -= v * dt;
        if (e.z <= 0.03) { e = this.s[i] = this.estrella(1); continue; }
        const sx = cx + (e.x / e.z) * fov, sy = cy + (e.y / e.z) * fov;
        if (sx < -40 || sx > w + 40 || sy < -40 || sy > h + 40) { if (v > 0) this.s[i] = this.estrella(1); continue; }
        const k = 1 - e.z, tam = (0.5 + k * k * 1.9) * this.r;
        const a = Math.min(1, 0.32 + k * 0.95) * (0.72 + 0.28 * Math.sin(this.t * e.f + e.ph));
        if (raya) {
          const px = cx + (e.x / e.pz) * fov, py = cy + (e.y / e.pz) * fov;
          g.strokeStyle = `rgba(${e.c},${a})`; g.lineWidth = tam * 1.4;
          g.beginPath(); g.moveTo(px, py); g.lineTo(sx, sy); g.stroke();
        } else {
          g.fillStyle = `rgba(${e.c},${a})`;
          g.beginPath(); g.arc(sx, sy, tam, 0, 6.283); g.fill();
        }
      }
    }
    iniciar() {
      if (this.activo) return;
      this.activo = true;
      let ant = performance.now();
      const paso = (t) => {
        if (!this.activo) return;
        const dt = Math.min(0.05, (t - ant) / 1000); ant = t;
        this.pintar(dt);
        requestAnimationFrame(paso);
      };
      requestAnimationFrame(paso);
    }
    parar() { this.activo = false; }
  }

  // ------------------------------------------------ cielos de las secciones de la galería
  const cielos = [];
  $$(".cosmos [data-cielo]").forEach((c) => {
    const cielo = new Cielo(c, { n: "auto", vel: 0.012 });
    cielos.push(cielo);
    if (QUIETO || !("IntersectionObserver" in window)) { cielo.pintar(0); return; }
    new IntersectionObserver((es) => es.forEach((e) => (e.isIntersecting ? cielo.iniciar() : cielo.parar()))).observe(c);
  });
  addEventListener("pointermove", (e) => {
    const x = e.clientX / innerWidth * 2 - 1, y = e.clientY / innerHeight * 2 - 1;
    cielos.forEach((c) => { c.tmx = x; c.tmy = y; });
  }, { passive: true });

  // ------------------------------------------------ tarjetas: aparecen escalonadas, se inclinan y brillan
  const tarjetas = $$(".cosmos .galeria button");
  if ("IntersectionObserver" in window && !QUIETO) {
    const io = new IntersectionObserver((es) => {
      let n = 0;
      es.forEach((e) => {
        if (!e.isIntersecting) return;
        io.unobserve(e.target);
        const b = e.target;
        setTimeout(() => b.classList.add("visto"), 85 * n++);
      });
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.1 });
    tarjetas.forEach((b) => io.observe(b));
  } else tarjetas.forEach((b) => b.classList.add("visto"));
  if (matchMedia("(hover: hover)").matches && !QUIETO) tarjetas.forEach((b) => {
    b.addEventListener("pointermove", (e) => {
      const r = b.getBoundingClientRect();
      const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
      b.style.setProperty("--ry", `${((px - 0.5) * 7).toFixed(2)}deg`);
      b.style.setProperty("--rx", `${((0.5 - py) * 6).toFixed(2)}deg`);
      b.style.setProperty("--mx", `${(px * 100).toFixed(1)}%`);
      b.style.setProperty("--my", `${(py * 100).toFixed(1)}%`);
      b.classList.add("inclinado");
    });
    b.addEventListener("pointerleave", () => {
      b.style.removeProperty("--rx"); b.style.removeProperty("--ry");
      b.classList.remove("inclinado");
    });
  });

  // ------------------------------------------------ visor
  const visor = $("[data-visor]");
  if (!visor) return;
  const grupos = {};
  $$("[data-galeria]").forEach((g, n) => { grupos[g.dataset.galeria || `g${n}`] = $$("[data-foto]", g); });
  let datos = {};
  const listos = fetch(L === "es" ? "/img/renders.json" : `/img/renders-${L}.json`)
    .then((r) => r.json()).then((j) => { datos = j; }).catch(() => {});

  const el = (k) => $(`[data-visor-${k}]`, visor);
  const img = el("img"), escena = el("escena"), num = el("num"), tit = el("tit"), etiqueta = el("etiqueta");
  const tira = el("tira"), barra = el("barra"), desc = el("descarga"), mb = el("mb"), aviso = el("aviso");
  const bPlay = el("play"), bPantalla = el("pantalla"), bCompartir = el("compartir");
  const cielo = new Cielo(el("cielo"), { n: 1100, vel: 0.03 });
  const DUR = 7000;
  let grupo = [], i = 0, play = false, reloj = 0, quietoT = 0, avisoT = 0, abierto = false, previo = null, hashAntes = "", turno = 0;

  const limpio = (s) => s.replace(/[\\/:*?"<>|]/g, "").trim();
  const dos = (n) => String(n).padStart(2, "0");
  const espera = (ms) => new Promise((r) => setTimeout(r, ms));
  const info = (b) => {
    const id = b.dataset.foto, d = datos[id] || {};
    return { id, d, titulo: d.titulo || $("span", b).textContent, mini: $("img", b).getAttribute("src") };
  };
  const ruta = (id, d) => `/img/${id}-${d.anchos && d.anchos.length ? Math.max(...d.anchos) : 2560}.webp`;
  const precargar = (k) => { if (!grupo.length) return; const { id, d } = info(grupo[(k + grupo.length) % grupo.length]); new Image().src = ruta(id, d); };

  function armarTira() {
    tira.textContent = "";
    grupo.forEach((b, k) => {
      const m = document.createElement("button");
      m.type = "button"; m.className = "estelar-mini";
      m.setAttribute("aria-label", info(b).titulo);
      const im = document.createElement("img");
      im.src = info(b).mini; im.alt = ""; im.loading = "lazy";
      m.appendChild(im);
      m.addEventListener("click", () => ir(k));
      tira.appendChild(m);
    });
  }

  async function ir(k, saltar = true) {
    if (!grupo.length) return;
    i = (k + grupo.length) % grupo.length;
    const mio = ++turno;
    const { id, d, titulo } = info(grupo[i]);
    num.textContent = `${dos(i + 1)} / ${dos(grupo.length)}`;
    tit.textContent = titulo;
    etiqueta.textContent = id.startsWith("mj-")
      ? T("Interpretación artística con Midjourney v9", "Artistic interpretation with Midjourney v9")
      : d.foto === false ? T("Plano del modelo 3D", "3D model drawing") : T("Render del modelo 3D", "3D model render");
    const ext = d.foto === false ? "png" : "jpg";
    desc.href = `/img/${id}-full.${ext}`;
    desc.setAttribute("download", `AURELIA-300 · ${limpio(titulo)} · ${d.fecha || "2026-12-06"}.${ext}`);
    mb.textContent = d.mb ? `${ext.toUpperCase()} · ${d.mb} MB` : ext.toUpperCase();
    $$(".estelar-mini", tira).forEach((m, n) => {
      m.classList.toggle("actual", n === i);
      if (n === i) m.setAttribute("aria-current", "true"); else m.removeAttribute("aria-current");
    });
    const actual = $$(".estelar-mini", tira)[i];
    if (actual) tira.scrollTo({ left: actual.offsetLeft - tira.clientWidth / 2 + actual.clientWidth / 2, behavior: QUIETO ? "auto" : "smooth" });
    history.replaceState(null, "", `#ver/${id}`);
    if (saltar) cielo.saltar();
    clearTimeout(reloj);
    const habia = !!img.getAttribute("src");
    img.classList.remove("entra");
    if (habia) img.classList.add("sale");
    const nueva = new Image();
    nueva.src = ruta(id, d);
    try { await Promise.all([nueva.decode(), espera(habia && !QUIETO ? 360 : 0)]); } catch (e) { /* se muestra igual */ }
    if (mio !== turno) return;
    img.src = nueva.src; img.alt = titulo;
    img.classList.remove("sale"); void img.offsetWidth; img.classList.add("entra");
    precargar(i + 1); precargar(i - 1);
    if (play) correr();
  }

  function correr() {
    clearTimeout(reloj);
    barra.style.transition = "none"; barra.style.transform = "scaleX(0)"; void barra.offsetWidth;
    if (!play) return;
    barra.style.transition = `transform ${DUR}ms linear`; barra.style.transform = "scaleX(1)";
    reloj = setTimeout(() => ir(i + 1), DUR);
  }
  function presentar(v = !play) {
    play = v;
    bPlay.setAttribute("aria-pressed", String(play));
    el("play-txt").textContent = play ? T("Pausa", "Pause") : T("Presentación", "Slideshow");
    visor.classList.toggle("presentando", play);
    correr();
  }

  const puedePantalla = !!(visor.requestFullscreen || visor.webkitRequestFullscreen);
  if (!puedePantalla) bPantalla.hidden = true;
  const enPantalla = () => (document.fullscreenElement || document.webkitFullscreenElement) === visor;
  function pantalla(v = !enPantalla()) {
    try {
      if (v && !enPantalla()) {
        const p = (visor.requestFullscreen || visor.webkitRequestFullscreen).call(visor);
        if (p && p.catch) p.catch(() => {});
      } else if (!v && enPantalla()) {
        const p = (document.exitFullscreen || document.webkitExitFullscreen).call(document);
        if (p && p.catch) p.catch(() => {});
      }
    } catch (e) { /* sin pantalla completa: el visor ya ocupa toda la ventana */ }
  }
  const alCambiarPantalla = () => {
    const si = enPantalla();
    bPantalla.setAttribute("aria-pressed", String(si));
    el("pantalla-txt").textContent = si ? T("Salir de pantalla completa", "Exit full screen") : T("Pantalla completa", "Full screen");
    setTimeout(() => cielo.medir(), 60);
  };
  document.addEventListener("fullscreenchange", alCambiarPantalla);
  document.addEventListener("webkitfullscreenchange", alCambiarPantalla);

  function despertar() {
    visor.classList.remove("quieto");
    clearTimeout(quietoT);
    quietoT = setTimeout(() => {
      if (abierto && !$(".estelar-barra:hover, .estelar-pie:hover, .estelar-flecha:hover", visor)) visor.classList.add("quieto");
    }, 2600);
  }
  function avisar(t) {
    aviso.textContent = t; aviso.classList.add("ver");
    clearTimeout(avisoT); avisoT = setTimeout(() => aviso.classList.remove("ver"), 1800);
  }

  async function abrir(nombre, k, { completa = false, auto = false } = {}) {
    grupo = grupos[nombre] || [];
    if (!grupo.length) return;
    if (!abierto) {
      previo = document.activeElement;
      hashAntes = location.hash.startsWith("#ver/") ? "" : location.hash;
    }
    abierto = true;
    visor.hidden = false;
    document.documentElement.classList.add("visor-abierto");
    if (completa) pantalla(true);
    requestAnimationFrame(() => visor.classList.add("abierto"));
    cielo.medir(); cielo.iniciar(); cielo.saltar(1.4);
    el("cerrar").focus({ preventScroll: true });
    despertar();
    await listos;
    armarTira();
    img.removeAttribute("src");
    presentar(auto);
    ir(k, false);
  }
  function cerrar() {
    pantalla(false);
    presentar(false);
    abierto = false;
    visor.classList.remove("abierto", "quieto");
    document.documentElement.classList.remove("visor-abierto");
    history.replaceState(null, "", location.pathname + location.search + hashAntes);
    setTimeout(() => { if (!abierto) { visor.hidden = true; cielo.parar(); img.removeAttribute("src"); img.className = ""; } }, 450);
    if (previo && previo.focus) previo.focus({ preventScroll: true });
  }

  // tarjetas y botones de presentación
  Object.entries(grupos).forEach(([nombre, bs]) => bs.forEach((b, k) => b.addEventListener("click", () => abrir(nombre, k))));
  $$("[data-visor-abrir]").forEach((b) => b.addEventListener("click", () => abrir(b.dataset.visorAbrir, 0, { completa: true, auto: true })));

  // controles
  el("cerrar").addEventListener("click", cerrar);
  el("ant").addEventListener("click", () => { ir(i - 1); despertar(); });
  el("sig").addEventListener("click", () => { ir(i + 1); despertar(); });
  bPlay.addEventListener("click", () => { presentar(); avisar(play ? T("Presentación: una imagen cada 7 segundos", "Slideshow: one image every 7 seconds") : T("Presentación en pausa", "Slideshow paused")); });
  bPantalla.addEventListener("click", () => pantalla());
  bCompartir.addEventListener("click", async () => {
    const { id, titulo } = info(grupo[i]);
    const url = `${location.origin}${location.pathname}#ver/${id}`;
    try {
      if (navigator.share) { await navigator.share({ title: `AURELIA-300 · ${titulo}`, url }); return; }
      await navigator.clipboard.writeText(url);
      avisar(T("Liga copiada", "Link copied"));
    } catch (e) { /* cancelado */ }
  });
  desc.addEventListener("click", () => avisar(T("Descargando en alta resolución…", "Downloading full resolution…")));

  document.addEventListener("keydown", (e) => {
    if (!abierto) return;
    const k = e.key;
    if (k === "Escape") { e.preventDefault(); cerrar(); }
    else if (k === "ArrowRight") { e.preventDefault(); ir(i + 1); despertar(); }
    else if (k === "ArrowLeft") { e.preventDefault(); ir(i - 1); despertar(); }
    else if (k === " " || k === "Spacebar") { e.preventDefault(); presentar(); despertar(); }
    else if ((k === "f" || k === "F") && !e.metaKey && !e.ctrlKey) { e.preventDefault(); pantalla(); }
    else if (k === "Tab") {
      const f = $$("button:not([hidden]), a[href]", visor).filter((x) => x.offsetParent !== null);
      if (!f.length) return;
      const a = f.indexOf(document.activeElement);
      if (e.shiftKey && a <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && a === f.length - 1) { e.preventDefault(); f[0].focus(); }
    }
  });
  visor.addEventListener("pointermove", (e) => {
    cielo.tmx = e.clientX / innerWidth * 2 - 1; cielo.tmy = e.clientY / innerHeight * 2 - 1;
    despertar();
  }, { passive: true });
  visor.addEventListener("pointerdown", despertar, { passive: true });

  // deslizar con el dedo; tocar fuera de la imagen cierra
  let x0 = null, y0 = 0;
  let dormido = false;
  escena.addEventListener("pointerdown", (e) => { x0 = e.clientX; y0 = e.clientY; dormido = visor.classList.contains("quieto"); }, { capture: true });
  escena.addEventListener("pointerup", (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0, dy = e.clientY - y0;
    x0 = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) ir(i + (dx < 0 ? 1 : -1));
    else if (Math.abs(dx) < 8 && Math.abs(dy) < 8 && e.target === escena) {
      if (dormido) despertar(); else cerrar();
    }
  });

  // liga directa: /galeria#ver/mj-orbita
  const desdeLiga = () => {
    const m = location.hash.match(/^#ver\/([\w-]+)$/);
    if (!m) return;
    for (const [n, bs] of Object.entries(grupos)) {
      const k = bs.findIndex((b) => b.dataset.foto === m[1]);
      if (k >= 0) { if (abierto && grupo === bs) { if (k !== i) ir(k); } else abrir(n, k); return; }
    }
  };
  addEventListener("hashchange", desdeLiga);
  desdeLiga();
})();
