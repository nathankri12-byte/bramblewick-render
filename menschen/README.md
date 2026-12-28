# Film mit Menschen (KNUX)
Drehbuch rein, Film raus. Jede Szene rechnet auf einem eigenen GitHub-Rechner.
- Drehbuch: `filme/<name>.json` (Text, Bildbeschreibung und Bewegung je Szene). `bis` kürzt einen Clip, wenn am Ende ein KI-Fehler ist. Liegt `filme/<name>/<szene>.png` bereit, wird dieses Bild bewegt.
- Start: Änderung an einem Drehbuch im Zweig `film` hochladen. Ergebnis: Zweig `film-ergebnis`, Datei `film.mp4`.
- Modelle: Z-Image-Turbo (Foto), Wan 2.2 TI2V 5B Turbo (Bewegung), Qwen3-TTS VoiceDesign (Stimme), alle Apache 2.0. Rechenprogramm: stable-diffusion.cpp.
- Clips immer ansehen, bevor ein Film rausgeht. Der Hinweis „Mit KI erstellt“ bleibt im Bild.
- Das Repo ist öffentlich: keine vertraulichen Kundendaten ins Drehbuch.
