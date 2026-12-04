#!/usr/bin/env python3
"""REPLIK — montage d'un débat en écran divisé (une personne en haut, l'autre en bas).

Usage : python3 tools/make_replik.py spec.json out.mp4

spec.json :
{
  "src": "src.mp4",              # vidéo source téléchargée
  "start": 0.0, "end": 64.0,     # extrait (secondes dans la source)
  "region": [x, y, w, h],        # optionnel : zone utile de la source (repost avec bandeaux)
  "hook": "Ce que vous voulez, c'est que vos salariés *travaillent le dimanche*",  # citation EXACTE, *mot* = surligné jaune
  "source": "BFMTV",             # affiché sous le logo
  "captions": [[0.0, 2.1, "alors on parle *salaire*"], ...],  # temps relatifs à start ; *mot* = jaune
  "hook_secs": 3.0, "end_secs": 3.5
}
Charte REPLIK (validée le 04/12/2026) : noir #0A0A0A, jaune #FFD23F, blanc #EEF0F2,
police Plus Jakarta Sans, logo REPL/K (le slash remplace le I), slogan « Ça répond. ».
Mise en page : écran divisé empilé. 2 visages : gauche en haut, droite en bas.
1 visage : le visage en haut, le plan large en bas (fond flouté).
"""
import json, os, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
PH = H // 2                     # hauteur d'un panneau
FPS = 30
K, Y, M = (10, 10, 10), (255, 210, 63), (238, 240, 242)
SAFE_L, SAFE_R, SAFE_T = 120, 960, 300
FONT = os.path.join(os.path.dirname(__file__), "fonts", "PlusJakartaSans.ttf")


def font(size, weight=800):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def tokens(text):
    """'a *b c*, d' -> [(mot, surligné)] ; les * peuvent être collés à la ponctuation."""
    out, hl = [], False
    for w in text.split():
        starts = w.startswith("*")
        if starts:
            hl = True
        ends = "*" in w[1:] if starts else "*" in w
        out.append((w.replace("*", ""), hl))
        if ends:
            hl = False
    return out


def layout(d, toks, fnt, maxw):
    lines, cur, cw = [], [], 0
    sp = d.textlength(" ", font=fnt)
    for w, h in toks:
        tw = d.textlength(w, font=fnt)
        if cur and cw + sp + tw > maxw:
            lines.append(cur); cur, cw = [], 0
        cw += (sp if cur else 0) + tw
        cur.append((w, h, tw))
    if cur:
        lines.append(cur)
    return lines


# ---------- calques ----------
def logo(d, x, y, size, fg=M, slash=Y):
    f = font(size)
    for part, col in (("REPL", fg), ("/", slash), ("K", fg)):
        d.text((x, y), part, font=f, fill=col)
        x += d.textlength(part, font=f)
    return x


def tag_png(spec, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(40)
    tw = d.textlength("REPL/K", font=f)
    d.rounded_rectangle([SAFE_L, SAFE_T, SAFE_L + tw + 40, SAFE_T + 66], 14, fill=K + (255,))
    logo(d, SAFE_L + 20, SAFE_T + 8, 40)
    src = "SOURCE · " + spec.get("source", "").upper()
    fs = font(22, 700)
    sw = d.textlength(src, font=fs)
    d.rounded_rectangle([SAFE_L, SAFE_T + 76, SAFE_L + sw + 28, SAFE_T + 112], 9, fill=K + (190,))
    d.text((SAFE_L + 14, SAFE_T + 82), src, font=fs, fill=Y)
    img.save(path)


def seam_png(path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, PH - 6, W, PH + 6], fill=Y)
    cx = W // 2
    d.polygon([(cx + 4, PH - 44), (cx + 30, PH - 44), (cx - 4, PH + 44), (cx - 30, PH + 44)], fill=Y)
    img.save(path)


def box_text(d, lines, fnt, y, lh, pad=18, bg=K + (225,)):
    for line in lines:
        sp = d.textlength(" ", font=fnt)
        total = sum(t for _, _, t in line) + sp * (len(line) - 1)
        x = (W - total) / 2
        d.rounded_rectangle([x - pad, y - 8, x + total + pad, y + lh - 4], 14, fill=bg)
        for w, hl, tw in line:
            if hl:
                d.rounded_rectangle([x - 6, y - 2, x + tw + 6, y + lh - 10], 8, fill=Y)
                d.text((x, y), w, font=fnt, fill=K)
            else:
                d.text((x, y), w, font=fnt, fill=M)
            x += tw + sp
        y += lh
    return y


