<!-- RLR · AURELIA-300 — English translation of the original Spanish document (sitio/AURELIA-300.pdf, 6 Dec 2026) · Ricardo López Reyero -->
<!-- Source for herramientas/pdf_en.py. Markup: "# " title · "## " section · "1. " numbered item · "- " bullet · "**bold**" · pipe tables (first row = header; optional "{widths: a b c}" line above) · ``` prompt blocks (copied verbatim, already in English). -->

# AURELIA-300 — The Earth–Mars Interplanetary Aircraft

{meta: 6 December 2026 | Ricardo López Reyero}

{note: English translation of the original Spanish document.}

## Concept and design thesis

AURELIA-300 is an ogival-delta flying wing, 120 m long, that carries 300 passengers and 41 crew from Earth to Mars in 2 to 5 days, accelerating at 1 g the entire way. It bears a woman's name: Aurelia comes from the Latin aurum, gold, the color of the details that set it apart. It is a short, luminous name that sounds good in any language.

**The thesis in one line:** there is no air in space, so “aerodynamic” means something else. The aircraft shape is justified by four real reasons, not by looks:

1. **Interplanetary dust.** At 875 km/s, a 1-milligram grain of dust strikes with about 380 kJ, like 90 g of TNT. A sharp nose and a minimal frontal area reduce how many grains you run into. In a vacuum, a needle shape is armor.
2. **Atmosphere at both ends.** Earth has a dense atmosphere and Mars a thin one (about 1% of Earth's). A lifting body can take off from a runway, glide, and use the air to brake without spending energy.
3. **A Plan B that glides.** If the drive fails on the way back, the ship can glide and land like an airplane on Earth. A rocket-style ship cannot.
4. **The wings work in space.** The upper surface of the wings is the radiator that sheds the reactor's heat. More wing area = more cooling. Form and function are the same part.

**Why 300 and not 6.** On a trip of days instead of months, the dominant cost is the ship, not the provisions. Carrying 300 people spreads that cost over 50 times as many seats. Six people is an expedition; 300 is a commercial route.

## Mission profile

The ship accelerates at 1 g for the first half of the way, turns around, and brakes at 1 g for the second half. The trip takes days instead of the ~7 months of a current mission, and passengers feel normal weight the whole way: the acceleration is the artificial gravity.

{widths: 31 24 16 29}
| Planet positions | Distance | Duration | Top speed (at the midpoint) |
|---|---|---|---|
| Closest approach (rare) | 55 million km | 1.7 days | 735 km/s |
| Favorable window | 78 million km | 2.1 days | 875 km/s |
| Average distance | 225 million km | 3.5 days | 1,485 km/s |
| Opposite sides of the Sun (going around it) | ~400 million km | 4.7 days | 1,980 km/s |

Calculation: time = 2 × √(distance ÷ 9.81 m/s²). Even at 1,980 km/s the ship travels at less than 0.7% of the speed of light, so there are no relativistic effects to design for.

**Flight phases:**

1. **Horizontal takeoff** from a runway (spaceport), with a gentle climb on the drive at low power. No extreme heating: it climbs slowly, not at 28,000 km/h like a rocket.
2. **Leaving orbit** and pointing the nose toward the rendezvous point with Mars.
3. **Acceleration cruise at 1 g.** “Down” points toward the tail: the ship is a 22-story building flying nose-first.
4. **The Flip** at the midpoint: the drive shuts off for 10 minutes and the ship turns 180°. Ten minutes of scheduled weightlessness, turned into the high point of the trip.
5. **Braking cruise at 1 g**, tail first.
6. **Mars ramp** (optional): over the last 12 hours, braking drops to 0.38 g, the gravity of Mars, so the body arrives already adapted. It adds a few hours to the trip.
7. **Mars entry and landing**: a vertical descent on the drive, using the Martian air only as an auxiliary brake.

## Propulsion

The ship uses a drive that does not exist today, the **Aurelia Metric Drive** (**IMA**, from its Spanish initials): it pushes against the very fabric of spacetime, with no fuel to expel and no jet of fire. That is the only science-fiction element in the design; everything else rests on real technology or technology under development.

**Why it has to be this way.** A rocket has to carry its own reaction mass. Reaching 875 km/s with chemical propulsion would take a tank several orders of magnitude larger than the ship. Only a propellantless drive allows the slender shape of an airplane.

**What it looks like and how it works:**

- **Four emitters** lined up in a horizontal slot along the trailing edge (the tail). When lit, they draw a 40 m line of white-cyan light. Three of the four are enough to complete the mission.
- **Thrust vectoring**: the field can be tilted a few degrees to maneuver without rudders.
- **Total silence.** With no turbines and no combustion, the cabin neither vibrates nor roars. It is the biggest difference in comfort compared with any airliner today.
- Small **attitude thrusters** in the nose and wingtips for fine turns and for The Flip.

**Energy: the real heart.** Taking ~1,350 tonnes to 875 km/s requires on the order of 5.2 × 10¹⁷ joules in each half of the trip, an average power of close to 6 terawatts: more than all the electricity the world generates on average (an approximate figure). The source:

- **Two aneutronic proton–boron fusion reactors (p-B11)**, in the middle of the ship, set apart from each other. This kind of fusion releases charged particles and produces almost no neutrons, so it barely irradiates the passengers and its energy can be converted directly into electricity.
- **A supercapacitor bank** for landing with the reactors at minimum and for peaks in demand.
- **Redundancy**: either reactor on its own keeps the ship at 0.5 g and all life systems running.

**The ladder from the real to the imagined:** fusion rockets (Direct Fusion Drive, under research) → antimatter (known physics, production not feasible today) → the Alcubierre metric (mathematically valid, requires negative energy) → IMA (what we imagine).

## Shape and dimensions

The silhouette is a single continuous piece: a flying wing with an ogival delta planform (like the Concorde's wing, but blended into the fuselage), with no vertical tail and no tubular fuselage. Seen from above, it is an elongated triangle with curved edges; from the side, a thin blade with a gentle hump where the cabin sits.

{widths: 30 36 34}
| Measurement | Value | Reference |
|---|---|---|
| Length | 120 m | Airbus A380: 73 m |
| Wingspan | 60 m | Half the length: a swept-wing proportion |
| Maximum thickness | 12 m, at 60% of the length | Room for the 22 decks |
| Leading-edge sweep | 74° at the root, 58° toward the tips | A continuous ogival curve |
| Takeoff mass | ~1,350 t, of which ~200 t is water and ~110 t food | A fully loaded A380: 575 t |
| Radiator area (upper surface of the wings) | ~2,400 m² | Sheds the reactors' heat |

**Piece by piece:**

- **“Star needle” nose:** a 5 m needle tip, slightly flattened, in ultra-high-temperature ceramic. It is the first shield against dust.
- **Spine, or “backbone”:** a gentle ridge running from nose to tail. At 30% of the length it opens into the **Star Dome**, an 18 m teardrop-shaped transparent bubble, almost flush with the hull, which serves as the passenger lookout. Just behind it, a 3 m oculus brings starlight into the Sanctuary.
- **Belly:** flat and slightly concave, waverider-style (the ship “surfs” its own shock wave when it enters an atmosphere). All in black ceramic.
- **Wings:** they thin down to 30 cm at the tips. The tips have folding winglets that rise 25° in the atmosphere for stability and lie flat in space to add radiator area.
- **Tail:** a nearly straight trailing edge with the 40 m IMA slot in the center, which glows white-cyan when lit. It is flanked by two movable control surfaces (elevons) for gliding.
- **Bridge:** no traditional windshield. An ALON (transparent aluminum) vision slit built into the base of the nose, and everything else through cameras.
- **Access:** a ventral stairway that unfolds from the belly at 60% of the length, two side doors at the wing roots, and a dorsal docking port near the tail for connecting to orbital stations.
- **Landing gear:** retractable tricycle gear for runways on Earth, plus four telescoping legs for vertical landing on Mars, where there are no runways.
- **Lights:** a continuous aurora-green line along the entire leading edge, navigation lights at the tips, and the drive slot as the ship's luminous “signature” at the rear.

## Materials

Each zone of the hull uses the material that best solves its main problem: heat on the belly and nose, dust at the front, radiation around the people, and lightness everywhere.

{widths: 26 37 37}
| Zone | Material | Why |
|---|---|---|
| Primary structure (ribs and spars) | Carbon nanotube composite; titanium aluminide joints | Stronger than steel at a fraction of the weight |
| Nose and leading edges | Ultra-high-temperature ceramics (hafnium carbide, zirconium diboride) | Withstand more than 2,500 °C during atmospheric entry |
| Belly | Reinforced carbon-carbon under black ceramic tiles | A reusable heat shield for every entry |
| Spine and wings (radiators) | Radiator panels with an optical solar reflector coating | Bounce sunlight away and emit the reactor's heat in the infrared |
| Dust shield (nose and tail) | Multilayer Whipple shield: sheets separated by vacuum | The first layer pulverizes the grain and the following ones absorb the debris cloud |
| Outer skin | Self-healing polymer over the composite | Seals micro-impacts on its own |
| Radiation shielding | Water tanks around the decks + borated polyethylene | Hydrogen slows particles down; the water is shielding and reserve at the same time |
| Star Dome, oculus and windows | Three-layer ALON (transparent aluminum), with a gold film | Transparent and three times harder than glass; the gold blocks infrared |
| Interior panels | Bamboo and mycelium composite | Light, warm to the touch, natural-looking |
| Upholstery and carpets | Merino wool and technical wool | Wool is naturally fire-retardant; it is already used in aircraft seats |
| Contact surfaces | Champagne anodized aluminum and matte ceramic | Premium, easy to clean, with no glare to tire the eyes |
| Thermal Baths | Thin slabs of basalt, cedar and non-slip ceramic | Stone holds heat and the wood withstands steam |
| Sanctuary | Wool felt and light wood | They absorb sound until the room falls silent |
| Clinic | Seamless ceramic, and copper alloy on handles and railings | Copper kills microbes on contact; with no seams, there is nowhere for them to hide |

## Colors and finishes

The ship is white on top and black underneath, with a single iridescent line separating the two worlds. Each color has a thermal reason, not just a visual one: white reflects the Sun, black is the heat shield, and gold blocks infrared.

**Exterior:**

{widths: 23 17 28 32}
| Color | Hex | Where it goes | Function |
|---|---|---|---|
| Pearl white ceramic, satin finish | #F2F0EA | The entire spine and the upper surface of the wings | Reflects sunlight; it is the reflective layer of the radiators |
| Matte obsidian black | #121315 | Belly, nose and leading edges | The natural color of the thermal ceramic |
| Iridescent aurora (green → turquoise → blue depending on the angle) | #0E7C61 → #1FB5A8 → #3A6FD8 | A 15 cm line where white meets black, from the nose to the tips | Structural color (a nanostructure, like a butterfly's wing): it does not fade under UV radiation |
| Champagne gold | #C9A24A | Film on the Dome and windows, a fine trim around the Dome | Blocks the Sun's infrared |
| Drive glow | #CFF6FF | The tail slot, when lit | The ship's luminous signature |

**Identity:** the name AURELIA in thin, widely spaced letters of champagne-colored titanium, inlaid flush with the hull on the spine, near the tail. Beside it sits the emblem: an A formed by the silhouette of the ship seen from above, inside a fine ring. Registration AUR-300-01 on the belly, in graphite gray, barely visible.

**Interior:**

{widths: 28 16 56}
| Color | Hex | Where it goes |
|---|---|---|
| Wool ivory | #EDE6D8 | Walls, cabin upholstery |
| Walnut (bamboo tone) | #6B4A33 | Panels, tables, handrails |
| Graphite | #2B2D31 | Floors, frames, controls |
| Aurora | #1FB5A8 | Minimal accents: cushions, floor light lines, signage |
| Champagne | #C9A24A | Metal details, suite numbers |

**Light:** circadian LED lighting that mimics an Earth day: cool white at 5,000 K in the “morning,” warm 2,700 K in the “afternoon,” and dim amber at night. On a trip without sunrises, light is the body's clock.

## Interior layout for 300 people

The interior is a 22-story building lying on its side inside the wing, with about 6,100 m² of habitable space: close to 18 m² per person. Every passenger sleeps in a private cabin with its own bathroom, and the common areas add up to 692 places, 2.3 per passenger, so no one waits in line.

Because 99% of the trip is flown under acceleration, “down” points toward the tail and the floors run perpendicular to the ship's length. Each deck is a slice of the hull ~40 m wide and ~280 m² in area.

**The double-gravity trick.** In the atmosphere (about 40 minutes on departure and 40 on arrival), “down” is the belly and the floors become walls. That is why every cabin has **cradle seats** that rotate 90° on their own, like the gondola of a Ferris wheel. During those phases everyone stays seated, the common areas close, and the water in the Thermal Baths drains down to its tanks.

**Layout, from nose to tail** (in cruise, the nose is “up”):

{widths: 10 27 63}
| Deck | Space | What's there |
|---|---|---|
| 1 | Executive | Principal Cabin, Secondary Cabin and the Decision Room between them, with direct access to the bridge |
| 2 | Lookout | The Star Dome as a panoramic window, a bar and lounge for 90, and 6 private lookouts for two |
| 3 | Sanctuary and Library | A silent room for 40 under a star oculus; library and work lounge for 50 |
| 4 | Dining Room | 150-seat restaurant with an open kitchen, two sittings per meal |
| 5 | Auditorium and Café | Cinema, talks and live music for 110; café for 40, open 24 hours |
| 6 | Garden | Living plants, a circular path, a tea house and an herb garden, for 60 |
| 7–8 | Suites | 18 suites of 20 m² with a tub for two |
| 9–15 | Cabins | 110 double cabins of 11 m² and 40 single cabins of 7 m², all with a private bathroom |
| 16 | Thermal Baths | Hot pool, cold plunge, steam room, sauna and rain showers, for 60 |
| 17 | Movement and Kids' Club | Gym, yoga and dance studio and 4 massage rooms, for 50; kids' club for 30 |
| 18 | Clinic and Pharmacy | 6 beds, operating room, isolation room, dental chair and pharmacy |
| 19–20 | Farm | Aeroponic vertical farming, a mushroom room and a protein bioreactor |
| 21 | Crew | 41 crew cabins and a lounge |
| 22 | Services | Central kitchen, cold rooms, pantry, laundry and water plant |

The central core runs through every deck with three elevators, a staircase and the solar-storm shelter. Forward are the bridge and the front shield; aft, the two reactors and the IMA emitters; in the wing roots, ~100 t of cargo for Mars, the food reserve and the escape pods.

**Where people sleep:**

{widths: 18 11 13 10 48}
| Type | Number | Passengers | Size | What it includes |
|---|---|---|---|---|
| Principal Cabin | 1 | 2 | 85 m² | Bedroom, private office, bathroom with tub and steam, dressing room and dining room for 6 |
| Secondary Cabin | 1 | 2 | 55 m² | Bedroom, office for two and bathroom with a double shower |
| Suite | 18 | 36 | 20 m² | King bed, tub for two, sitting area and a full wall of virtual window |
| Double cabin | 110 | 220 | 11 m² | Double bed or two singles, bathroom with rain shower, seating for two |
| Single cabin | 40 | 40 | 7 m² | Single bed, bathroom with rain shower, folding desk |

All of them have cradle seats, an OLED virtual window with live views from the exterior cameras, 55 dB sound insulation, and their own light and temperature controls. Thirty double cabins connect in pairs for families.

**Crew (41):** 3 pilot-commanders, 3 reactor and drive engineers, 1 head of communications and systems, 3 physicians, 2 nurses, 1 pharmacist, 1 chief purser, 14 flight attendants, 6 chefs, 2 agronomists, 3 wellness therapists and instructors, and 2 children's guides.

## Executive Deck

Deck 1, just behind the bridge, is the ship's decision center. The Principal Cabin and the Secondary Cabin share a Decision Room between them, and each office has a door straight into it. A private corridor reaches the bridge in 15 seconds.

{widths: 30 14 56}
| Space | Area | Connects to |
|---|---|---|
| Principal Cabin | 85 m² | Decision Room (from its office) and private corridor |
| Decision Room | 45 m² | Both offices and the bridge |
| Secondary Cabin | 55 m² | Decision Room (from its office) |
| Lobby and private corridor | 15 m² | Core elevator and bridge |

**Principal Cabin (85 m², for 2):**

- **Private office:** a walnut desk, an ergonomic cradle chair and a 49" curved screen with the camera behind the panel, for eye contact on every video call. It has a console showing the ship's status in real time and a door straight into the Decision Room.
- **Bedroom:** a king bed on a cradle platform that rotates 90° during the atmospheric phases. In weightlessness, a gently restraining duvet keeps you in bed.
- **Real window:** a 1.2 m ALON porthole, the only private window on the ship, plus a full wall of virtual window.
- **Bathroom:** a double rain shower, a soaking tub for two, a steam cabin and double basalt sinks.
- **Dressing room** and **private dining room for 6**, with an assigned chef and its own service kitchen.

**Secondary Cabin (55 m², for 2):** a bedroom with a king cradle bed, a bathroom with a double shower, and an office for two with its own door into the Decision Room. It is meant for a partner, a director or a trusted team.

**Decision Room (45 m²):**

- An oval table for 10 in walnut and basalt, with cradle chairs.
- An 8 m wraparound video wall with cameras behind the screen: callers see each person face-on.
- Complete sound isolation, directional audio and echo cancellation. What is said there stays there.
- A panel with data from the bridge: position, energy, water and food reserves, and the ship's health.
- A digital whiteboard and a touch table for working on documents together.
- An AI secretary that takes the minutes, records each agreement with an owner and a date, and follows up on it.

**Deciding fast even when Earth is far away.** Physics sets a limit that no engine can remove: light takes 3 to 22 minutes to travel from Mars to Earth, and the same back. A live video call with Earth only works close to it (at the Moon's distance the delay is 1.3 seconds). The ship solves this in five layers:

1. **Gigabit-per-second laser link**, with relay satellites in orbit around the Sun. That way the signal is not lost when the Sun comes between the ship and Earth, a blackout that today lasts about two weeks.
2. **Meetings in rounds:** each contribution is recorded, and the AI transcribes, summarizes and translates it. The other side replies with full context. A decision that would take an hour on a call is settled in a few rounds, with no waiting in silence.
3. **AI delegates:** before the trip, each team on Earth leaves behind an AI agent trained on its criteria, which answers instantly in the Room. The real person confirms or corrects in the next round.
4. **Onboard data center:** an encrypted copy of the companies' information, and AI models that work offline. Work does not stop if the signal is lost.
5. **Live on board:** instant video calls between the Room, any cabin, the bridge and the crew.

## Food and autonomy

On a normal trip everyone eats fresh food, and if the ship is stranded it can feed its 341 people for more than two years. It does so with four layers: fresh food, a 12-month reserve, and two sources that produce on board around the clock.

{widths: 18 36 26 20}
| Layer | What it is | Quantity | Lasts |
|---|---|---|---|
| Fresh | Fresh ingredients in cold rooms, cooked daily | ~6 t | 10 days, twice the longest trip |
| Strategic reserve | Freeze-dried and thermostabilized food, packed by dish | ~100 t | 12 months |
| Vertical farm | Aeroponic growing on decks 19 and 20 | ~40 t of vegetables and fruit per year | Indefinitely |
| Protein bioreactor | Microbes that turn CO₂ and hydrogen into protein, using the reactor's energy | ~9 t of protein per year: all the ship needs | Indefinitely |

Basis of the calculation: 2,500 kcal and 70 g of protein per person per day. The 341 people eat ~600 kg of fresh food a day, or ~270 kg dry weight. The farm and bioreactor figures are design targets.

**The reserve (wing roots).** It is packed by dish and rotates through a 21-day menu, so no meal repeats in three weeks. It fills the wing roots, and because food is rich in hydrogen, it also works as extra shielding against radiation.

**The farm (decks 19 and 20).** It has ~560 m² of floor space with 6-tier racks, about 3,000 m² of growing area under LED light:

- Lettuce, spinach, herbs, tomatoes, chili peppers, cucumbers, strawberries and sprouts.
- A mushroom room where they grow on the farm's own waste.
- About 320 g of fresh vegetables and fruit per person per day.
- It is watered with recycled water and breathes the cabin's CO₂.

**The protein bioreactor.** It uses microbes that, with electricity, turn CO₂ and hydrogen into a neutral protein flour. This is not fiction: it is already produced this way in Finland today (Solein, by Solar Foods). With the ship's fusion energy, it covers everyone's protein. A precision-fermentation module makes milk, cheese and eggs without animals, and spirulina algae serve as a backup.

**Closed loop.** The CO₂ the passengers exhale feeds the bioreactor and the farm. Organic waste goes to a biodigester that returns fertilizer to the farm. Nothing is thrown away.

**Kitchens:**

- **Central kitchen (deck 22):** cold rooms, pantry and production of the 1,000 daily meals.
- **Dining Room open kitchen (deck 4):** where dishes are finished and served, in full view.
- **Principal Cabin service kitchen:** with an assigned chef and a dining room for 6.
- **24-hour Café (deck 5):** coffee, tea, fresh bread and fruit from the farm.

**Menu:** three meals plus the Café, with rotating Mexican, Mediterranean and Japanese cuisine. Allergies and diets are recorded at boarding: vegetarian, vegan, kosher, halal or gluten-free.

**If the ship is stranded in space**, it can wait in two ways:

1. **With gravity:** the drive keeps running at 1 g back and forth, accelerating and braking on an out-and-back path, never straying more than about 5 million km. Life on board goes on as usual.
2. **In power-saving mode:** the drive shuts off and everyone lives in weightlessness, with restraint beds and seats, a daily gym session, and food packaged for zero gravity.

In both cases, air and water stay in a closed loop, the reactors have fuel for years, and the food lasts more than two years between the reserve and onboard production.

## Care of body and spirit

The body is the main passenger: the ship looks after it with water, sleep, movement, food, touch and silence. Every space in this section exists so that people reach Mars in better shape than when they left Earth.

**Water without scarcity.** The ship carries ~200 t of water because it is its radiation shielding. Bathing does not use it up: it circulates it, and 98% returns clean to the tank. That is why every cabin has a real rain shower, and the suites have a tub.

**The Thermal Baths (deck 16).** A bathhouse for 60 people at a time:

- A hot pool at 38 °C, a cold plunge at 12 °C, a steam room and a cedar sauna.
- 12 rain showers in floor-to-ceiling enclosed stalls.
- It is mixed. Family hours in the morning; adults only in the afternoon and evening.
- The water drains down to its tanks 20 minutes before The Flip and before each atmospheric phase.

**Mixed restrooms.** All shared restrooms are mixed, and privacy comes from the door, not from separating by gender:

- 24 floor-to-ceiling enclosed single stalls, each with a toilet and a sink, spread across the common decks.
- The only division is by age: next to the Kids' Club there is a child-scale family restroom for children with their companion.
- All the toilets are vacuum toilets, so they work in any gravity, even during The Flip.
- Together with the 170 private bathrooms in the cabins, there is one bathroom for every 1.5 passengers.

**The Clinic (deck 18).** Earth is between 3 and 22 light-minutes away, so there are no live consultations: the clinic handles everything on its own.

- 6 beds, 2 of them for intensive care.
- An operating room, an isolation room with its own air supply, a laboratory, ultrasound, digital X-ray and a dental chair.
- 3 physicians (emergency medicine, surgery and internal medicine) and 2 nurses, with AI-assisted diagnosis.

**The Pharmacy.** It is run by a pharmacist, with inventory for 341 people for 12 months. Personal medications are recorded at boarding, and before The Flip a remedy is offered for space sickness, which is common among people floating for the first time.

**The Sanctuary (deck 3).** A circular silent room for 40 people, with no symbols of any tradition and open to all. Cushions in concentric rings under a 3 m oculus that shows the real stars. Guided breathing and meditation are offered at the ship's sunrise and sunset.

**Sleep.** The drive makes no noise, the cabins provide 55 dB of insulation, the light follows an Earth day cycle, and the temperature drops to 19 °C at night.

**Movement and touch (deck 17).** A gym, a yoga and dance studio and 4 massage rooms. At 1 g the body trains just as it does on Earth, without the special machines of a space station.

**Food.** Fresh cooking made on board, with herbs from the Garden, three meals a day and the Café open 24 hours.

**Romance.** The ship gives couples a view, privacy and time:

- **Six lookouts for two** under the Star Dome: private alcoves with a loveseat and a real view of space, bookable by the hour, with dinner service.
- **Suites with a tub for two** and a full wall of virtual window.
- **Private dinner** in the Garden's tea house.
- **The Flip in private:** those who prefer can spend the ten minutes of weightlessness in their cabin.
- **Real privacy:** sound insulation between cabins and a “do not disturb” mode that also pauses service.

## Rhythm of the trip

An average trip lasts 84 hours (3.5 days), and after sleeping and eating, each passenger has about 43 free hours left. The common spaces were sized to fill that time with no lines.

{widths: 70 30}
| Use of time on an 84-hour trip | Hours |
|---|---|
| Free time | 43 |
| Sleep (3 nights and a long nap) | 26 |
| Meals (10 services) | 10 |
| Safety session and preparation for Mars | 3 |
| Takeoff and landing, seated | 1.5 |
| The Flip, with its preparation | 0.5 |

On the shortest trip (41 hours) about 19 free hours remain; on the longest (113 hours), about 60.

**What fills the free hours:**

- **Learning:** daily talks in the Auditorium about Mars: its geology, life in the colony, and how to move at 0.38 g.
- **Working:** the Library and work lounge with a laser link. Messages take 3 to 22 minutes, so work is done by email and recorded video, not live calls.
- **Self-care:** the Thermal Baths, gym, massage and Sanctuary, open from 6:00 to 24:00 ship time.
- **Socializing:** the Lookout bar, long dinners in the Dining Room, cinema and live music every night.
- **Children:** the Kids' Club with guides, an astronomy workshop, and their preparation for floating during The Flip.
- **The Flip:** the only event that brings the whole ship together, at the midpoint.

## Onboard systems

The ship can live on its own in space for more than two years: it recycles its air and water, produces part of its food, and carries a 12-month reserve. Every critical system is duplicated. The idea: if something fails, the passenger never notices.

**Life support (closed loop):**

- Cabin pressurized to sea level (1 atm), 21% oxygen, 21–23 °C and 40–50% humidity. Without the 2,400 m cabin altitude of a commercial airliner, there are no blocked ears and no dryness.
- Oxygen from water electrolysis. CO₂ is captured with porous materials (MOFs) and turned back into water.
- 98% water recycling, the level the International Space Station already reaches today. With ~200 t of water on board, the showers and the Thermal Baths do not use it up: they recirculate it.
- HEPA-filtered air, fully replaced every 3 minutes.

**Radiation:**

- The short trip is the best protection: 3 days instead of 7 months cuts the dose to a tiny fraction.
- The decks sit inside a water jacket; the drinking water is also the shielding.
- An active magnetic shield with superconducting magnets, a portable magnetosphere that deflects charged particles.
- In a solar storm, with hours of warning from monitoring satellites, everyone goes down to the shelter in the central core, the most heavily shielded spot on the ship.

**Impact protection:**

- Long-range radar and lidar detect objects larger than 1 cm thousands of kilometers away; the AI corrects course well in advance.
- A forward plasma field that charges and deflects fine dust before it touches the hull.
- A Whipple shield at both ends, because after The Flip the tail travels in front.

**Heat:** a liquid-metal loop carries the heat from the reactors to the wing radiators.

**Navigation and communication:**

- An AI pilot, with three human pilots in command.
- Position calculated from pulsars, stars that blink with atomic-clock precision; NASA has already tested this technique on the space station.
- Laser communication with Earth. A message takes 3 to 22 minutes to arrive, depending on the distance.

**Safety:**

- A hull divided into 6 airtight compartments that seal themselves.
- 12 escape pods with 30 seats each (360 places), each with its own heat shield and 7 days of life support.
- If the drive fails near Earth, the ship glides to a runway like any airplane.
- Water-mist fire suppression, with no chemicals.

## Passenger experience

A typical 3.5-day trip feels like a spa hotel in total silence, with a single moment of weightlessness and Earth shrinking on the wall.

1. **Boarding:** a ventral stairway lit in aurora green. Every passenger reaches their cabin in under 5 minutes using the core elevators.
2. **Takeoff (40 min):** seated in the cabin's cradle seat. No engine roar, just a gentle pressure against your back. The virtual window shows the blue sky turning black.
3. **The cabin turn:** on leaving the atmosphere, the cradle seats slowly rotate 90° and “down” becomes the tail. The common areas open and the Thermal Baths fill up.
4. **Day 1:** a toast in the Lookout, watching the whole Earth through the Star Dome. Dinner in the Dining Room and a first night in a real bed, in silence.
5. **Day 2 — The Flip:** at the midpoint it is announced with music and a countdown. Ten minutes of floating in the Lookout, or privately in the cabin. It is the photo of the trip.
6. **Day 3:** Mars grows in the window. A morning in the Thermal Baths, an arrival talk in the Auditorium, and the ship's sunset in the Sanctuary.
7. **Mars ramp:** over the last 12 hours, weight gradually drops to 38%. Walking becomes light.
8. **Arrival (40 min):** cradle seats back in flight position, a vertical descent, four legs on red ground.

## Exterior details

Three rules guide every detail, as at Ferrari: nothing is there without a reason, everything you see is aligned with something, and what you don't see is finished as carefully as what you do. Every piece below serves a function, and looks good doing it.

**The wings:**

- **The aurora line as a brushstroke.** It is not the same width from end to end: it begins at the nose as a 2 mm thread, widens to 15 cm at the wing roots, and narrows again to 2 mm at each tip. From above, it looks like a single stroke of a brush.
- **Leaf veins.** The heat pipes under the radiators branch like the veins of a leaf, the most efficient way to distribute a fluid. In the shadow of space, when the reactors are working, those veins glow faintly gold against the white.
- **Sharkskin.** The upper surface carries 0.1 mm micro-grooves aligned with the airflow, which reduce friction in the atmosphere. From a distance they go unnoticed; in grazing light a fine satin sheen appears that is the ship's signature.
- **A trailing edge without gaps.** The elevons have no hinges or slots: they are flexible skin that bends (engineers call it a “morphing wing,” and NASA has already flown it in tests). The wing looks like a single piece even while it is moving.
- **Owl-feather winglets.** The rear edge of each winglet has a 3 mm serration, copied from the feathers of the owl, which flies in silence. In the atmosphere it reduces the whistle of the air at the tips.
- **The winglet fold.** They rise and flatten in exactly 8 seconds, in sync, with the mechanism hidden. At the end comes a soft, damped click, tuned on purpose.
- **The crystal tips.** Each wing ends in a 40 cm teardrop of transparent aluminum where the aurora line ends. Inside are the navigation lights: red on the left and green on the right, with no visible bulb.

**The hull:**

- **Seams aligned to a single point.** Every joint between panels follows a line that radiates from the tip of the nose, like the ribs of a fan. The gap between panels is 0.8 mm across the whole ship.
- **Scales that get smaller.** The black belly tiles are hexagonal and shrink from 30 cm at the tail to 5 cm at the nose, where the heat is greatest. Function draws a gradient, like the scales of a reptile.
- **A nose cut like a gem.** The ceramic tip has 24 polished facets, like a brilliant-cut diamond, and catches the sunlight before any other part.
- **The Dome rim.** The edge of the Star Dome is a single piece of titanium machined from a solid block, with no welds, in a champagne finish. On the inside, invisible from outside, it bears the engraved date and coordinates of the first takeoff.
- **Inlaid lettering.** The name AURELIA is titanium inlaid flush with the hull, not paint. The typeface, Aurelia Sans, was designed for this ship alone and is also used throughout the interior signage.
- **The docking port as a watch.** The ring of the dorsal port has 12 engraved marks, like the bezel of a luxury watch, which the crew uses to line up the docking.
- **Landing gear.** Forged titanium wheels and mirror-polished shock absorbers. The emblem is embossed on the inside of the gear doors: it can only be seen when the ship is on the ground.
- **Flight patina.** With every atmospheric entry, the heat tints the edges of the leading edges with a bronze iridescence, the way titanium changes color when heated. It is calculated so that the ship ages beautifully.

**Light and sound:**

- **The breathing.** At rest, the drive slot pulses very slowly, at 12 breaths per minute, the rhythm of a calm person.
- **The ignition.** The drive's light is born at the center of the slot and runs out to the ends in 3 seconds. Inside, a single soft chord sounds in A (A for Aurelia).
- **The Greeting.** When boarding begins, the aurora line sweeps once along the whole ship, from the nose to the wingtips.
- **The stairway.** Each step lights up in aurora green just as you step on it, and the walnut handrail is kept at 32 °C, the temperature of skin.
- **A signature on each engine.** Each of the four IMA emitters carries a plate with the signature of the engineer who calibrated it, as the great manufacturers do with their engines.

## Interior details

Inside, the rule is that everything you touch is warm, everything that moves does so silently, and everything has its place. That last one is about more than tidiness: twice per trip the floor becomes a wall, and during The Flip everything floats.

**Touch:**

- **Nothing cold under the hand.** Handrails, handles and armrests are walnut, wool or metal warmed to 32 °C. Cold surfaces (stone, ceramic) are only where nobody touches them.
- **Handles made for the palm.** Every handle is machined from champagne aluminum in the shape of a closed hand, with a small notch for the thumb. There is not a single piece of plastic within reach anywhere on the ship.
- **Counted stitches.** The wool upholstery has contrast stitching in aurora thread, with a stitch exactly every 4 mm, identical across all 2,000 seats and headboards.
- **Book-matched wood.** The walnut panels are cut in pairs, so the grain on one side mirrors the other, as in the interiors of luxury cars.

**A place for everything:**

- Every object has its own recess, magnet or niche. When the floor turns, or in weightlessness, nothing falls and nothing flies.
- Carpets and finishes are designed to look good in two orientations: as a floor in cruise and as a wall in the atmosphere.
- The cradle seats rotate in 12 seconds, silently. A line of light gives a 5-second warning before they start to move.
- The tableware has magnetic bases, and the glasses have internal ridges for drinking in zero gravity, like the espresso cup already used on the Space Station.

**Light, sound and scent:**

- **Light without visible bulbs.** All lighting is indirect: no passenger ever sees a light source, only lit surfaces. In an emergency, the floor lines switch from aurora to white and mark the way to the nearest escape pod.
- **Acoustics by space.** Each room has its own tuning. In the Dining Room you hear your own table but not the next one, the Sanctuary dampens echo almost entirely, and in the Auditorium music sounds as it does in a concert hall.
- **Doors that don't slam.** They all close on their own with a magnetic damper and a deep, muffled sound, tuned like the closing door of a luxury car.
- **The scent of Aurelia.** The ship has its own fragrance of cedar, bergamot and white tea, very faint, diffused through the common areas. The Thermal Baths smell of eucalyptus, and the cabins smell of nothing unless the passenger chooses otherwise.

**Objects and rituals:**

- **The basalt key.** Every passenger receives a polished basalt stone, the size of a pebble, engraved with their cabin number. It opens their door and their services, and at the end of the trip they take it home as a keepsake.
- **Two clocks.** Each cabin has two dials: Earth time and Mars time, where a day lasts 24 hours and 39 minutes. Halfway through the trip, the Mars dial becomes the main one.
- **Your sky in the window.** The first time a passenger walks in, the cabin's virtual window shows the sky above their home city at that very moment. Then it switches to the ship's live view.
- **A piece of Mars.** The Lookout bar has a slice of real Martian meteorite inlaid in it: the first piece of Mars you touch travels with you.
- **Sheets and towels.** Bedding in organic cotton and bamboo. The towels are always warm and the water runs hot from the first second, with no waiting.
- **Designed for children, too.** There are handrails and light switches at their height in every common area, in addition to the adult ones.

**Executive Deck:**

- **The table that is a map.** The Decision Room table has the Earth–Mars trajectory inlaid in its basalt, engraved in gold. A point of light moves across it and shows in real time where the ship is.
- **Desks from a single tree.** The desktops of the two offices come from the same walnut trunk, book-matched: the grain continues from one office to the other across the Room.
- **Zero cables.** Wireless charging under the wood and hidden connections in drawers that open at a touch.
- **A physical privacy button** in each office: one touch turns off cameras and microphones, and an amber light confirms that no one is listening.
- **The porthole.** The only private real window is framed in the same champagne titanium as the Dome, with the date of the first takeoff engraved on the inside.

**Hidden (only for those who look):**

- The core staircase has a continuous walnut handrail running through all 22 decks without a single visible joint.
- Under each seat in the Auditorium, a different star from the catalog is engraved, with its name.
- The A chord from the ignition plays again, almost inaudibly, when the ship touches Martian ground.

## Master prompt for 3D modeling

The prompt is written in English because 3D and image tools (Meshy, Tripo, AI-assisted Blender, Midjourney) respond better that way. It is ordered by priority: form, proportions, materials, color, details and setting.

```
AURELIA-300 — interplanetary passenger spacecraft for 300 guests, hero 3D model. Ferrari-level attention to detail: every line aligned, every surface finished.

