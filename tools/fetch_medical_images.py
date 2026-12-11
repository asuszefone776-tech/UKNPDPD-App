#!/usr/bin/env python3
"""
Pencari & Pengunduh Foto Medis Otomatis untuk Paket Soal UKMPPD.
Memindai paket JSON yang soalnya merujuk gambar tetapi gambar_soal masih kosong,
mencari foto open-access dari Wikimedia Commons, mengompresinya ke < 200 KB WebP,
dan menyimpannya ke data/images/.
"""

import os
import re
import json
import glob
import urllib.parse
import urllib.request
from io import BytesIO
from PIL import Image

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS_DIR = os.path.join(APP_DIR, "data", "packs")
IMG_DIR = os.path.join(APP_DIR, "data", "images")
os.makedirs(IMG_DIR, exist_ok=True)

IMG_KEYWORDS_RE = re.compile(
    r"\b(gambar|foto|tampak\s+seperti|ekg|elektrokardiogram|rontgen|x-ray|toraks|ct\s+scan|mri|apusan\s+darah|koh|histopatologi|usg)\b",
    re.IGNORECASE,
)


def fetch_wikimedia_thumb(query):
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query&generator=search"
        f"&gsrnamespace=6&gsrsearch={urllib.parse.quote(query)}&gsrlimit=3"
        "&prop=imageinfo&iiprop=url|mime&iiurlwidth=640&format=json"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "UKMPPD-CBT-App/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    pages = list((data.get("query") or {}).get("pages", {}).values())
    for p in pages:
        info = (p.get("imageinfo") or [{}])[0]
        if str(info.get("mime", "")).startswith("image/"):
            return info.get("thumburl") or info.get("url")
    return None


def download_and_compress_webp(url, out_path, max_bytes=195 * 1024):
    req = urllib.request.Request(url, headers={"User-Agent": "UKMPPD-CBT-App/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
    im = Image.open(BytesIO(raw))
    if im.mode in ("RGBA", "P", "LA"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        if im.mode == "P":
            im = im.convert("RGBA")
        bg.paste(im, mask=im.split()[-1] if "A" in im.mode else None)
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    if max(im.width, im.height) > 900:
        im.thumbnail((900, 900), Image.LANCZOS)
    for q in (80, 75, 70, 60):
        buf = BytesIO()
        im.save(buf, "WEBP", quality=q, method=4)
        if buf.tell() <= max_bytes or q == 60:
            with open(out_path, "wb") as f:
                f.write(buf.getvalue())
            return True
    return False


if __name__ == "__main__":
    import sys
    target_glob = sys.argv[1] if len(sys.argv) > 1 else "*.json"
    updated_total = 0
    for fp in sorted(glob.glob(os.path.join(PACKS_DIR, target_glob))):
        with open(fp, "r", encoding="utf-8") as f:
            pack = json.load(f)
        changed = False
        pid = (pack.get("pack_info", {}).get("id") or "pack").replace("-", "_")
        for q in pack.get("soal", []):
            if q.get("gambar_soal"):
                continue
            kw = q.get("kata_kunci_gambar") or ""
            if not kw and IMG_KEYWORDS_RE.search(q.get("pertanyaan", "")):
                kw = f"{q.get('bidang', '')} {q.get('opsi', {}).get(q.get('kunci_jawaban', 'A'), '')}"
            if not kw:
                continue
            try:
                thumb = fetch_wikimedia_thumb(kw)
                if thumb:
                    fname = f"auto_{pid}_no{q['nomor']}.webp"
                    out_p = os.path.join(IMG_DIR, fname)
                    if download_and_compress_webp(thumb, out_p):
                        q["gambar_soal"] = f"data/images/{fname}"
                        changed = True
                        updated_total += 1
                        print(f"[✓] {os.path.basename(fp)} No.{q['nomor']} -> {fname}")
            except Exception as e:
                print(f"[!] Skip {os.path.basename(fp)} No.{q['nomor']}: {e}")
        if changed:
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(pack, f, indent=2, ensure_ascii=False)
    print(f"Selesai! Total foto medis ditambahkan: {updated_total}")