def hook_png(spec, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    toks = tokens("« " + spec["hook"] + " »")
    for size in (64, 58, 52, 46):
        f = font(size)
        lines = layout(d, toks, f, SAFE_R - SAFE_L - 40)
        if len(lines) <= 4:
            break
    box_text(d, lines, f, SAFE_T + 40, int(size * 1.3))
    img.save(path)


def caption_png(text, path):
    img = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(48)
    lines = layout(d, tokens(text), f, W - 2 * SAFE_L)[:3]
    box_text(d, lines, f, 20, 66)
    img.save(path)


def end_png(path):
    img = Image.new("RGB", (W, H), Y)
    d = ImageDraw.Draw(img)
    f = font(170)
    tw = d.textlength("REPL/K", font=f)
    logo(d, (W - tw) / 2, 700, 170, fg=K, slash=K)
    fs = font(58, 700)
    d.text((W / 2, 960), "Ça répond.", font=fs, fill=K, anchor="mm")
    fb = font(40)
    bw = d.textlength("ABONNE-TOI", font=fb) + 80
    d.rounded_rectangle([(W - bw) / 2, 1120, (W + bw) / 2, 1210], 16, outline=K, width=5)
    d.text((W / 2, 1165), "ABONNE-TOI", font=fb, fill=K, anchor="mm")
    img.save(path)


# ---------- recadrage écran divisé ----------
_D = os.path.dirname(__file__)
DET = cv2.FaceDetectorYN.create(os.path.join(_D, "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8)
REC = cv2.FaceRecognizerSF.create(os.path.join(_D, "face_recognition_sface_2021dec.onnx"), "")


def faces(frame):
    """Visages (YuNet) : [(cx, cy, w, ligne_brute)], les 2 plus grands."""
    h, w = frame.shape[:2]
    DET.setInputSize((w, h))
    _, fs = DET.detect(frame)
    out = []
    for r in (fs if fs is not None else []):
        if r[2] < h * 0.12:
            continue
        out.append((r[0] + r[2] / 2, r[1] + r[3] / 2, r[2], r))
    return sorted(out, key=lambda f: -f[2])[:2]


def panel_from(frame, cx, cy):
    """Fenêtre au ratio d'un panneau (1080x960) centrée sur (cx, cy)."""
    h, w = frame.shape[:2]
    ch = h
    cw = int(ch * W / PH)
    if cw > w:
        cw, ch = w, int(w * PH / W)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    y = int(min(max(cy - ch * 0.45, 0), h - ch))
    return cv2.resize(frame[y:y + ch, x:x + cw], (W, PH), interpolation=cv2.INTER_CUBIC)


def full_from(frame, cx, cy):
    """Plein écran 9:16 centré sur une personne (quand elle est seule à l'image)."""
    h, w = frame.shape[:2]
    ch = h
    cw = int(ch * W / H)
    if cw > w:
        cw, ch = w, int(w * H / W)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    return cv2.resize(frame[0:ch, x:x + cw], (W, H), interpolation=cv2.INTER_CUBIC)


def wide_panel(frame):
    h, w = frame.shape[:2]
    bg = cv2.GaussianBlur(cv2.resize(frame, (W, PH)), (0, 0), 25)
    fh = int(W * h / w)
    fg = cv2.resize(frame, (W, fh), interpolation=cv2.INTER_CUBIC)
    y = (PH - fh) // 2
    bg[y:y + fh] = fg
    return bg


def feat(frame, f):
    """Empreinte du visage (SFace), normalisée."""
    e = REC.feature(REC.alignCrop(frame, f[3])).flatten()
    return e / (np.linalg.norm(e) + 1e-9)


def render_base(spec, out):
    """Chaque personne a son panneau fixe (personne 1 en haut, 2 en bas).
    Quand une seule est à l'image, elle passe en plein écran (jamais d'image figée)."""
    cap = cv2.VideoCapture(spec["src"])
    rx, ry, rw, rh = spec.get("region") or [0, 0, int(cap.get(3)), int(cap.get(4))]
    t0, t1 = spec["start"], spec["end"]
    n = int((t1 - t0) * FPS)
    # 1) analyse tous les 0,25 s : visages + signatures, puis 2 groupes (k-moyennes)
    samples, dets, prev = [], [], None
    tt = t0
    while tt < t1:
        cap.set(cv2.CAP_PROP_POS_MSEC, tt * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        fr = fr[ry:ry + rh, rx:rx + rw]
        hist = cv2.calcHist([cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cut = prev is not None and cv2.compareHist(prev, hist, cv2.HISTCMP_CORREL) < 0.6
        prev = hist
        fs = faces(fr)
        for f in fs:
            dets.append((len(samples), f, feat(fr, f), fr))
        samples.append((fs, cut))
        tt += 0.25
    # ancres : les deux visages d'un plan à deux (gauche = haut), sinon les 2 visages les plus différents
    rep = {}
    pairs = {}
    for si, f, e, fr in dets:
        pairs.setdefault(si, []).append((f, e))
    two = [v for v in pairs.values() if len(v) == 2]
    if two:
        best = max(two, key=lambda v: min(v[0][0][2], v[1][0][2]))
        (fa, ea), (fb, eb) = sorted(best, key=lambda x: x[0][0])
        anchors = [ea, eb]
    elif dets:
        e0 = dets[0][2]
        e1 = min((d[2] for d in dets), key=lambda e: float(e @ e0))
        anchors = [e0, e1] if float(e1 @ e0) < 0.4 else [e0]
    else:
        anchors = []
    lab = []
    for si, f, e, fr in dets:
        sims = [float(e @ a) for a in anchors]
        lab.append(int(np.argmax(sims)) if sims and max(sims) > 0.4 else -1)   # -1 = autre personne
    plan = [({}, cut) for _, cut in samples]
    real = [set() for _ in samples]
    for (si, f, _, fr), l in zip(dets, lab):
        if l < 0 or l in plan[si][0]:
            continue
        plan[si][0][l] = f
        real[si].add(l)
        if l not in rep or f[2] > rep[l][0]:
            rep[l] = (f[2], panel_from(fr, f[0], f[1]))
    last, age = {}, 0
    for i, (found, cut) in enumerate(plan):
        if cut:
            last, age = {}, 0
        if not found and last and age < 6:
            plan[i] = (dict(last), cut); age += 1
        else:
            age = 0
        last = plan[i][0]
    # lissage des centres dans un même plan
    smooth, cur = [], {}
    for found, cut in plan:
        nxt = {}
        for k, f in found.items():
            c = np.array(f[:2])
            if k in cur and not cut:
                c = 0.6 * cur[k] + 0.4 * c
            nxt[k] = c
        cur = nxt if not cut else nxt
        smooth.append(dict(nxt))
    # 2) rendu
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out],
                          stdin=subprocess.PIPE)
    # lecture fluide : ffmpeg décode l'extrait à FPS constant (pas de saut d'images)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                            "-vf", f"crop={rw}:{rh}:{rx}:{ry},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    fsize = rw * rh * 3
    _sp = os.path.join(tempfile.mkdtemp(), 'seam.png'); seam_png(_sp)
    seam = cv2.cvtColor(np.array(Image.open(_sp)), cv2.COLOR_RGBA2BGRA).astype(np.float32)
    held = {}           # dernière image connue de chaque personne
    fr = None
    for i in range(n):
        t = t0 + i / FPS
        buf = dec.stdout.read(fsize)
        if len(buf) == fsize:
            fr = np.frombuffer(buf, np.uint8).reshape(rh, rw, 3)
        if fr is None:
            break
        si = min(int((t - t0) / 0.25), len(smooth) - 1)
        st = smooth[si]
        exact = abs((t - t0) - si * 0.25) < 0.5 / FPS
        present = [k for k in (0, 1) if k in st]
        if len(present) == 2:
            out_f = np.vstack([panel_from(fr, *st[0][:2]), panel_from(fr, *st[1][:2])])
            a_ = seam[:, :, 3:4] / 255.0
            out_f = (out_f * (1 - a_) + seam[:, :, :3] * a_).astype(np.uint8)
        elif len(present) == 1:
            out_f = full_from(fr, *st[present[0]][:2])
        else:
            out_f = full_from(fr, fr.shape[1] / 2, fr.shape[0] / 2)
        ff.stdin.write(out_f.tobytes())
    ff.stdin.close(); ff.wait()


def run(cmd):
    subprocess.run(cmd, check=True)


def main(spec_path, out):
    spec = json.load(open(spec_path))
    tmp = tempfile.mkdtemp(prefix="replik_")
    hook_s, end_s = spec.get("hook_secs", 3.0), spec.get("end_secs", 3.5)
    base = os.path.join(tmp, "base.mp4")
    render_base(spec, base)
    for name, fn in (("tag", lambda p: tag_png(spec, p)), ("hook", lambda p: hook_png(spec, p))):
        fn(os.path.join(tmp, name + ".png"))
    inputs = ["-i", base] + sum((["-i", os.path.join(tmp, n + ".png")] for n in ("tag", "hook")), [])
    filt = [f"[0:v][1:v]overlay=0:0:enable='gte(t,{hook_s})'[v2]",
            f"[v2][2:v]overlay=0:0:enable='lt(t,{hook_s})'[v3]"]
    last = "v3"
    caps = sorted(spec.get("captions", []))
    for i, (a, b, text) in enumerate(caps):
        if i + 1 < len(caps):
            b = min(b, caps[i + 1][0] - 0.02)
        p = os.path.join(tmp, f"c{i}.png")
        caption_png(text, p)
        inputs += ["-i", p]
        filt.append(f"[{last}][{3 + i}:v]overlay=0:{PH + 40}:enable='between(t,{max(a, hook_s)},{b})'[c{i}]")
        last = f"c{i}"
    clip = os.path.join(tmp, "clip.mp4")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", f"[{last}]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-c:a", "copy", clip])
    end_png(os.path.join(tmp, "end.png"))
    endv = os.path.join(tmp, "end.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(end_s), "-i", os.path.join(tmp, "end.png"),
         "-f", "lavfi", "-t", str(end_s), "-i", "anullsrc=r=48000:cl=stereo",
         "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest", endv])
    run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-i", endv, "-filter_complex",
         "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-movflags", "+faststart", out])
    print("OK", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
