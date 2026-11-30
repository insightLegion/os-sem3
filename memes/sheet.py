"""Contact sheet for reviewing renders: python memes/sheet.py u3- out.png [cols] [cell]
Reads the image folders directly (index.json may be mid-rewrite while other renders run)."""
import sys
from pathlib import Path
from PIL import Image
root = Path(__file__).resolve().parent.parent / "docs" / "memes"
pre, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
cell = int(sys.argv[4]) if len(sys.argv) > 4 else 480
files = sorted(root.glob(f"*/{pre}*.webp"))
assert files, f"no renders start with {pre}"
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * cell), (60, 60, 60))
for i, f in enumerate(files):
    im = Image.open(f); im.thumbnail((cell - 8, cell - 8))
    sheet.paste(im, ((i % cols) * cell + 4, (i // cols) * cell + 4))
sheet.save(out)
print(len(files))