FORM: a single seamless blended-wing body in an ogival delta planform (Concorde-like ogee curve fused into the hull). No tubular fuselage, no vertical tail. Top view: elongated triangle with continuously curved leading edges, 74° sweep at the root easing to 58° toward the tips. Side view: razor-thin blade with a gentle dorsal hump where the cabin sits, maximum thickness at 60% of length.

PROPORTIONS: length 120 m, wingspan 60 m (2:1), max thickness 12 m, wingtips thinning to 30 cm.

NOSE: sharp 5 m needle tip in matte black ceramic, ending in a 24-facet polished point cut like a brilliant diamond that catches the sunlight. Thin horizontal vision slit of transparent armor at the nose base (no conventional cockpit windshield).

DORSAL: a soft spine ridge running nose to tail. At 30% of length, a flush, frameless teardrop-shaped transparent observation dome, 18 m long, gold-tinted glass held by a single machined titanium rim in champagne finish; through it, a hint of a warm lit lounge. Just aft of the dome, a flush 3 m circular skylight with the same rim.

WINGS: upper surface pearl-white with a faint leaf-vein pattern of heat pipes glowing softly gold beneath the skin; a fine satin micro-riblet texture visible only in grazing light. Seamless morphing trailing edge with no visible hinges or gaps. Folding winglets raised 25°, their rear edges finely serrated like owl feathers. Each wingtip ends in a 40 cm clear crystal teardrop with an inner red (left) or green (right) glow.

