#!/usr/bin/env python3
"""Recorta os textos de uma arte estática usando a foto limpa (sem textos) como fundo.

Uso:
  ~/.claude/skills/.venv-motion/bin/python extrair_camadas.py \
      --arte arte.jpg --limpa foto-limpa.png --spec spec.json --out <public/fishme/slug>

spec.json:
{
  "elementos": [
    {"nome": "titulo",  "box": [70,1150,925,1295], "cor": "auto"},
    {"nome": "tag",     "box": [90,1015,448,1080], "cor": "auto", "fundo": [3,3,3]},
    {"nome": "horario", "box": [80,1335,360,1420], "cor": [250,250,250]}
  ],
  "pilulas": [
    {"nome": "tag", "box": [82,1011,456,1084], "cor": [0,0,0]}
  ],
  "linhas": [
    {"nome": "linha1", "box": [80,1300,780,1318]}
  ]
}
- box = [x0,y0,x1,y1] na arte 1080x1920, com folga de alguns px em volta do texto.
- cor "auto" = mediana dos pixels que mais diferem da foto limpa (o próprio texto).
- fundo: cor sólida atrás do texto (pílula/etiqueta). Omitir = foto limpa escurecida (degradê da arte).
Saída: foto-limpa.jpg, txt-<nome>.png (cor sólida + alpha) e camadas.json com posições e cores.
"""
import argparse
import json
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--arte", required=True)
ap.add_argument("--limpa", required=True)
ap.add_argument("--spec", required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

W, H = 1080, 1920
arte = Image.open(args.arte).convert("RGB")
assert arte.size == (W, H), f"arte deve ser 1080x1920, veio {arte.size}"
limpa = Image.open(args.limpa).convert("RGB").resize((W, H), Image.LANCZOS)
limpa.save(f"{args.out}/foto-limpa.jpg", quality=95)

o = np.asarray(arte).astype(np.float32)
c = np.asarray(limpa).astype(np.float32)
diff = np.linalg.norm(o - c, axis=2)

# checagem de alinhamento (a foto limpa precisa casar pixel a pixel com a arte)
alin = float(np.abs(o[200:900] - c[200:900]).mean())
print(f"alinhamento (diferença média no topo): {alin:.1f}  {'OK' if alin < 8 else 'RUIM — gere outra foto limpa'}")

spec = json.load(open(args.spec))
hexc = lambda v: "#%02x%02x%02x" % tuple(int(x) for x in v)
out = {"elementos": {}, "pilulas": {}, "linhas": {}}

for e in spec.get("elementos", []):
    x0, y0, x1, y1 = e["box"]
    O, C, D = o[y0:y1, x0:x1], c[y0:y1, x0:x1], diff[y0:y1, x0:x1]
    if e.get("cor", "auto") == "auto":
        # referência: cor sólida da etiqueta (se houver) ou a foto limpa
        ref = np.linalg.norm(O - np.array(e["fundo"], np.float32), axis=2) if "fundo" in e else D
        thr = np.percentile(ref, 92)
        F = np.median(O[ref >= thr], axis=0)
    else:
        F = np.array(e["cor"], np.float32)
    if "fundo" in e:
        B = np.zeros_like(O) + np.array(e["fundo"], np.float32)
    else:
        g = np.clip(np.median(O.mean(2)) / max(np.median(C.mean(2)), 1), 0.2, 1.0)
        B = C * g
    FB = F[None, None, :] - B
    a = np.clip(((O - B) * FB).sum(2) / np.maximum((FB * FB).sum(2), 1), 0, 1)
    a = np.clip((a - 0.12) / 0.78, 0, 1)
    ys, xs = np.where(a > 0.05)
    if len(xs) == 0:
        print(f"!! {e['nome']}: nada recortado — confira box/cor")
        continue
    bx0, by0 = max(xs.min() - 2, 0), max(ys.min() - 2, 0)
    bx1, by1 = xs.max() + 3, ys.max() + 3
    a = a[by0:by1, bx0:bx1]
    rgba = np.dstack([np.broadcast_to(F, (*a.shape, 3)), a * 255]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(f"{args.out}/txt-{e['nome']}.png")
    out["elementos"][e["nome"]] = dict(x=int(x0 + bx0), y=int(y0 + by0), w=int(bx1 - bx0), h=int(by1 - by0), cor=hexc(F))
    print(f"{e['nome']}: {out['elementos'][e['nome']]}")

for p in spec.get("pilulas", []):
    x0, y0, x1, y1 = p["box"]
    out["pilulas"][p["nome"]] = dict(x=x0, y=y0, w=x1 - x0, h=y1 - y0, cor=hexc(p["cor"]))

for l in spec.get("linhas", []):
    x0, y0, x1, y1 = l["box"]
    reg = o[y0:y1, x0:x1].reshape(-1, 3)
    cor = np.median(reg[reg.max(1) > 100], axis=0)
    claro = o[y0:y1, x0:x1].max(2) > 100
    rows = np.where(claro.mean(1) > 0.5)[0]
    cols = np.where(claro[rows].mean(0) > 0.5)[0]
    out["linhas"][l["nome"]] = dict(x=int(x0 + cols.min()), y=int(y0 + rows.min()), w=int(cols.max() - cols.min() + 1), h=int(rows.max() - rows.min() + 1), cor=hexc(cor))

json.dump(out, open(f"{args.out}/camadas.json", "w"), indent=1)

# prévia dos recortes sobre fundo marrom
ys = [v["y"] for v in out["elementos"].values()] + [v["y"] for v in out["pilulas"].values()]
top = max(min(ys) - 20, 0) if ys else 0
prev = Image.new("RGBA", (W, H - top), (50, 25, 20, 255))
from PIL import ImageDraw
d = ImageDraw.Draw(prev)
for v in out["pilulas"].values():
    d.rounded_rectangle((v["x"], v["y"] - top, v["x"] + v["w"], v["y"] + v["h"] - top), radius=10, fill=v["cor"])
for v in out["linhas"].values():
    d.rectangle((v["x"], v["y"] - top, v["x"] + v["w"], v["y"] + v["h"] - top), fill=v["cor"])
for k, v in out["elementos"].items():
    prev.alpha_composite(Image.open(f"{args.out}/txt-{k}.png"), (v["x"], v["y"] - top))
prev.convert("RGB").save(f"{args.out}/_previa-recortes.jpg", quality=88)
print(f"prévia: {args.out}/_previa-recortes.jpg")
