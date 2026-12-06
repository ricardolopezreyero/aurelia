// RLR · AURELIA-300 · Ricardo López Reyero
(() => {
  "use strict";
  const _RLR = "Ricardo López Reyero";
  const _k = "EYE", _rev = 181218;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const num = (n, d = 0) => n.toLocaleString("es-MX", { minimumFractionDigits: d, maximumFractionDigits: d });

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
  const ligas = new Map($$(".menu a").map((a) => [a.getAttribute("href").slice(1), a]));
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
      $("#c-horas").textContent = num(t / 3600, 0) + " horas";
      $("#c-vel").textContent = num(v / 1000, 0);
      $("#c-luz").textContent = num(v / c * 100, 2) + " % de la velocidad de la luz";
    };
    dist.addEventListener("input", calc);
    calc();
  }

  // ------------------------------------------------ corte de cubiertas
  const corte = $("[data-corte]");
  if (corte) {
    const lienzo = $("[data-corte-svg]", corte), info = $("[data-corte-info]", corte);
    fetch("/img/corte.svg").then((r) => r.text()).then((txt) => {
      lienzo.innerHTML = txt;
      const cubs = $$("rect.cub", lienzo);
      const elegir = (r) => {
        cubs.forEach((x) => x.classList.toggle("activa", x === r));
        $(".n", info).textContent = "Cubierta " + r.dataset.n;
        $("b", info).textContent = r.dataset.nombre;
        $("p", info).textContent = r.dataset.texto;
      };
      cubs.forEach((r) => {
        r.setAttribute("tabindex", "0");
        r.setAttribute("role", "button");
        r.setAttribute("aria-label", "Cubierta " + r.dataset.n + ": " + r.dataset.nombre);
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
    fetch("/img/renders.json").then((r) => r.json()).then((j) => { datos = j; }).catch(() => {});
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
      desc.textContent = `⬇ Descargar ${ext.toUpperCase()} en alta${mb}`;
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
    b.textContent = "Copiado"; b.classList.add("copiado");
    setTimeout(() => { b.textContent = antes; b.classList.remove("copiado"); }, 1800);
  }));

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
