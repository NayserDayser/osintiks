import hashlib, json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

img = Image.new("RGBA", (256, 256))
d = ImageDraw.Draw(img)
d.rounded_rectangle((0, 0, 255, 255), 52, fill="#111827")
d.ellipse((48, 48, 172, 172), outline="#60a5fa", width=22)
d.line((154, 154, 212, 212), fill="#60a5fa", width=28)
img.save("installer/opentrace.ico")

subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "opentrace.spec"], check=True)
out = Path("dist/OPENTRACE")
(out / "manifest.json").write_text(json.dumps({
    p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in out.rglob("*") if p.is_file()}), "utf-8")
