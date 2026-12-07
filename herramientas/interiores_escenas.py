ESTILO = (
    "Photorealistic interior photograph, shot on a Sony A7R V full-frame camera, tack sharp, high detail, crisp textures, editorial architecture and travel photography, "
    "physically accurate light, natural skin texture, real people with natural candid expressions, shallow depth of field where fitting, "
    "subtle film grain, no text, no logos, no watermark. "
    "Setting: inside AURELIA-300, a luxury passenger spacecraft for 300 people traveling from Earth to Mars. "
    "Interior design language, used consistently: ivory merino wool upholstery and walls (#EDE6D8), warm walnut-toned bamboo composite panels and handrails (#6B4A33), "
    "graphite floors and frames (#2B2D31), brushed champagne anodized aluminum details (#C9A24A), only a few thin teal light lines along floor edges (#1FB5A8), "
    "soft curved organic shapes, seamless panels, quiet luxury like a high-end resort crossed with a superyacht. "
    "Not science fiction clutter: no holograms, no blue neon corridors, no exposed machinery."
)

DOMO = (
    "The Star Dome: one single huge seamless curved pane of gold-tinted transparent ceramic glass with no mullions and no dividing frames, only a fine champagne-gold rim around its edge, "
    "about 18 meters across, forming the whole outer wall of a two-level lounge. "
)

VIRTUAL = (
    "One wall is a floor-to-ceiling frameless virtual window, an ultra-thin OLED panel showing a live exterior camera view so real it looks like glass. "
)

