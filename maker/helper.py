"""The part of ReReSkate that builds: waits for a look made in the game's menu and turns it into a character.
Reads request.json {id, box, title, look} and answers in status.json {id, state, step, variant, message, alive},
both in the mod's own data folder. For the menu it also draws the character while he is being dressed:
preview.json {n, box, look | surprise} -> live/preview_<n % 4>.png and shown.json {n, box, look, file}.
clip.json {id, copy = a code | nothing} -> clipped.json {id, code | copied | none}: only when a button in the window is pressed.
python helper.py   (ReReSkate.cmd starts it; it ends by itself when the game is closed)"""
import base64, ctypes, json, os, re, shutil, socket, struct, subprocess, sys, tempfile, threading, time
from pathlib import Path
import where, worn
from where import DATA, GAME, HERE, PAGES


def problem(r):
    """What is wrong with a request, or None."""
    if not isinstance(r, dict) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(r.get("id", ""))): return "no usable id"
    if r.get("box") not in PAGES: return "unknown box"
    if not isinstance(r.get("title"), str) or not isinstance(r.get("look"), dict): return "no title or look"


def put(folder, name, data):
    """Whole or not at all: the game may be reading it this very moment."""
    half = Path(folder) / (name + ".tmp"); half.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
    for _ in range(20):
        try: return os.replace(half, Path(folder) / name)
        except PermissionError: time.sleep(.05)



