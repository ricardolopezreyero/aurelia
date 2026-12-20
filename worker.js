// RLR · AURELIA-300 — Ricardo López Reyero
// 1. Idioma: quien llega a una página en español sin haber elegido idioma y cuyo
//    navegador no está en español, va a la versión en inglés. Si ya eligió (cookie
//    «idioma», la pone el botón ES/EN), se respeta siempre. Los robots y las vistas
//    previas de ligas no se mueven.
// 2. Dirección única: las variantes .html, con diagonal final o index.html responden 301 a la ruta limpia.
// 3. Video: los archivos estáticos de Workers no responden a «Range»; Safari y el
//    iPhone no reproducen un video sin respuestas 206, y sin ellas no se puede saltar
//    a un momento del tráiler. Aquí se corta el rango de /video/*.
import MAPA from "./mapa_idiomas.json";

const ES_EN = MAPA.es_en;
const EN_ES = Object.fromEntries(Object.entries(ES_EN).map(([a, b]) => [b, a]));
const ROBOT = /bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|telegram|discord|embedly|pinterest|vkshare|skype|lighthouse|headless/i;

function normal(p) {
  p = p.replace(/\/index\.html$/, "/").replace(/\.html$/, "");
  if (p === "/en") return "/en/";
  if (p.length > 1 && p.endsWith("/") && p !== "/en/") p = p.slice(0, -1);
  return p;
}

function prefiereIngles(al) {
  if (!al) return false;
  const tags = al.split(",").map((x) => {
    const [t, ...ps] = x.trim().toLowerCase().split(";");
    const q = ps.map((y) => y.trim()).find((y) => y.startsWith("q="));
    return { t, q: q ? parseFloat(q.slice(2)) || 0 : 1 };
  }).filter((x) => x.t && x.t !== "*").sort((a, b) => b.q - a.q);
  return tags.length > 0 && !tags[0].t.startsWith("es");
}

function ir(url, ruta) {
  const destino = new URL(ruta + url.search, url.origin);
  return new Response(null, {
    status: 302,
    headers: { Location: destino.toString(), "Cache-Control": "private, no-store", Vary: "Accept-Language, Cookie" },
  });
}

async function video(request, env, url) {
  const base = await env.ASSETS.fetch(new Request(url.toString(), { method: "GET" }));
  if (!base.ok) return base;
  const h = new Headers(base.headers);
  h.set("Accept-Ranges", "bytes");
  h.set("Cache-Control", "public, max-age=86400");
  const rango = request.headers.get("Range");
  if (!rango) return new Response(request.method === "HEAD" ? null : base.body, { status: 200, headers: h });

  const datos = await base.arrayBuffer();
  const total = datos.byteLength;
  const m = /^bytes=(\d*)-(\d*)$/.exec(rango.trim());
  let ini, fin;
  if (m && m[1] !== "") {
    ini = +m[1];
    fin = m[2] !== "" ? Math.min(+m[2], total - 1) : total - 1;
  } else if (m && m[2] !== "") {
    ini = Math.max(0, total - +m[2]);
    fin = total - 1;
  }
  if (ini === undefined || ini > fin || ini >= total) {
    h.set("Content-Range", `bytes */${total}`);
    h.delete("Content-Length");
    return new Response(null, { status: 416, headers: h });
  }
  h.set("Content-Range", `bytes ${ini}-${fin}/${total}`);
  h.set("Content-Length", String(fin - ini + 1));
  return new Response(request.method === "HEAD" ? null : datos.slice(ini, fin + 1), { status: 206, headers: h });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith("/video/")) return video(request, env, url);

    const p = normal(url.pathname);
    const esEs = p in ES_EN, esEn = p in EN_ES;
    // Una sola dirección por página, para siempre: /mision.html, /mision/ y /index.html van con 301 a la forma limpia.
    if ((esEs || esEn) && url.pathname !== p) {
      return new Response(null, { status: 301, headers: { Location: new URL(p + url.search, url.origin).toString(), "Cache-Control": "public, max-age=86400" } });
    }
    if ((esEs || esEn) && (request.method === "GET" || request.method === "HEAD")) {
      const galleta = /(?:^|;\s*)idioma=(es|en)\b/.exec(request.headers.get("Cookie") || "");
      let quiere = galleta ? galleta[1] : null;
      if (!quiere && esEs && !ROBOT.test(request.headers.get("User-Agent") || "")) {
        quiere = prefiereIngles(request.headers.get("Accept-Language")) ? "en" : null;
      }
      if (quiere === "en" && esEs) return ir(url, ES_EN[p]);
      if (quiere === "es" && esEn) return ir(url, EN_ES[p]);
      const r = await env.ASSETS.fetch(request);
      const h = new Headers(r.headers);
      h.append("Vary", "Accept-Language, Cookie");
      h.set("Content-Language", esEn ? "en" : "es-MX");
      return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
    }
    return env.ASSETS.fetch(request);
  },
};