ESCENAS = [
    ("domo-salida", "Domo Estelar: la Tierra al salir",
     DOMO + "Through the glass, planet Earth fills most of the view, bright blue oceans and white clouds, the thin glowing blue atmosphere line against black space. "
     "About twenty passengers of mixed ages and origins stand and sit on ivory sofas facing the glass, some holding drinks, a woman photographs with her phone, "
     "warm late-afternoon 2700K interior light, wide 24mm shot from the back of the lounge, people seen from behind and in three-quarter profile."),
    ("domo-pareja", "Domo Estelar: la Vía Láctea en crucero",
     DOMO + "Through the glass, deep black space and the dense band of the Milky Way with sharp, steady stars. "
     "A couple in their sixties stand close at the glass, his arm around her, seen from behind in silhouette against the stars, "
     "the lounge lights dimmed to amber night mode, thin teal floor lines, reflections faint on the glass, 35mm lens."),
    ("domo-nino", "Domo Estelar: la primera vez",
     DOMO + "Through the glass, Earth is a small blue marble far away, a crescent Moon beside it, black space. "
     "A girl about seven presses both hands on the glass in wonder, her father kneels beside her pointing, both seen in three-quarter profile, "
     "soft morning 5000K interior light, 35mm lens, eye level of the child."),
    ("domo-volteo", "Domo Estelar: El Volteo, diez minutos sin peso",
     DOMO + "Through the glass, deep black space with the Milky Way, the stars slightly streaked in short arcs because the ship is slowly turning; no planet nearby, only a tiny bright blue dot far away. "
     "Weightlessness: a dozen passengers float gently in the air of the lounge, laughing, hair drifting, one man doing a slow somersault, "
     "a woman holding a walnut handrail with one hand, a child floating upside down with arms open, loose cushions drifting. Everyone wears soft ivory and graphite travel clothes. "
     "Soft warm interior light, joyful candid moment, 24mm lens."),
    ("domo-llegada", "Domo Estelar: Marte al llegar",
     DOMO + "Through the glass, the planet Mars fills the whole view, rust-orange deserts, the Valles Marineris canyon, thin pale haze at its edge, black space. "
     "Thirty passengers gather close to the glass in quiet awe, some sitting on the steps of the lounge, a crew member in a graphite uniform among them, "
     "warm orange light from Mars washing over faces, 24mm wide shot from slightly above on the upper level."),
    ("domo-bar", "El bar del Domo de noche",
     DOMO + "A long bar of walnut-toned bamboo with a champagne aluminum top runs along the foot of the glass; behind the window, black space and stars. "
     "A bartender in a graphite jacket pours a drink; four guests sit on ivory leather stools talking and laughing. "
     "Amber night lighting, warm pendant glow over the bar, reflections on the glass, 35mm lens, cinematic and intimate."),
    ("mirador-marte", "Mirador privado para dos",
     "A small private observation alcove for two: a curved ivory wool bench seat and a round window of gold-tinted glass about two meters wide, framed in champagne metal. "
     "Through the window, Mars is a bright orange disk among stars, still small. A young couple sit close, sharing a blanket and a tea, seen from behind and side, "
     "soft warm low light, cozy, 35mm lens."),
    ("mirador-lectura", "Mirador privado: leer frente a las estrellas",
     "A small private observation alcove: a curved ivory wool bench and a round gold-tinted window about two meters wide, framed in champagne metal, showing black space and stars. "
     "A woman in her forties sits with her legs tucked under a merino throw, reading a paper book, a cup on a little walnut ledge, a soft reading light. "
     "Quiet, intimate, 50mm lens."),
    ("santuario", "Santuario bajo el óculo",
     "The Sanctuary, a silent circular room lined with pale wool felt and light wood slats. Overhead in the center, a round window three meters across (an oculus) "
     "of gold-tinted glass shows the black sky filled with stars. Ten people sit or lie on low ivory felt cushions in silence, some meditating, one looking up. "
     "Very dim warm light, starlight falling softly on faces, 24mm lens from a low angle."),
    ("suite-tina-tierra", "Suite: tina para dos frente a la Tierra",
     "A 20 square meter luxury suite bathroom area: a deep freestanding stone-white soaking tub for two in front of " + VIRTUAL +
     "The window shows Earth receding, blue and white, against black space. A couple relax in the tub up to their shoulders, wet hair, laughing softly, a glass of wine on the walnut ledge. "
     "Evening amber light, candle-like warm glow, light steam, tasteful, 35mm lens."),
    ("suite-tina-marte", "Suite: la tina y Marte en la mañana",
     "A luxury suite with a freestanding white soaking tub beside " + VIRTUAL +
     "The window shows Mars, large and orange, against black space. A woman in her thirties sits in the tub with her hair up, arms resting on the rim, gazing at Mars, "
     "a cup of coffee on a walnut tray across the tub. Soft 5000K morning light, calm, tasteful, 35mm lens."),
    ("principal-bano", "Cabina Principal: baño con tina y vapor",
     "The master cabin bathroom: walls of thin basalt stone and cedar slats, a sculpted white stone tub sunk into the floor, a glass steam room with soft steam, "
     "champagne fittings, a wide virtual window panel showing a starfield. A man in a white robe walks toward the tub, his partner already in the water. "
     "Moody warm lighting, steam catching the light, architectural photograph, 24mm lens."),
    ("suite-recamara", "Suite: despertar con la Vía Láctea",
     "A luxury suite bedroom: a king bed with ivory merino linens and a walnut headboard, " + VIRTUAL +
     "The window shows the Milky Way across black space. A couple wakes up, she sits up in bed stretching, he looks at the view, soft dawn-like 5000K light ramping up, "
     "a robe on a champagne hook, 24mm lens."),
    ("cabina-familia", "Cabina doble: la familia y la ventana",
     "A compact 11 square meter double cabin, beautifully designed: a double bed with ivory linens, a walnut sofa nook, " + VIRTUAL +
     "The window shows Earth, small and blue, and the Moon. Two children in pajamas kneel on the bed pointing at the window, their mother sits beside them smiling, "
     "their father leans in the doorway. Warm evening light, lived-in and real, 28mm lens."),
    ("cabina-individual", "Cabina individual: escribir en el espacio",
     "A compact 7 square meter single cabin, clever and elegant: a single bed with merino blanket, a fold-down walnut desk, " + VIRTUAL +
     "The window shows black space and stars. A man in his fifties with reading glasses writes in a notebook at the desk, a cup of tea, a small desk lamp, "
     "warm intimate light, 35mm lens."),
    ("asientos-cuna", "Asientos-cuna durante el ascenso",
     "Inside a double cabin during the climb through the atmosphere: two ivory leather cradle seats with walnut armrests, like first-class pods, pivoted on a curved champagne rail, "
     "passengers seated with soft harnesses. Beside them " + VIRTUAL +
     "The window shows the sky turning from deep blue to black above a bright curved horizon. A man and a woman hold hands across the seats, calm and smiling. "
     "Soft bright light, 35mm lens."),
    ("termas", "Las Termas",
     "The Thermal Baths: a warm indoor pool lined with dark basalt and cedar, steam rising, rain showers to one side, a cold plunge pool. "
     "A long wall is a panoramic virtual window showing black space and stars, with Earth small in a corner. Six adults in swimwear relax in the water and on cedar loungers. "
     "Low warm light reflecting on water, spa atmosphere, 24mm lens, tasteful."),
    ("comedor", "El comedor",
     "The restaurant for 150 guests: round tables with ivory linen, walnut chairs with wool seats, an open kitchen with chefs in white working at a champagne-metal counter. "
     "One long wall is a panoramic virtual window showing Earth, half lit, against black space. Diners of all ages talk and laugh, a waiter serves plates. "
     "Warm evening light, lively, 28mm lens."),
    ("ping-pong", "Ping pong en la cubierta 17",
     "The movement deck: a bright gym and studio with light oak floor, two regulation ping pong tables with graphite tops, white lines and taut white nets. "
     "Camera looks at the nearest table from its long side, so the net is in the center of the frame. A woman in her thirties stands at the LEFT end of the table and a teenage boy at the RIGHT end, facing each other across the net, mid-rally, the white ball in the air above the net, both laughing. "
     "Three people watch from a walnut bench. The far wall is one frameless floor-to-ceiling OLED virtual window showing only black outer space full of stars and a small blue Earth; "
     "no daylight, no sea, no sky. Warm bright interior light, normal Earth gravity, 28mm lens, slight motion blur on the paddle."),
    ("puente", "Puente de mando",
     "The flight deck at the nose: three pilots in graphite uniforms sit at sculpted ivory and graphite consoles with clean, simple displays. "
     "Ahead and above, a wide slanted window of gold-tinted glass shows black space with stars and the small orange dot of Mars dead ahead. "
     "Dim focused lighting, displays glowing softly, calm professionals, one turns to speak to another, 24mm lens from behind the seats."),
]
