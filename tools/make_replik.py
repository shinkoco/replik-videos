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
Mise en page décidée plan par plan : 2 visages = écran divisé, 1 visage = plein écran, aucun = plan entier.
"""
import json, os, subprocess, sys, tempfile
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
PH = H // 2                     # hauteur d'un panneau
FPS = 30
K, Y, M = (10, 10, 10), (255, 210, 63), (238, 240, 242)
# Zones de sécurité TikTok (relevées pour TELLR le 25/11) : haut 300 px, bas 420 px, côtés 120 px,
# colonne de boutons à droite (x > 940) sous y = 900.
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
    f = font(54)
    tw = d.textlength("REPL/K", font=f)
    d.rounded_rectangle([SAFE_L, SAFE_T, SAFE_L + tw + 48, SAFE_T + 84], 18, fill=K + (255,))
    logo(d, SAFE_L + 24, SAFE_T + 8, 54)
    src = "SOURCE · " + spec.get("source", "").upper()
    fs = font(30, 700)
    sw = d.textlength(src, font=fs)
    d.rounded_rectangle([SAFE_L, SAFE_T + 96, SAFE_L + sw + 32, SAFE_T + 142], 11, fill=K + (200,))
    d.text((SAFE_L + 16, SAFE_T + 102), src, font=fs, fill=Y)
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
    # Option B : bande jaune penchée, texte noir, mots-clés jaunes sur bloc noir
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    toks = tokens("« " + spec["hook"] + " »")
    for size in (86, 78, 70, 62):
        f = font(size)
        lines = layout(d, toks, f, 740)
        if len(lines) <= 4:
            break
    lh = int(size * 1.23)
    top = SAFE_T + 170
    h = len(lines) * lh + 90
    d.polygon([(150, top), (990, top), (950, top + h), (110, top + h)], fill=Y + (255,))
    y = top + 40
    sp = d.textlength(" ", font=f)
    for line in lines:
        x = 175
        for i, (w, hl, tw) in enumerate(line):
            if hl:
                nxt = i + 1 < len(line) and line[i + 1][1]
                d.rectangle([x - 8, y + 6, x + tw + (sp if nxt else 8), y + lh - 12], fill=K + (255,))
            d.text((x, y), w, font=f, fill=Y if hl else K)
            x += tw + sp
        y += lh
    img.save(path)


def caption_png(text, path):
    img = Image.new("RGBA", (W, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(48)
    lines = layout(d, tokens(text), f, 740)[:3]   # boîte entre x≈150 et 930 : à gauche de la colonne de boutons TikTok (x > 940)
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


def scene_cuts(spec, rx, ry, rw, rh):
    """Coupures de plan exactes (détection de scène ffmpeg), en secondes relatives au début."""
    t0, t1 = spec["start"], spec["end"]
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"], "-an",
                        "-vf", f"crop={rw}:{rh}:{rx}:{ry},scale=320:-2,select='gt(scene,0.3)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True)
    cuts = [float(m) for m in __import__("re").findall(r"pts_time:([0-9.]+)", r.stderr)]
    return [0.0] + [c for c in cuts if c > 0.3] + [t1 - t0]


def render_base(spec, out):
    """Décision PAR PLAN (entre deux coupures) pour une image stable, sans saut ni image figée :
    - 2 visages dans le plan : écran divisé (gauche en haut, droite en bas) ;
    - 1 visage : plein écran sur la personne ;
    - aucun visage (plateau, public, plan large) : le plan entier, sans le couper.
    Le cadrage suit doucement la personne à l'intérieur d'un plan (images clés toutes les 1,5 s)."""
    cap = cv2.VideoCapture(spec["src"])
    rx, ry, rw, rh = spec.get("region") or [0, 0, int(cap.get(3)), int(cap.get(4))]
    t0, t1 = spec["start"], spec["end"]
    n = int((t1 - t0) * FPS)
    bounds = scene_cuts(spec, rx, ry, rw, rh)
    shots = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < 0.05:
            continue
        times = list(np.arange(a + 0.15, b - 0.1, 1.5)) or [(a + b) / 2]
        keys = []
        for tt in times:
            cap.set(cv2.CAP_PROP_POS_MSEC, (t0 + tt) * 1000)
            ok, fr = cap.read()
            if not ok:
                continue
            fr = fr[ry:ry + rh, rx:rx + rw]
            fs = [f for f in faces(fr) if f[2] > rh * 0.09]
            keys.append((tt, sorted(fs, key=lambda f: f[0])))
        counts = [min(len(k[1]), 2) for k in keys]
        mode = max(set(counts), key=counts.count) if counts else 0
        pts = [(tt, [(f[0], f[1]) for f in fs]) for tt, fs in keys if len(fs) >= mode and mode > 0]
        if mode == 2:
            pts = [(tt, c[:1] + c[-1:]) for tt, c in pts]      # la plus à gauche, la plus à droite
        elif mode == 1:
            pts = [(tt, [max(c, key=lambda p: 0)]) for tt, c in pts]
        shots.append((a, b, mode, pts))

    def centers(shot, t):
        a, b, mode, pts = shot
        if not pts:
            return None
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for (ta, ca), (tb, cb) in zip(pts[:-1], pts[1:]):
            if ta <= t <= tb:
                k = (t - ta) / (tb - ta)
                return [(xa + k * (xb - xa), ya + k * (yb - ya)) for (xa, ya), (xb, yb) in zip(ca, cb)]
        return pts[-1][1]

    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", out],
                          stdin=subprocess.PIPE)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", spec["src"],
                            "-vf", f"crop={rw}:{rh}:{rx}:{ry},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    fsize = rw * rh * 3
    _sp = os.path.join(tempfile.mkdtemp(), "seam.png"); seam_png(_sp)
    seam = cv2.cvtColor(np.array(Image.open(_sp)), cv2.COLOR_RGBA2BGRA).astype(np.float32)
    a_ = seam[:, :, 3:4] / 255.0
    fr, si = None, 0
    for i in range(n):
        t = i / FPS
        buf = dec.stdout.read(fsize)
        if len(buf) == fsize:
            fr = np.frombuffer(buf, np.uint8).reshape(rh, rw, 3)
        if fr is None:
            break
        while si + 1 < len(shots) and t >= shots[si][1]:
            si += 1
        shot = shots[si] if shots else (0, 0, 0, [])
        c = centers(shot, t)
        if shot[2] == 2 and c:
            out_f = np.vstack([panel_from(fr, *c[0]), panel_from(fr, *c[1])])
            out_f = (out_f * (1 - a_) + seam[:, :, :3] * a_).astype(np.uint8)
        elif shot[2] == 1 and c:
            out_f = full_from(fr, *c[0])
        else:
            out_f = wide_full(fr)
        ff.stdin.write(out_f.tobytes())
    dec.stdout.close(); ff.stdin.close(); ff.wait()


def wide_full(frame):
    """Plan entier (rien n'est coupé) centré sur un fond flouté plein écran."""
    h, w = frame.shape[:2]
    bg = cv2.GaussianBlur(cv2.resize(frame, (int(H * w / h), H))[:, :W] if int(H * w / h) >= W else cv2.resize(frame, (W, H)), (0, 0), 30)
    bg = cv2.resize(bg, (W, H))
    fh = int(W * h / w)
    fg = cv2.resize(frame, (W, fh), interpolation=cv2.INTER_CUBIC)
    y = (H - fh) // 2
    bg = (bg * 0.55).astype(np.uint8)
    bg[y:y + fh] = fg
    return bg


def run(cmd):
    subprocess.run(cmd, check=True)


def main(spec_path, out):
    global FPS
    spec = json.load(open(spec_path))
    # même cadence que la source (25 ou 30 i/s) : sinon des images sont dupliquées et ça saccade
    _fps = cv2.VideoCapture(spec["src"]).get(cv2.CAP_PROP_FPS) or 30
    FPS = 25 if abs(_fps - 25) < 1 else (24 if abs(_fps - 24) < 0.5 else 30)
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
