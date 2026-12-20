# RLR · AURELIA-300 — los idiomas del sitio · Ricardo López Reyero
#
# El español es la base. Cada idioma tiene su carpeta (/en/, /pt/, …) y sus rutas, que
# no cambian nunca una vez publicadas (Google y quien guardó una liga las siguen usando).
# Para agregar un idioma: una línea en IDIOMAS y sus RUTAS, y correr traducir.py.

_RLR = "Ricardo López Reyero"

# código: (nombre propio, lang de HTML, og:locale, hreflang, nombre en español)
IDIOMAS = {
    "es": ("Español", "es-MX", "es_MX", "es", "español"),
    "en": ("English", "en", "en_US", "en", "inglés"),
    "pt": ("Português", "pt-BR", "pt_BR", "pt", "portugués de Brasil"),
    "fr": ("Français", "fr", "fr_FR", "fr", "francés"),
    "de": ("Deutsch", "de", "de_DE", "de", "alemán"),
    "ja": ("日本語", "ja", "ja_JP", "ja", "japonés"),
    "zh": ("简体中文", "zh-Hans", "zh_CN", "zh-Hans", "chino mandarín (simplificado)"),
}
ORDEN = list(IDIOMAS)
NUEVOS = ["pt", "fr", "de", "ja", "zh"]          # los que salen de traducir.py

# ruta de cada página en cada idioma nuevo (es y en viven en paginas.PAGINAS)
RUTAS = {
    "pt": dict(inicio="/pt/", nave="/pt/nave", mision="/pt/missao", motores="/pt/motores", motor="/pt/motor",
               corazon="/pt/coracao", cuando="/pt/quando", interior="/pt/interior", **{"a-bordo": "/pt/a-bordo"},
               galeria="/pt/galeria", renders="/pt/por-dentro", maqueta="/pt/maquete", notas="/pt/notas", preguntas="/pt/perguntas"),
    "fr": dict(inicio="/fr/", nave="/fr/vaisseau", mision="/fr/mission", motores="/fr/moteurs", motor="/fr/moteur",
               corazon="/fr/coeur", cuando="/fr/quand", interior="/fr/interieur", **{"a-bordo": "/fr/a-bord"},
               galeria="/fr/galerie", renders="/fr/scenes", maqueta="/fr/maquette", notas="/fr/notes", preguntas="/fr/faq"),
    "de": dict(inicio="/de/", nave="/de/schiff", mision="/de/mission", motores="/de/triebwerke", motor="/de/triebwerk",
               corazon="/de/herz", cuando="/de/wann", interior="/de/innenraum", **{"a-bordo": "/de/an-bord"},
               galeria="/de/galerie", renders="/de/einblicke", maqueta="/de/modell", notas="/de/notizen", preguntas="/de/faq"),
    "ja": dict(inicio="/ja/", nave="/ja/ship", mision="/ja/mission", motores="/ja/engines", motor="/ja/engine",
               corazon="/ja/heart", cuando="/ja/when", interior="/ja/interior", **{"a-bordo": "/ja/on-board"},
               galeria="/ja/gallery", renders="/ja/inside", maqueta="/ja/model", notas="/ja/notes", preguntas="/ja/faq"),
    "zh": dict(inicio="/zh/", nave="/zh/ship", mision="/zh/mission", motores="/zh/engines", motor="/zh/engine",
               corazon="/zh/heart", cuando="/zh/when", interior="/zh/interior", **{"a-bordo": "/zh/on-board"},
               galeria="/zh/gallery", renders="/zh/inside", maqueta="/zh/model", notas="/zh/notes", preguntas="/zh/faq"),
}


def archivo(ruta):
    """/pt/missao → pt/missao.html · /pt/ → pt/index.html"""
    r = ruta.strip("/")
    return (r + "/index.html") if ruta.endswith("/") else r + ".html"