CODE = re.compile(r"BX[A-Z]\d(?:-[A-Z0-9]{1,40}){1,30}", re.I)
def clipboard(put_there=None):
    """The words on the Windows clipboard; or puts these there and gives them back."""
    u, k, P = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.c_void_p
    u.OpenClipboard.argtypes = [P]; u.GetClipboardData.restype = P; u.SetClipboardData.argtypes = [ctypes.c_uint, P]; u.SetClipboardData.restype = P
    k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]; k.GlobalAlloc.restype = k.GlobalLock.restype = P
    k.GlobalLock.argtypes = k.GlobalUnlock.argtypes = k.GlobalSize.argtypes = [P]; k.GlobalSize.restype = ctypes.c_size_t
    for _ in range(20):   # another program may have it for a moment
        if u.OpenClipboard(None): break
        time.sleep(.05)
    else: raise OSError("the clipboard is busy")
    try:
        if put_there is None:
            h = u.GetClipboardData(13); p = h and k.GlobalLock(h)   # 13: text
            if not p: return ""
            try: return ctypes.string_at(p, min(k.GlobalSize(h), 200000) // 2 * 2).decode("utf-16-le", "replace").split("\0")[0]
            finally: k.GlobalUnlock(h)
        b = (put_there + "\0").encode("utf-16-le"); h = k.GlobalAlloc(2, len(b)); p = k.GlobalLock(h)
        ctypes.memmove(p, b, len(b)); k.GlobalUnlock(h); u.EmptyClipboard()
        if not u.SetClipboardData(13, h): raise OSError("the clipboard took nothing")
        return put_there
    finally: u.CloseClipboard()


class Helper:
    def __init__(self, folder, build, clock=time.time, draw=None, clip=clipboard):
        self.folder, self.build, self.clock, self.draw, self.drawn, self.clip, self.clipped = Path(folder), build, clock, draw, None, clip, None
        self.lock, self.greeted = threading.Lock(), False
        self.folder.mkdir(parents=True, exist_ok=True)
        old = self.read("status.json") or {}
        # A build that was cut short is not an answer: it is done again.
        self.answer = old if old.get("state") in ("ready", "failed") else {"state": "idle"}

    def read(self, name):
        try: r = json.loads((self.folder / name).read_text("utf-8"))
        except (OSError, ValueError): return None
        return r if isinstance(r, dict) else None

    def say(self, **answer):
        with self.lock:
            if answer: self.answer = answer
            put(self.folder, "status.json", {**self.answer, "alive": self.clock()})

    def asked(self):
        """When the window last asked. Not its number: that starts at 1 again with every game."""
        try: return (self.folder / "preview.json").stat().st_mtime_ns
        except OSError: return None

    def fresh(self):
        """A new start: what was asked and answered in an earlier game no longer counts."""
        self.drawn = self.asked(); (self.folder / "shown.json").unlink(missing_ok=True)
        self.clipped = (self.read("clip.json") or {}).get("id")

    def codes(self):
        """Paste or copy a character code. Of what is on the clipboard only a code goes to the game, never anything else."""
        r = self.read("clip.json")
        if r is None or not isinstance(r.get("id"), str) or r["id"] == self.clipped: return
        self.clipped, answer = r["id"], {"id": r["id"], "none": True}
        try:
            if r.get("copy") is None:
                if m := CODE.search(self.clip()): answer = {"id": r["id"], "code": m[0]}
            elif isinstance(r["copy"], str) and CODE.fullmatch(r["copy"]): self.clip(r["copy"]); answer = {"id": r["id"], "copied": True}
        except OSError: pass
        put(self.folder, "clipped.json", answer)

    def preview(self):
        """True when there was something to draw."""
        stamp = self.asked()
        if not self.draw or stamp is None or stamp == self.drawn: return False
        r = self.read("preview.json")
        if r is None or not isinstance(r.get("n"), int) or r.get("box") not in PAGES: return False
        self.drawn = stamp; name = f"live/preview_{r['n'] % 4}.png"   # in a folder: the game takes no picture straight from the top one
        (self.folder / "live").mkdir(exist_ok=True)
        try: look, picture = self.draw(r["box"], None if r.get("surprise") else r.get("look"))
        except Exception as e: put(self.folder, "shown.json", {"n": r["n"], "box": r["box"], "wrong": str(e)[:200]}); return True
        put(self.folder, name, picture); put(self.folder, "shown.json", {"n": r["n"], "box": r["box"], "look": look, "file": name})
        return True

    def tick(self):
        r = self.read("request.json")
        if r is None or problem(r) or r["id"] == self.answer.get("id"):
            if not self.greeted: self.greeted = True; self.say()
            return
        i = r["id"]
        self.say(id=i, state="building", step="Starting")
        try: variant = self.build(r, lambda text: self.say(id=i, state="building", step=text))
        except Exception as e: return self.say(id=i, state="failed", message=str(e)[:200] or type(e).__name__)
        self.say(id=i, state="ready", variant=variant)


def run(log, *words):
    with open(log, "a", encoding="utf-8") as f:
        code = subprocess.run([str(w) for w in words], stdout=f, stderr=subprocess.STDOUT, timeout=900,
                              creationflags=0x08000000 | 0x4000).returncode  # no window, and the game goes first
    if code: raise RuntimeError(f"{Path(str(words[0])).stem} stopped, see {Path(log).name}")


# The page's own animation only runs while a picture is made: nobody sees it, and the game needs the computer.
STILL = """(()=>{const real=window.requestAnimationFrame.bind(window);let on=true,wait=[];
window.requestAnimationFrame=f=>on?real(f):wait.push(f);
window.__run=v=>{on=v;if(v){const w=wait;wait=[];w.forEach(f=>real(f))}}})()"""


class Creators:
    """The box creators' own pages in one hidden browser, only read. Everything here runs on one thread."""
    def __init__(self): self.p = self.b = None; self.pages = {}
    def page(self, box):
        if not self.b:
            from playwright.sync_api import sync_playwright
            self.p = sync_playwright().start(); self.b = self.p.chromium.launch(**where.BROWSER, args=["--use-gl=angle", "--use-angle=d3d11", "--enable-gpu"])
        if box not in self.pages:
            g = self.b.new_page(viewport=dict(width=700, height=900)); g.add_init_script(STILL); g.goto(PAGES[box].as_uri() + "#skip")
            g.wait_for_function("window.toybox", timeout=60000); self.pages[box] = g
        return self.pages[box]
    def close(self):
        if self.b: self.b.close(); self.p.stop()
        self.b = None; self.pages = {}
    def dress(self, box, look):
        g = self.page(box); g.evaluate("__run(true)")
        g.evaluate("L=>{toybox.set(L||toybox.surprise());toybox.rest()}", look)
        try: g.wait_for_function("!toybox.busy()", timeout=8000)
        except Exception: pass
        g.wait_for_timeout(120)
        return g
    def draw(self, box, look):
        g = self.dress(box, look)
        r = g.evaluate("""async()=>{let r=await toybox.snap(900,1000,false,true);if(r instanceof HTMLCanvasElement)r=r.toDataURL();
            if(r instanceof Blob)r=await new Promise(o=>{const f=new FileReader();f.onload=()=>o(f.result);f.readAsDataURL(r)});return[JSON.parse(JSON.stringify(toybox.look)),r]}""")
        g.evaluate("__run(false)")
        return r[0], base64.b64decode(r[1].split(",")[1])
    def save(self, box, look, to):
        """The creators' own save function."""
        g = self.dress(box, look); g.wait_for_timeout(600)
        want = {k: v for k, v in look.get("w", {}).items() if v}
        got = {k: v for k, v in g.evaluate("toybox.look")["w"].items() if v}
        if got != want: raise RuntimeError("two of the pieces do not go together")
        data = base64.b64decode(g.evaluate("async()=>{const u=new Uint8Array(await toybox.model(toybox.look,0,'character'));let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(s)}"))
        inside = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
        if inside["asset"]["extras"]["license"] != "VPL": raise RuntimeError("one of the pieces may not be used in games")
        to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(data)


creators = Creators()


POSES = ["High kicks", "Crouch walk", "Kneel", "Jumping jacks"]


def lighter(text):
    """make_light.py for skating. Its search for never seen pieces tries 24 poses for every move there is; 8 bent and stretched ones do.
    And the empty space in the picture gets the colour of the piece beside it, or black creeps into the edges from further away."""
    for find, put_in in ((r"(?m)^POSES = \[.*\]$", f"POSES = {POSES}"), (r"render\.bake\.margin = 8\b", "render.bake.margin = 64"), (r"type='EMIT', margin=8\b", "type='EMIT', margin=64")):
        text, n = re.subn(find, put_in, text)
        if n != 1: raise RuntimeError("make_light.py has changed")
    return text


def only_moves(glb, names):
    """The same model with only these moves: skating brings its own, and 213 of them take long to read."""
    n = struct.unpack("<I", glb[12:16])[0]; j = json.loads(glb[20:20 + n]); rest = glb[20 + n:]
    j["animations"] = [a for a in j.get("animations", []) if a["name"] in names]
    if len(j["animations"]) != len(names): raise RuntimeError("the test poses are missing")
    head = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); head += b" " * (-len(head) % 4)
    return struct.pack("<III", 0x46546C67, 2, 20 + len(head) + len(rest)) + struct.pack("<II", len(head), 0x4E4F534A) + head + rest


