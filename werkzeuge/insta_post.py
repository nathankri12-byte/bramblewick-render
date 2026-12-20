"""Postet die nächste noch nicht gepostete Folge als Instagram-Reel (Instagram API with Instagram Login).
Braucht Secrets IG_USER_ID, IG_TOKEN. Merkt sich gepostete Folgen in insta_gepostet.txt (Zweig ergebnisse)."""
import os, re, sys, time, json, subprocess, urllib.request, urllib.parse, ast
API = "https://graph.facebook.com/v23.0"   # Token aus Unified Login (EAA...)
UID, TOK = os.environ.get("IG_USER_ID") or "17841464298216240", os.environ["IG_TOKEN"]
REPO = os.environ.get("GITHUB_REPOSITORY", "nathankri12-byte/bramblewick-render")

def call(path, data=None):
    url = f"{API}/{path}"
    if data is None:
        url += ("&" if "?" in url else "?") + "access_token=" + TOK; req = urllib.request.Request(url)
    else:
        data = dict(data, access_token=TOK); req = urllib.request.Request(url, urllib.parse.urlencode(data).encode())
    try:
        return json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        print("Fehler:", e.read().decode()); raise

erg = sys.argv[1]   # Pfad zum ausgecheckten Zweig ergebnisse
videos = sorted(re.findall(r"folge-(\d+)\.mp4", " ".join(os.listdir(os.path.join(erg, "videos")))))
gep_f = os.path.join(erg, "insta_gepostet.txt")
gep = open(gep_f).read().split() if os.path.exists(gep_f) else ["010"]
offen = [n for n in videos if n not in gep]
if not offen: print("Nichts offen."); sys.exit(0)
n = offen[0]
src = open(f"folgen/{n}/plan.py").read()
cap = ast.literal_eval(re.search(r"CAPTION = (\(.*?\)|\".*?\")\n", src, re.S).group(1))
cap += "\n\n#ai #aianimation"   # KI-Hinweis (das KI-Label-Häkchen gibt es in der Schnittstelle nicht)
url = f"https://raw.githubusercontent.com/{REPO}/ergebnisse/videos/folge-{n}.mp4"
c = call(f"{UID}/media", {"media_type": "REELS", "video_url": url, "caption": cap, "share_to_feed": "true"})
cid = c["id"]
for _ in range(60):
    st = call(f"{cid}?fields=status_code,status")
    print(st)
    if st.get("status_code") == "FINISHED": break
    if st.get("status_code") == "ERROR": sys.exit("Instagram meldet Fehler beim Verarbeiten.")
    time.sleep(10)
p = call(f"{UID}/media_publish", {"creation_id": cid})
print("Gepostet:", n, p)
open(gep_f, "a").write(n + "\n")
