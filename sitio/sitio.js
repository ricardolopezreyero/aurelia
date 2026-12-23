// RLR · AURELIA-300 · Ricardo López Reyero
(() => {
  "use strict";
  const _RLR = "Ricardo López Reyero";
  const _k = "EYE", _rev = 181218;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  // idioma de la página: es (base), en, pt, fr, de, ja, zh; los nuevos traen su diccionario en window.AURELIA_I18N
  const L = (document.documentElement.lang || "es").slice(0, 2);
  const DIC = window.AURELIA_I18N || {};
  const T = (es, en) => (L === "es" ? es : L === "en" ? en : DIC[es] ?? en);
  const LOCALE = { es: "es-MX", en: "en-US", pt: "pt-BR", fr: "fr-FR", de: "de-DE", ja: "ja-JP", zh: "zh-CN" };
  const enIngles = (ruta) => (L === "es" ? ruta : ruta.replace(/\.(svg|json)$/, `-${L}.$1`));
  const num = (n, d = 0) => n.toLocaleString(LOCALE[L] || "es-MX", { minimumFractionDigits: d, maximumFractionDigits: d });

  // ------------------------------------------------ menú de idiomas: se cierra al tocar fuera o con Esc
  const menuIdiomas = document.querySelectorAll("details.idiomas");
  document.addEventListener("click", (e) => menuIdiomas.forEach((d) => { if (d.open && !d.contains(e.target)) d.open = false; }));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") menuIdiomas.forEach((d) => { if (d.open) { d.open = false; d.querySelector("summary").focus(); } });
  });

  // ------------------------------------------------ idioma: recordar la elección (el Worker la respeta)
  $$("[data-idioma]").forEach((a) => a.addEventListener("click", (e) => {
    const l = a.dataset.idioma;
    document.cookie = `idioma=${l}; path=/; max-age=31536000; samesite=lax; secure`;
    try { localStorage.setItem("aurelia-idioma", l); } catch (x) {}
    if (location.hash && !a.getAttribute("href").includes("#")) { e.preventDefault(); location.href = a.getAttribute("href") + location.hash; }
  }));

  // ------------------------------------------------ tamaño del texto (A− / A+)
  const PASOS = [0.9, 1, 1.15, 1.3, 1.45];
  const CLAVE = "aurelia-tam";
  let paso = 1;
  try { const g = parseInt(localStorage.getItem(CLAVE), 10); if (g >= 0 && g < PASOS.length) paso = g; } catch (e) {}
  const aplicarTam = () => {
    document.documentElement.style.setProperty("--escala", PASOS[paso]);
    $$("[data-tam]").forEach((b) => { b.disabled = (+b.dataset.tam < 0 && paso === 0) || (+b.dataset.tam > 0 && paso === PASOS.length - 1); });
    try { localStorage.setItem(CLAVE, paso); } catch (e) {}
  };
  $$("[data-tam]").forEach((b) => b.addEventListener("click", () => {
    paso = Math.max(0, Math.min(PASOS.length - 1, paso + (+b.dataset.tam)));
    aplicarTam();
  }));
  aplicarTam();

  // ------------------------------------------------ menú: sección actual
  const ligas = new Map($$('.menu a[href^="#"]').map((a) => [a.getAttribute("href").slice(1), a]));
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => {
      es.forEach((e) => {
        if (!e.isIntersecting) return;
        ligas.forEach((a) => a.removeAttribute("aria-current"));
        const a = ligas.get(e.target.id);
        if (a) { a.setAttribute("aria-current", "true"); a.scrollIntoView({ block: "nearest", inline: "nearest" }); }
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    ligas.forEach((_, id) => { const s = document.getElementById(id); if (s) io.observe(s); });
  }

  // ------------------------------------------------ calculadora de la misión (1 g, mitad acelera, mitad frena)
  const dist = $("#dist");
  if (dist) {
    const g = 9.81, c = 299792458;
    const calc = () => {
      const d = +dist.value * 1e9;
      const t = 2 * Math.sqrt(d / g);
      const v = Math.sqrt(d * g);
      $("#dist-o").textContent = dist.value;
      $("#c-dias").textContent = num(t / 86400, 1);
      $("#c-horas").textContent = num(t / 3600, 0) + T(" horas", " hours");
      $("#c-vel").textContent = num(v / 1000, 0);
      $("#c-luz").textContent = num(v / c * 100, 2) + T(" % de la velocidad de la luz", "% of the speed of light");
    };
    dist.addEventListener("input", calc);
    calc();
  }

  // ------------------------------------------------ datos de los motores (motor real, perilla de la perla)
  const datosMotores = fetch("/datos/motores.json").then((r) => r.json()).catch(() => null);
  if (dist) {
    datosMotores.then((M) => {
      if (!M || !M.curva) return;
      const real = () => {
        const d = +dist.value, C = M.curva;
        let i = 0;
        while (i < C.length - 2 && C[i + 1][0] <= d) i++;
        const [d0, a0, t0] = C[i], [d1, a1, t1] = C[i + 1];
        const f = Math.max(0, Math.min(1, (d - d0) / (d1 - d0)));
        $("#c-real").textContent = num(t0 + (t1 - t0) * f, 1);
        $("#c-real-g").textContent = T("a ", "at ") + num(a0 + (a1 - a0) * f, 2) + " g";
      };
      dist.addEventListener("input", real);
      real();
    });
  }

  const dial = $("[data-dial]");
  if (dial) {
    datosMotores.then((M) => {
      if (!M) return;
      const v = $("#dial-v", dial), bots = $$("[data-p]", dial);
      const modos = {
        "2.1": { p: M.perlas.salida, masa: (M.despegue.m_to_t - M.despegue.lh2_t) * 1e3, v: 200 },
        "60": { p: M.perlas.crucero, masa: M.crucero.m0_t * 1e3, v: 5400 },
      };
      let modo = modos["60"];
      const pinta = () => {
        const ve = +v.value * 1e3;
        const P = modo.p.chorro_tw * 1e12;                         // potencia del chorro, los dos motores
        const Ej = P / 2 / modo.p.hz;                              // energía del chorro por pulso y motor
        const m = 2 * Ej / (ve * ve);                              // masa por pulso (kg)
        const nucleo = modo.p.nucleo_mg * 1e-6;
        const hielo = Math.max(0, m - nucleo);
        const diam = Math.cbrt((nucleo / 940 + hielo / 917) * 6 / Math.PI) * 1000;
        const F = 2 * P / ve;
        $("#dial-vo").textContent = num(+v.value, 0);
        const hg = hielo * 1000;
        $("#dial-hielo").textContent = hg < 0.01 ? "0" : num(hg, hg < 1 ? 2 : hg < 10 ? 1 : 0);
        $("#dial-diam").textContent = "Ø " + num(diam, diam < 10 ? 1 : 0) + " mm · " + num(modo.p.hz, 0) + T(" por segundo", " per second");
        $("#dial-f").textContent = num(F / 1e6, F / 1e6 < 10 ? 1 : 0);
        $("#dial-a").textContent = num(F / (modo.masa * 9.81), 2) + T(" g para ", " g for ") + num(modo.masa / 1e3, 0) + " t";
        $("#dial-nucleo").textContent = num(modo.p.nucleo_mg, 0) + " mg" + (modo === modos["60"] ? T(" en crucero", " in cruise") : T(" cerca de la Tierra", " near Earth"));
      };
      bots.forEach((b) => b.addEventListener("click", () => {
        modo = modos[b.dataset.p];
        bots.forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
        v.value = modo.v;
        pinta();
      }));
      v.addEventListener("input", pinta);
      pinta();
    });
  }

  // ------------------------------------------------ cortes técnicos en línea (así usan la tipografía de la página)
  $$("[data-svg]").forEach((el) => {
    fetch(enIngles(el.dataset.svg)).then((r) => r.text()).then((t) => { el.innerHTML = t; }).catch(() => {});
  });

  // ------------------------------------------------ corte de cubiertas
  const corte = $("[data-corte]");
  if (corte) {
    const lienzo = $("[data-corte-svg]", corte), info = $("[data-corte-info]", corte);
    fetch(enIngles("/img/corte.svg")).then((r) => r.text()).then((txt) => {
      lienzo.innerHTML = txt;
      const cubs = $$("rect.cub", lienzo);
      const elegir = (r) => {
        cubs.forEach((x) => x.classList.toggle("activa", x === r));
        $(".n", info).textContent = T("Cubierta ", "Deck ") + r.dataset.n;
        $("b", info).textContent = r.dataset.nombre;
        $("p", info).textContent = r.dataset.texto;
      };
      cubs.forEach((r) => {
        r.setAttribute("tabindex", "0");
        r.setAttribute("role", "button");
        r.setAttribute("aria-label", T("Cubierta ", "Deck ") + r.dataset.n + ": " + r.dataset.nombre);
        r.addEventListener("click", () => elegir(r));
        r.addEventListener("mouseenter", () => elegir(r));
        r.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); elegir(r); } });
      });
    }).catch(() => {});
  }

  // ------------------------------------------------ galería con caja de luz y descarga en alta
  const caja = $("[data-caja]");
  const fotos = $$("[data-foto]");
  if (caja && fotos.length) {
    let datos = {};
    let actual = -1;
    fetch(enIngles(caja.dataset.datos || "/img/renders.json")).then((r) => r.json()).then((j) => { datos = j; }).catch(() => {});
    const img = $("[data-caja-img]", caja), tit = $("[data-caja-titulo]", caja), desc = $("[data-caja-descarga]", caja);
    const limpio = (s) => s.replace(/[\\/:*?"<>|]/g, "").trim();
    const mostrar = (i) => {
      actual = (i + fotos.length) % fotos.length;
      const b = fotos[actual], id = b.dataset.foto, d = datos[id] || {};
      const titulo = d.titulo || $("span", b).textContent;
      const ancho = (d.anchos && d.anchos.length) ? Math.max(...d.anchos) : 2560;
      img.src = `/img/${id}-${ancho}.webp`;
      img.alt = titulo;
      const ext = d.foto === false ? "png" : "jpg";
      const mb = d.mb ? ` · ${d.mb} MB` : "";
      tit.textContent = titulo;
      desc.href = `/img/${id}-full.${ext}`;
      desc.setAttribute("download", `AURELIA-300 · ${limpio(titulo)} · ${d.fecha || "2026-12-06"}.${ext}`);
      desc.textContent = T(`⬇ Descargar ${ext.toUpperCase()} en alta${mb}`, `⬇ Download full-size ${ext.toUpperCase()}${mb}`);
    };
    fotos.forEach((b, i) => b.addEventListener("click", () => { mostrar(i); caja.showModal(); }));
    $("[data-caja-cerrar]", caja).addEventListener("click", () => caja.close());
    caja.addEventListener("click", (e) => { if (e.target === caja) caja.close(); });
    caja.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") mostrar(actual + 1);
      if (e.key === "ArrowLeft") mostrar(actual - 1);
    });
  }

  // ------------------------------------------------ copiar prompts
  $$("[data-copiar]").forEach((b) => b.addEventListener("click", async () => {
    const t = document.getElementById(b.dataset.copiar).textContent;
    try { await navigator.clipboard.writeText(t); }
    catch (e) {
      const ta = document.createElement("textarea");
      ta.value = t; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove();
    }
    const antes = b.textContent;
    b.textContent = T("Copiado", "Copied"); b.classList.add("copiado");
    setTimeout(() => { b.textContent = antes; b.classList.remove("copiado"); }, 1800);
  }));

  // ------------------------------------------------ tráiler: saltar a cada momento
  document.querySelectorAll("[data-trailer], [data-viaje]").forEach((vid) => {
    const bots = [...vid.closest("section").querySelectorAll(".momentos [data-t]")];
    bots.forEach((b) => b.addEventListener("click", () => {
      vid.preload = "auto";
      const ir = () => { vid.currentTime = +b.dataset.t; vid.play().catch(() => {}); };
      if (vid.readyState >= 1) ir(); else { vid.addEventListener("loadedmetadata", ir, { once: true }); vid.load(); }
    }));
    vid.addEventListener("play", () => document.querySelectorAll("video").forEach((o) => { if (o !== vid) o.pause(); }));
    vid.addEventListener("timeupdate", () => {
      let actual = null;
      bots.forEach((b) => { if (vid.currentTime >= +b.dataset.t - 0.4) actual = b; });
      bots.forEach((b) => b.setAttribute("aria-current", b === actual ? "true" : "false"));
    });
  });

  // ------------------------------------------------ verificación de la maqueta
  const verif = $$("[data-v]");
  if (verif.length) {
    fetch("/imprimir/verificacion.json").then((r) => r.json()).then((j) => {
      verif.forEach((el) => {
        const v = el.dataset.v.split(".").reduce((o, k) => (o == null ? o : o[k]), j);
        if (v == null) return;
        if (Array.isArray(v)) el.textContent = v.map((x) => num(x, x % 1 ? 1 : 0)).join(" × ");
        else if (typeof v === "number") el.textContent = num(v, v % 1 ? (Math.abs(v) < 10 ? 2 : 1) : 0);
        else el.textContent = v;
      });
    }).catch(() => {});
  }
})();
// RLR · fin
