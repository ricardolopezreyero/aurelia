// RLR · AURELIA-300 — Ricardo López Reyero
// Los archivos estáticos de Workers no responden a «Range»; Safari y el iPhone
// no reproducen un video sin respuestas 206, y sin ellas no se puede saltar a
// un momento del tráiler. Este Worker atiende sólo /video/* y corta el rango.

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (!url.pathname.startsWith("/video/")) return env.ASSETS.fetch(request);

    const limpio = new Request(url.toString(), { method: "GET" });
    const base = await env.ASSETS.fetch(limpio);
    if (!base.ok) return base;

    const h = new Headers(base.headers);
    h.set("Accept-Ranges", "bytes");
    h.set("Cache-Control", "public, max-age=86400");
    const rango = request.headers.get("Range");

    if (!rango) {
      return new Response(request.method === "HEAD" ? null : base.body, { status: 200, headers: h });
    }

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
  },
};
