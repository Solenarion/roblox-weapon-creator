"""Concept art with Codex, on the person's own computer. Needs only Python's standard library; without Python, Blender runs it too:
    "<blender>" -b -P concept.py -- status FOLDER

  status FOLDER                                 is Codex here, which pictures and prompts are there
  draw FOLDER NAME --allowed [PICTURE ...]      sends FOLDER/concept/NAME.txt with the pictures to Codex and saves FOLDER/concept/NAME.png (1-3 minutes)
--allowed is a promise: the person said yes, in this conversation, to using their Codex account for this many pictures.
CODEX (environment) names the program when it isn't found by itself.
"""
import glob, json, os, shutil, subprocess, sys, time

def codex():
    named = os.environ.get("CODEX")
    if named: return named if os.path.isfile(named) else None
    places = glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", "-"), "OpenAI", "Codex", "bin", "*", "codex.exe")) + glob.glob("/Applications/Codex.app/Contents/Resources/codex")
    return shutil.which("codex") or (max(places, key=os.path.getmtime) if places else None)

def draw(C, name, pics):
    """One Codex turn, one picture. Codex may only read; this script fetches the picture itself."""
    exe = codex() or sys.exit("Codex isn't on this computer: give the person the prompt from concept/%s.txt instead" % name)
    folder = os.path.join(C, "concept"); text = open(os.path.join(folder, name + ".txt"), encoding="utf-8").read(); lost = [p for p in pics if not os.path.isfile(p)]
    if lost: sys.exit("no such picture: " + ", ".join(lost))
    call = [exe, "exec", *[w for p in pics for w in ("-i", os.path.abspath(p))], "--json", "--ignore-user-config", "--skip-git-repo-check", "-s", "read-only", "-C", folder, "-"]      # -i takes several files, so it may not stand right before the -
    t = time.time()
    try: done = subprocess.run(call, input=text, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    except subprocess.TimeoutExpired: sys.exit("Codex took more than 15 minutes and was stopped. Ask before trying again")
    thread = None
    for l in done.stdout.splitlines():
        try: r = json.loads(l)
        except ValueError: continue
        if isinstance(r, dict) and r.get("type") == "thread.started": thread = r.get("thread_id")
    home = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
    made = sorted((p for e in ("png", "webp", "jpg") for p in glob.glob(os.path.join(home, "generated_images", thread or "-", "**", "*." + e), recursive=True)), key=os.path.getmtime)
    if not made: sys.exit("Codex made no picture. It said:\n" + (done.stdout[-1500:] + done.stderr[-800:]).strip() + "\nDon't repeat it without asking.")
    to = os.path.join(folder, name + os.path.splitext(made[-1])[1]); n = 1
    while os.path.exists(to): n += 1; to = os.path.join(folder, f"{name}-{n}" + os.path.splitext(made[-1])[1])      # nothing is overwritten
    shutil.copy(made[-1], to); print(f"{to}  ({time.time() - t:.0f} s)" + (f"; {len(made)} pictures were made, all in {os.path.dirname(made[-1])}" if len(made) > 1 else ""))

def main(a):
    if len(a) < 2 or a[0] not in ("status", "draw"): sys.exit(__doc__)
    C = os.path.abspath(a[1])
    if a[0] == "status": print("codex:", codex() or "not on this computer"); print("concept:", ", ".join(sorted(os.path.basename(p) for p in glob.glob(os.path.join(C, "concept", "*")))) or "empty"); return
    if "--allowed" not in a: sys.exit("Codex runs on the person's own account: ask first, then add --allowed")
    r = [x for x in a[2:] if x != "--allowed"]; draw(C, r[0], r[1:]) if r else sys.exit("which prompt?")
if __name__ == "__main__": main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
