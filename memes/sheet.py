"""Contact sheet for reviewing renders: python memes/sheet.py me-0 out.png [cols] [cell]"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw
root = Path(__file__).resolve().parent.parent / "docs" / "memes"
pre, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
cell = int(sys.argv[4]) if len(sys.argv) > 4 else 480
items = [m for m in json.loads((root / "index.json").read_text()) if m["id"].startswith(pre)]
rows = (len(items) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * cell), (60, 60, 60))
for i, m in enumerate(items):
    im = Image.open(root.parent / m["src"]); im.thumbnail((cell - 8, cell - 8))
    x, y = (i % cols) * cell + 4, (i // cols) * cell + 4
    sheet.paste(im, (x, y))
sheet.save(out)
print(len(items))
