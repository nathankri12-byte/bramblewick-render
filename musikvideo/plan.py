import json
R="an original slim humanoid robot, scratched matte grey metal, smooth oval head, two round cold blue glowing eyes, round lamp in the chest"
Y="an original slim humanoid robot, scratched matte grey metal, smooth oval head, two round warm yellow glowing eyes, glowing yellow lamp in the chest"
S=". still from a modern 3D animated feature film, stylised world, dramatic volumetric light, detailed textures, cinematic wide composition, clearly animated, no text, no letters, no watermark"
M=", animated film motion, smooth, stable lighting, objects keep their shape, sharp"
K=[ # name, bild, bewegung ('' = nur Foto)
("h_tor","a colossal riveted steel city gate towering in grey fog, empty wide foreground, eye level, muted colours",""),
("h_boxen","a giant wall of old loudspeakers stacked in the ruins of a city, warm yellow light glowing from inside, empty concrete floor in front, eye level",""),
("h_gasse","a narrow night alley in a futuristic city, blue moonlight, wet ground with reflections, rooftops visible above, empty foreground",""),
("h_haus","a sunny building site of a beautiful wooden timber house in the middle of a city, empty foreground, warm morning light",""),
("h_pflanze","a wide cracked asphalt city street at golden sunrise with green plants growing out of the cracks, empty foreground",""),
("h_gruen","a wide futuristic city square overgrown with lush green plants and flowers, huge loudspeakers with yellow light, golden sunrise, empty foreground",""),
("h_dach","a flat rooftop high above a grey futuristic city, heavy clouds, empty foreground",""),
("flug","view from high above a grey futuristic ruined city with tall towers, morning fog, first person flying forward between the towers","the view flies forward fast between the towers"),
("stadt","wide view over a grey ruined futuristic city in thick morning fog, broken towers","the view glides slowly forward, fog drifts"),
("keim","macro shot of a tiny bright green seedling in a crack of grey wet asphalt, everything else colourless","the seedling sways gently, slow push in"),
("dach3",f"three robots standing side by side on a rooftop edge against a dark stormy sky, each one {R}","the robots stand still, their blue eyes glow brighter, clouds move"),
("jet","an original rounded futuristic flying car, dented and rusty, orange and grey, hovering above a grey ruined street","the flying car lifts off and dust swirls below it"),
("alte","three elderly animated characters in old coats warming their hands at a fire barrel on a grey city street, dignified, soft light","the fire flickers, they rub their hands"),
("muell","endless fields covered with piles of rubbish under a heavy grey sky, desaturated","plastic bags blow across the field"),
("vogel","a bare dead tree with an empty bird nest in front of a dull grey sea and dark clouds, desaturated","the thin branches sway in the wind"),
("koepfe",f"a row of identical robots on a foggy street, each one {R}","the robots slowly turn their heads towards the viewer"),
("boxan","close-up of a giant wall of old loudspeakers in the dark, warm yellow light bursting from the speaker cones","the speaker cones vibrate strongly and the yellow light flares up"),
("frost",f"close-up of the face of {R}, thin frost on the metal, cold blue light","cold vapour drifts, the blue eyes flicker"),
("arme",f"{R}, standing in a ruined street, warm yellow light shining onto it from the front, surprised","the robot slowly lowers its arms and tilts its head"),
("fuchs","an animated red fox standing in a grey ruined street, warm yellow light behind it","the fox turns its head and its ears twitch"),
("menge","a cheerful crowd of adult animated characters dancing on a city street at night, yellow light, confetti","they dance and raise their arms"),
("nacht",f"a futuristic city at night seen from the street, on every rooftop stands a robot with cold blue glowing eyes, searchlights in the dark blue sky","searchlights sweep across the sky"),
("globus",f"several robots around a glowing blue hologram of a planet in a dark hall, each one {R}","the hologram rotates slowly"),
("rauch","an empty night street with closed shutters and drifting smoke, cold blue light, nobody there","the smoke drifts slowly"),
("asphalt","endless grey asphalt and concrete blocks to the horizon, no plants, gloomy blue evening, seen from above","the view glides forward over the asphalt"),
("holzhaus","an elderly animated man with a grey beard wrapped in a blanket inside a cosy wooden house, warm lamp light, relieved smile","he breathes out and smiles"),
("durch","a strong green plant breaking through cracked grey asphalt in the middle of a city street, golden sunlight","the leaves unfold and small stones roll aside"),
("knie",f"{R}, kneeling in front of a small glowing green plant on a grey street, careful and curious","the robot carefully reaches out one finger to the plant"),
("augen",f"extreme close-up of the face of {Y}, amazed, golden light","the yellow eyes glow brighter"),
("dachgelb",f"a futuristic city at dawn, on every rooftop stands a robot with warm yellow glowing eyes, golden sky","the yellow eyes glow brighter, clouds move"),
("tanz",f"{Y}, dancing happily on a green city street full of plants, golden sunrise","the robot dances joyfully from side to side"),
("tanz2",f"three robots dancing together on a city square with flowers, golden light, each one {Y}","the robots dance in rhythm and raise their arms"),
("umarm",f"elderly and adult animated characters hugging and laughing together with {Y} on a green street, sunrise","they hug and laugh"),
("hirsch","an animated deer standing calmly on a city street overgrown with flowers and green plants, golden sunrise","the deer lifts its head"),
("gruenstadt","tall futuristic city buildings covered in lush green plants, waterfalls and flowers, birds in the golden sky","the view rises slowly, birds fly past"),
]
json.dump(dict(id="mv",breite=832,hoehe=480,bilder=33,einstellungen=[dict(nr=i,name=n,seed=4200+i,bild=b+S,bewegung=(m+M) if m else "",) for i,(n,b,m) in enumerate(K)]),open("musikvideo/plan.json","w"),indent=1); print(len(K))
