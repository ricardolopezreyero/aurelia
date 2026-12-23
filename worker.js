// RLR · AURELIA-300 — Ricardo López Reyero
// 1. Idioma (siete: es, en, pt, fr, de, ja, zh): quien llega a una página en español sin
//    haber elegido idioma va al primero de los idiomas de su navegador que tenga el sitio;
//    si no tiene ninguno, al inglés. Si ya eligió (cookie «idioma», la pone el menú de
//    idiomas), se respeta siempre. Los robots y las vistas previas de ligas no se mueven.
// 2. Dirección única: las variantes .html, con diagonal final o index.html responden 301 a la ruta limpia.
// 3. Video: los archivos estáticos de Workers no responden a «Range»; Safari y el
//    iPhone no reproducen un video sin respuestas 206, y sin ellas no se puede saltar
//    a un momento del tráiler. Aquí se corta el rango de /video/*.
import MAPA from "./mapa_idiomas.json";

const PAGINAS = MAPA.paginas;                 // clave → { idioma: ruta }
const LANG_HTML = MAPA.idiomas;               // idioma → lang de HTML (es-MX, en, pt-BR…)
const RUTA = {};                              // ruta → [clave, idioma]
for (const [c, m] of Object.entries(PAGINAS)) for (const [l, r] of Object.entries(m)) RUTA[r] = [c, l];
const ROBOT = /bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|telegram|discord|embedly|pinterest|vkshare|skype|lighthouse|headless/i;

function normal(p) {
  p = p.replace(/\/index\.html$/, "/").replace(/\.html$/, "");
  if (!RUTA[p] && RUTA[p + "/"]) return p + "/";
  if (p.length > 1 && p.endsWith("/") && !RUTA[p]) p = p.slice(0, -1);
  return p;
}

// El primer idioma del navegador que tenga el sitio; si no tiene ninguno, inglés.
function preferido(al) {
  if (!al) return null;
  const tags = al.split(",").map((x) => {
    const [t, ...ps] = x.trim().toLowerCase().split(";");
    const q = ps.map((y) => y.trim()).find((y) => y.startsWith("q="));
    return { t, q: q ? parseFloat(q.slice(2)) || 0 : 1 };
  }).filter((x) => x.t && x.t !== "*").sort((a, b) => b.q - a.q);
  if (!tags.length) return null;
  for (const { t } of tags) {
    const base = t.split("-")[0];
    if (base in LANG_HTML) return base;
  }
  return "en";
}

function ir(url, ruta) {
  const destino = new URL(ruta + url.search, url.origin);
  return new Response(null, {
    status: 302,
    headers: { Location: destino.toString(), "Cache-Control": "private, no-store", Vary: "Accept-Language, Cookie" },
  });
}

// El corto «El viaje» pesa más que el tope de los archivos estáticos (25 MB): vive en R2.
async function viaje(request, env, url) {
  if (request.method !== "GET" && request.method !== "HEAD") return new Response(null, { status: 405 });
  const llave = decodeURIComponent(url.pathname.slice("/video/viaje/".length));
  const h = new Headers({ "Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400" });
  const cab = await env.VIDEOS.head(llave);
  if (!cab) return new Response("No encontrado", { status: 404 });
  cab.writeHttpMetadata(h);
  h.set("ETag", cab.httpEtag);
  const total = cab.size;
  const m = /^bytes=(\d*)-(\d*)$/.exec((request.headers.get("Range") || "").trim());
  if (!m || (m[1] === "" && m[2] === "")) {
    h.set("Content-Length", String(total));
    if (request.method === "HEAD") return new Response(null, { headers: h });
    return new Response((await env.VIDEOS.get(llave)).body, { headers: h });
  }
  const ini = m[1] !== "" ? +m[1] : Math.max(0, total - +m[2]);
  const fin = m[1] !== "" && m[2] !== "" ? Math.min(+m[2], total - 1) : total - 1;
  if (ini > fin || ini >= total) {
    h.set("Content-Range", `bytes */${total}`);
    return new Response(null, { status: 416, headers: h });
  }
  h.set("Content-Range", `bytes ${ini}-${fin}/${total}`);
  h.set("Content-Length", String(fin - ini + 1));
  if (request.method === "HEAD") return new Response(null, { status: 206, headers: h });
  const obj = await env.VIDEOS.get(llave, { range: { offset: ini, length: fin - ini + 1 } });
  return new Response(obj.body, { status: 206, headers: h });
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
    if (url.pathname.startsWith("/video/viaje/")) return viaje(request, env, url);
    if (url.pathname.startsWith("/video/")) return video(request, env, url);

    const p = normal(url.pathname);
    const pag = RUTA[p];
    // Una sola dirección por página, para siempre: /mision.html, /mision/ y /index.html van con 301 a la forma limpia.
    if (pag && url.pathname !== p) {
      return new Response(null, { status: 301, headers: { Location: new URL(p + url.search, url.origin).toString(), "Cache-Control": "public, max-age=86400" } });
    }
    if (pag && (request.method === "GET" || request.method === "HEAD")) {
      const [clave, lang] = pag;
      const galleta = /(?:^|;\s*)idioma=([a-z]{2})\b/.exec(request.headers.get("Cookie") || "");
      let quiere = galleta && galleta[1] in LANG_HTML ? galleta[1] : null;
      if (!quiere && lang === "es" && !ROBOT.test(request.headers.get("User-Agent") || "")) {
        quiere = preferido(request.headers.get("Accept-Language"));
      }
      if (quiere && quiere !== lang) {
        // si esa página aún no está en su idioma, desde el español va a la versión en inglés
        const destino = PAGINAS[clave][quiere] || (lang === "es" && quiere !== "es" ? PAGINAS[clave].en : null);
        if (destino && destino !== p) return ir(url, destino);
      }
      const r = await env.ASSETS.fetch(request);
      const h = new Headers(r.headers);
      h.append("Vary", "Accept-Language, Cookie");
      h.set("Content-Language", LANG_HTML[lang]);
      return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
    }
    return env.ASSETS.fetch(request);
  },
};
