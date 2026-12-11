#!/usr/bin/env python3
"""
UKMPPD Standalone Offline Android Builder
Menggabungkan seluruh aplikasi (HTML, CSS, JS, Tailwind, SheetJS, seluruh pack soal,
dan seluruh gambar soal/pembahasan) menjadi SATU berkas mandiri:
    UKMPPD_Offline_Android.html

Cukup salin 1 berkas ini ke HP Android Anda dan buka langsung di Chrome / Browser
tanpa memerlukan internet, tanpa folder tambahan, dan bebas error content:// Android!
"""

import os
import glob
import json
import base64
import mimetypes

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS_DIR = os.path.join(BASE_DIR, "data", "packs")
OUTPUT_FILE = os.path.join(BASE_DIR, "UKMPPD_Offline_Android.html")


def inline_image_if_local(path_val):
    """Jika path menunjuk ke berkas gambar lokal (misal data/images/xxx.svg), ubah jadi Base64 Data URI."""
    if not path_val or not isinstance(path_val, str):
        return path_val
    p = path_val.strip()
    if p.startswith("data:") or p.startswith("http://") or p.startswith("https://"):
        return p

    abs_path = os.path.normpath(os.path.join(BASE_DIR, p.replace("/", os.sep)))
    if os.path.isfile(abs_path):
        mime, _ = mimetypes.guess_type(abs_path)
        if not mime:
            ext = os.path.splitext(abs_path)[1].lower()
            mime = {
                ".svg": "image/svg+xml",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".gif": "image/gif",
            }.get(ext, "application/octet-stream")
        with open(abs_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        return f"data:{mime};base64,{b64}"
    return p


def safe_inline_script(js_text):
    """Amankan tag penutup </script> di dalam string JS agar tidak memutus tag HTML."""
    return js_text.replace("</script>", "<\\/script>").replace("</SCRIPT>", "<\\/SCRIPT>")


def build_offline_android():
    print("=" * 64)
    print("  MEMBANGUN VERSI OFFLINE MANDIRI ANDROID (1 FILE HTML)")
    print("=" * 64)

    # 1. Muat seluruh pack soal & ubah semua gambar lokal menjadi Base64 Data URI
    packs = []
    inlined_img_count = 0
    for fpath in sorted(glob.glob(os.path.join(PACKS_DIR, "*.json"))):
        fname = os.path.basename(fpath)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "pack_info" in data:
                data["pack_info"]["_filename"] = fname
            for q in data.get("soal", []):
                if q.get("gambar_soal"):
                    new_val = inline_image_if_local(q["gambar_soal"])
                    if new_val != q["gambar_soal"]:
                        inlined_img_count += 1
                    q["gambar_soal"] = new_val
                if q.get("gambar_pembahasan"):
                    new_val = inline_image_if_local(q["gambar_pembahasan"])
                    if new_val != q["gambar_pembahasan"]:
                        inlined_img_count += 1
                    q["gambar_pembahasan"] = new_val
            packs.append(data)
            print(f"  [+] Pack disertakan : {data.get('pack_info', {}).get('judul', fname)} ({len(data.get('soal', []))} soal)")
        except Exception as e:
            print(f"  [!] Gagal membaca {fname}: {e}")

    print(f"  [+] Gambar lokal disematkan (offline): {inlined_img_count} gambar")

    # 2. Baca HTML, CSS, JS, dan vendor offline
    with open(os.path.join(BASE_DIR, "index.html"), "r", encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(BASE_DIR, "style.css"), "r", encoding="utf-8") as f:
        css = f.read()
    with open(os.path.join(BASE_DIR, "app.js"), "r", encoding="utf-8") as f:
        app_js = f.read()

    tailwind_path = os.path.join(BASE_DIR, "vendor", "tailwind.js")
    xlsx_path = os.path.join(BASE_DIR, "vendor", "xlsx.full.min.js")

    if os.path.isfile(tailwind_path):
        with open(tailwind_path, "r", encoding="utf-8") as f:
            tw_js = f.read()
        html = html.replace(
            '<script src="https://cdn.tailwindcss.com"></script>',
            f"<script>\n{safe_inline_script(tw_js)}\n</script>",
        )
        print("  [+] Tailwind CSS disematkan (100% offline)")
    else:
        print("  [!] vendor/tailwind.js tidak ditemukan; menggunakan CDN")

    if os.path.isfile(xlsx_path):
        with open(xlsx_path, "r", encoding="utf-8") as f:
            xlsx_js = f.read()
        html = html.replace(
            '<script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>',
            f"<script>\n{safe_inline_script(xlsx_js)}\n</script>",
        )
        print("  [+] SheetJS (Excel/CSV) disematkan (100% offline)")

    # Inline style.css
    html = html.replace(
        '<link rel="stylesheet" href="style.css" />',
        f"<style>\n{css}\n</style>",
    )

    # Inline app icon & hapus manifest eksternal agar bebas error content://
    icon_data_uri = inline_image_if_local("icons/icon-192.png")
    html = html.replace('<link rel="manifest" href="manifest.json" />\n', "")
    html = html.replace('href="icons/icon-192.png"', f'href="{icon_data_uri}"')

    # Inline packs bundle
    packs_json = safe_inline_script(json.dumps(packs, ensure_ascii=False))
    html = html.replace(
        '<script src="data/packs_bundle.js"></script>',
        f"<script>\nwindow.BUNDLED_PACKS = {packs_json};\n</script>",
    )

    # Inline app.js
    html = html.replace(
        '<script src="app.js"></script>',
        f"<script>\n{safe_inline_script(app_js)}\n</script>",
    )

    # Tulis berkas hasil akhir
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html)

    size_kb = os.path.getsize(OUTPUT_FILE) / 1024
    print("=" * 64)
    print(f"[✓] BERHASIL! File Android Offline dibuat:")
    print(f"    {OUTPUT_FILE}")
    print(f"    Ukuran: {size_kb:.1f} KB | Total Paket: {len(packs)}")
    print("    Salin 1 file ini saja ke HP Android Anda, lalu buka di Chrome!")
    print("=" * 64)


if __name__ == "__main__":
    build_offline_android()