THE AURORA LINE: where white meets black, one continuous iridescent stripe drawn like a single brushstroke — a 2 mm hairline at the nose, widening to 15 cm at the wing roots, tapering back to 2 mm at each crystal wingtip. Structural color shifting green to turquoise to blue with viewing angle (#0E7C61 → #1FB5A8 → #3A6FD8), faintly self-illuminated.

HULL: upper surface pearl-white satin ceramic (#F2F0EA). All panel seams radiate from the nose tip like the ribs of a fan, with uniform 0.8 mm gaps. Underside, nose and leading edges matte obsidian black (#121315); the belly is covered in hexagonal ceramic tiles that shrink smoothly from 30 cm at the tail to 5 cm at the nose, like reptile scales. A faint bronze heat patina along the leading edges. Champagne gold (#C9A24A) only on glass films, the dome rim and the lettering.

TAIL: nearly straight trailing edge with a 40 m horizontal slot at the center that glows soft cyan-white (#CFF6FF), brightest at the center and fading toward the ends — the propulsion emitter. No nozzles.

BRANDING: the name "AURELIA" in thin, widely spaced letters of inlaid champagne titanium, flush with the hull, on the upper surface near the tail, next to an emblem: a letter A formed by the ship's own top-view silhouette inside a fine ring. Registration AUR-300-01 on the belly in barely visible graphite.

DETAILS: retracted landing gear doors flush with the belly; a flush dorsal docking port near the tail ringed with 12 engraved index marks like a luxury watch bezel; no visible rivets, antennas or greebles. Clean, monolithic, aerospace-grade surfaces.

STYLE & SCENE: photorealistic, premium industrial design, the elegance of a Ferrari crossed with a stealth aircraft. Shown in low Earth orbit, three-quarter front view from slightly above, Earth's blue limb and Mars as a small red dot in the background, hard sunlight with deep shadows, PBR materials, 8K render.

AVOID: rocket nozzles, flames, exhaust plumes, tubular fuselage, vertical tail fin, visible thrusters, visible hinges, sci-fi greebles, weapons, glossy plastic look, cartoon style.
```

**Interior prompts.** The first paragraph sets the shared design language; after that, one scene is requested at a time.

```
AURELIA-300 — interior scenes of a 300-guest interplanetary spacecraft.

SHARED DESIGN LANGUAGE: warm minimalism, closer to a Japanese onsen hotel than to a sci-fi set, with Ferrari-level craftsmanship. Book-matched walnut panels whose grain mirrors side to side (#6B4A33), ivory wool upholstery with fine aurora-teal contrast stitching (#EDE6D8), graphite floors (#2B2D31), thin aurora-teal light lines at floor level (#1FB5A8), champagne-gold machined aluminum handles shaped for the palm (#C9A24A). Only indirect light: no visible light sources. Gently curved walls following a lens-shaped floor plan 40 m wide, ceilings 2.4 m. Every object sits in its own recess. Photorealistic architectural photography, 8K. No visible screws, no plastic, no clutter, no neon, no holograms.

1. PRINCIPAL CABIN — OFFICE: private executive office, book-matched walnut desk with no visible cables, ergonomic pivoting cradle chair, 49-inch curved screen with the camera hidden behind the panel, a slim console showing live ship status, a 1.2 m round real porthole framed in champagne titanium with stars outside, a small physical privacy button glowing amber, a walnut door open to the adjoining boardroom.
2. PRINCIPAL CABIN — BEDROOM AND BATH: king bed on a pivoting cradle platform, full wall showing a live view of Earth, two clock faces on the wall (Earth time and Mars time), basalt double vanity, freestanding soaking tub for two, glass steam room.
3. DECISION ROOM: boardroom for 10, oval walnut table with a basalt inlay engraved in gold with the Earth–Mars trajectory and a small point of light marking the ship's position, pivoting cradle chairs, an 8 m wraparound video wall showing remote participants life-size at eye level, total acoustic calm, doors on both ends to two private offices.
4. MIRADOR: lounge under an 18 m teardrop glass dome with Earth filling the view, low sofas, a curved bar inlaid with a polished slice of Martian meteorite, six private two-seat alcoves along the edge.
5. SANCTUARY: circular silent room for 40, pale wood and wool felt, floor cushions in concentric rings, a single 3 m skylight showing real stars, no religious symbols.
6. THERMAL BATHS: bathhouse for 60, hot pool with rising steam, cold plunge, cedar sauna, thin basalt slabs, rain showers in full-height private stalls, warm amber light.
7. VERTICAL FARM: two-level grow deck, six-tier aeroponic racks of lettuce, tomatoes, strawberries and herbs under warm-white and pink LED light, a walkway between racks, a glass-walled bioreactor room glowing softly in the background.
8. GARDEN: living garden deck, circular walking path, herb beds, a small tea house set for a dinner for two, daylight-like ceiling.
9. SUITE: 20 m² cabin, king bed, bathtub for two, one full wall showing a live view of space, pivoting cradle seats folded flush into the wall, a polished basalt pebble key on the nightstand.
10. DOUBLE CABIN: 11 m² cabin, convertible bed, compact bathroom with rain shower, wall-size virtual window, two pivoting cradle seats.
11. DINING ROOM: 150-seat restaurant with an open kitchen, long shared tables and tables for two, ridged zero-g glasses and magnetic-base plates, fresh greens from the farm on the pass.
12. CLINIC: calm medical bay with six beds, seamless ceramic surfaces, copper-alloy handles, soft daylight, nothing cluttered.
13. CORE STAIRCASE: a spiral stair through a light well, one continuous walnut handrail with no visible joints rising out of view.
```

**Additional views to request later:** an orthographic top plan, a side profile with dimensions, a bottom view, and a longitudinal section showing the 22 decks, the central core and the reactors.

**Short prompt for quick images:** Photorealistic interplanetary spacecraft AURELIA-300, seamless ogival delta blended-wing body, pearl-white top, matte black ceramic belly, iridescent green-to-blue pinstripe along the leading edge, gold-tinted teardrop observation dome with a warm lit lounge inside, glowing cyan-white slot at the trailing edge, no rocket nozzles, orbiting Earth, cinematic hard sunlight, 8K.
