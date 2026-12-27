# Täglicher Ablauf – Bramblewick Stories (für Claude-Läufe)

Sprache mit der Inhaberin: Deutsch, kurze Sätze. Erzählsprache der Folgen: Englisch.
Posten machen andere Abläufe: YouTube = Aufgabe „YouTube vorplanen“ (Mac), Instagram = GitHub-Workflow posten.yml (ab 17 Uhr Berlin eine Folge; bei Rückstand zusätzlich eine ab 12 Uhr).
Produktion postet NICHT und startet posten.yml NICHT.

## Produktion einer Folge
1. Lies trainer/WISSEN.md, .claude/agents/trainer.md, .claude/agents/skript.md, den neuesten trainer/bericht-*.md und die letzten 3 folgen/NNN (skript.md, plan.py, anim3d.py). Folge 010/011 = Vorlage für Technik und Look A (Pflaster/Ziegel, schlichte Gesichter, stadt2.py).
2. TRAINER: neue Zahlen in trainer/zahlen-*.md auswerten; trainer/bericht-JJJJ-MM-TT.md mit 3–5 konkreten Verbesserungen schreiben. Nur echte Zahlen, Schätzungen markieren.
3. SKRIPT: nächste freie Nummer NNN. Absurde eigene Regel mit großem sichtbaren Konzept; gegen trainer/daten/transkripte.json und eigene Folgen auf Ähnlichkeit prüfen. Satz 1 „In this town, everybody … Except me.“, Satz 2 „Huss. Huss. Huss.“, dann „You see, …“-Gags, „Then there's me“, Auslöser mit Frist, Steigerung, Wendung, Callback-Ende. Held Eli. Jugendfrei, keine echten Marken/Roblox-Namen. 70–90 s.
4. BAU: folgen/NNN/skript.md, plan.py (STIMME kokoro:am_adam, SPEEDUP 1.38, FPS_ANIM 30, MUSIK_AN False, CAPTION, YT_TITEL), anim3d.py, aufbereiten.py. Kokoro-Modelle: GitHub-Release thewh1teagle/kokoro-onnx model-files-v1.0 nach werkzeuge/kokoro/. Stimme lokal testen, 4–6 Probebilder (`python3 anim3d.py probe <szene> <t> 30`) ansehen und Fehler beheben.
5. Commit + Push, Render starten:
   gh api -X POST repos/nathankri12-byte/bramblewick-render/actions/workflows/render.yml/dispatches -f ref=main -f "inputs[folge]=NNN" -f "inputs[teile]=20"
   Status prüfen bis fertig. Bei Fehler: Log lesen, beheben, neu starten.
6. Video holen: git fetch origin ergebnisse:refs/remotes/origin/ergebnisse → videos/folge-NNN.mp4; 3 Standbilder prüfen.

## YouTube-Kanal
Richtiger Kanal: siehe YOUTUBE_KANAL.txt (bramblewickstories@gmail.com, UCJ09JDHeKcDPz-8DlAO3Apg).
NIEMALS das Konto „Edda“ / kickoff@edda.team oder dessen alten Kanal benutzen. Alte Einträge: gepostet_edda_alt.txt.

## Meldungen
- Die Inhaberin will KEINE Nachrichten im Chat und KEINE Push-Meldungen, wenn alles klappt. Kein SendUserMessage, kein SendUserFile bei Erfolg.
- NUR bei einem Fehler, den du nicht selbst beheben kannst: Fehler-Mail auslösen mit
  gh api -X POST repos/nathankri12-byte/bramblewick-render/actions/workflows/fehler.yml/dispatches -f ref=main -f "inputs[text]=<kurz auf Deutsch, was kaputt ist, max. 120 Zeichen>"
  (GitHub schickt dann eine Mail an das GitHub-Konto der Inhaberin.)

## Grenzen
Nichts Kostenpflichtiges buchen, nur Python-Pakete im Arbeitsbereich installieren, keine Konten anlegen, keine Einstellungen ändern, nichts löschen.