def build(request, step):
    box, name = request["box"], "character"
    work = Path(tempfile.mkdtemp(prefix="rereskate_")); log = DATA / "last_build.txt"; log.write_text("")
    try:
        step("Dressing (1 of 3)"); creators.save(box, request["look"], work / box / name / f"{name}.glb"); _, photo = creators.draw(box, request["look"])
        # make_light.py writes beside itself, so it works from a copy and the box folders stay untouched.
        (work / "make_light.py").write_text(lighter(where.LIGHT.read_text("utf-8")), "utf-8"); shutil.copy(where.MOVES[box], work / box / "moves_by_group.json")
        saved = work / box / name / f"{name}.glb"; saved.write_bytes(only_moves(saved.read_bytes(), POSES))
        (work / box / "light").mkdir(exist_ok=True); worn.write(saved.read_bytes(), request["look"], work / box / "light" / f"{name}.worn.json")
        step("Getting ready to skate (2 of 3)")
        run(log, where.BLENDER, "-b", "--factory-startup", "-t", "4", "--python-exit-code", "1", "--python", work / "make_light.py", "--", f"{box}/{name}")
        step("Going into the game (3 of 3)")
        (work / box / "light" / f"{name}.png").write_bytes(photo)   # its picture lies beside the model, as in the box folders
        run(log, sys.executable, HERE / "build_character.py", work / box / "light" / f"{name}.glb", request["title"], "--game", GAME)
        ready = re.findall(r"^READY (\S+)", log.read_text("utf-8", "replace"), re.M)
        if not ready: raise RuntimeError("the build gave no character")
        (DATA / "photos").mkdir(exist_ok=True); put(DATA / "photos", ready[-1] + ".png", photo)
        return ready[-1]
    finally: shutil.rmtree(work, ignore_errors=True)


def game_open():
    return "Skate.exe" in subprocess.run(["tasklist", "/fi", "imagename eq Skate.exe", "/nh"], capture_output=True, text=True, creationflags=0x08000000).stdout


class Watch:
    """Says when the game is over. It can close and open itself while starting, so gone for a moment is not over."""
    def __init__(self, now): self.start, self.last = now, None

    def over(self, there, now):
        if there: self.last = now
        return not there and (now - self.start > 300 if self.last is None else now - self.last > 60)


def alone(tries=40):
    """One helper at a time. An old one may just be leaving, so this waits for it a little."""
    for _ in range(tries):
        only = socket.socket()
        try: only.bind(("127.0.0.1", 47613)); return only
        except OSError: only.close(); time.sleep(.5)


def last_box(folder):
    """The box that was open last: it is opened ahead of time, as that takes the longest."""
    try: box = json.loads((folder / "creator.json").read_text("utf-8"))["box"]
    except (OSError, ValueError, KeyError, TypeError): box = None
    return box if box in PAGES else "dolls"


def main():
    only = alone()
    if not only: return
    h = Helper(DATA, build, draw=creators.draw)
    h.fresh()
    def pulse():  # keeps "alive" fresh during a long build
        while True: time.sleep(4); h.say()
    threading.Thread(target=pulse, daemon=True).start()
    try: creators.page(last_box(DATA))
    except Exception as e: print("not opened ahead of time:", str(e)[:200])   # then it is tried again when it is needed
    look, watch = 0, Watch(time.time())
    while True:
        h.codes()
        if h.preview(): continue
        h.tick(); time.sleep(.1)
        if time.time() - look > 10:
            look = time.time()
            if watch.over(game_open(), look): break
    only.close(); creators.close()


if __name__ == "__main__": main()
