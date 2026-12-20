"""YouTube über die offizielle Schnittstelle.
python yt_upload.py pruefen            -> zeigt nur den verbundenen Kanal (kein Upload)
python yt_upload.py hochladen <erg-ordner>  -> lädt die nächste noch nicht hochgeladene Folge hoch (öffentlich)
Braucht Secrets YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Achtung: Bis Google das Projekt geprüft hat, sperrt YouTube API-Uploads auf „privat“."""
import os, re, sys, json, ast, urllib.request, urllib.parse

def token():
    d = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", d))["access_token"]

def api(url, tok, data=None, headers=None, method=None):
    h = {"Authorization": "Bearer " + tok}; h.update(headers or {})
    r = urllib.request.Request(url, data, h, method=method)
    try:
        return urllib.request.urlopen(r, timeout=600)
    except urllib.error.HTTPError as e:
        sys.exit("Fehler: " + e.read().decode()[:500])

tok = token()
if sys.argv[1] == "pruefen":
    j = json.load(api("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", tok))
    print("Verbunden mit Kanal:", [(c["id"], c["snippet"]["title"]) for c in j.get("items", [])]); sys.exit(0)

erg = sys.argv[2]
videos = sorted(re.findall(r"folge-(\d+)\.mp4", " ".join(os.listdir(os.path.join(erg, "videos")))))
gep = open("gepostet.txt").read() if os.path.exists("gepostet.txt") else ""
offen = [n for n in videos if not re.search(rf"^{n}\b", gep, re.M)]
if not offen: print("Nichts offen."); sys.exit(0)
n = offen[0]; src = open(f"folgen/{n}/plan.py").read()
titel = ast.literal_eval(re.search(r"YT_TITEL = (\".*?\")\n", src).group(1))
cap = ast.literal_eval(re.search(r"CAPTION = (\(.*?\)|\".*?\")\n", src, re.S).group(1))
titel = (titel + " #shorts")[:100]
body = {"snippet": {"title": titel, "description": cap + "\n\nAnimated with AI tools (voice: AI).\n#shorts", "categoryId": "1"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
vid = open(os.path.join(erg, "videos", f"folge-{n}.mp4"), "rb").read()
r = api("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", tok,
        json.dumps(body).encode(), {"Content-Type": "application/json", "X-Upload-Content-Type": "video/mp4",
                                     "X-Upload-Content-Length": str(len(vid))}, "POST")
up = r.headers["Location"]
j = json.load(api(up, tok, vid, {"Content-Type": "video/mp4"}, "PUT"))
print("Hochgeladen:", n, j["id"], j["status"])
open("gepostet.txt", "a").write(f"{n} API https://youtube.com/shorts/{j['id']}\n")
