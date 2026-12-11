#!/usr/bin/env python3
"""
UKMPPD Question Pack Indexer & Bundler
Scan folder data/packs/*.json, buat data/index.json dan data/packs_bundle.js
"""

import os
import re
import json
import glob

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS_DIR = os.path.join(BASE_DIR, "data", "packs")
INDEX_FILE = os.path.join(BASE_DIR, "data", "index.json")
BUNDLE_FILE = os.path.join(BASE_DIR, "data", "packs_bundle.js")

def update_packs():
    json_files = glob.glob(os.path.join(PACKS_DIR, "*.json"))
    packs_list = []
    bundle_data = []

    print(f"[*] Memindai folder packs: {PACKS_DIR}")
    for fpath in sorted(json_files):
        fname = os.path.basename(fpath)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            info = data.get("pack_info", {})
            soal_list = data.get("soal", [])
            norms = [
                re.sub(r"\s+", " ", re.sub(r"^\[[^\]]+\]\s*", "", (q.get("pertanyaan") or "").strip()).lower())[:100]
                for q in soal_list
            ]
            dups = len(soal_list) - len(set(norms))
            if dups > 5:
                print(f"  [!] WARNING DUPLIKAT di {fname}: {dups}/{len(soal_list)} soal terindikasi duplikat!")
            durasi_sec = info.get("durasi_per_soal_detik", 60)
            total_menit = round((len(soal_list) * durasi_sec) / 60)

            pack_meta = {
                "file": fname,
                "id": info.get("id", fname.replace(".json", "")),
                "judul": info.get("judul", fname),
                "sumber": info.get("sumber", "Umum"),
                "tipe": info.get("tipe", "CBT"),
                "deskripsi": info.get("deskripsi", ""),
                "jumlah_soal": len(soal_list),
                "durasi_menit": total_menit,
                "durasi_per_soal_detik": durasi_sec
            }
            packs_list.append(pack_meta)
            bundle_data.append(data)
            print(f"  [+] Terdaftar: {pack_meta['judul']} ({pack_meta['jumlah_soal']} soal)")
        except Exception as e:
            print(f"  [!] Gagal membaca {fname}: {e}")

    # Write data/index.json
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(packs_list, f, indent=2, ensure_ascii=False)
    print(f"[✓] Berhasil menulis {INDEX_FILE}")

    # Write data/packs_bundle.js
    js_content = f"// Auto-generated UKMPPD Question Packs Bundle\nwindow.BUNDLED_PACKS = {json.dumps(bundle_data, indent=2, ensure_ascii=False)};\n"
    with open(BUNDLE_FILE, "w", encoding="utf-8") as f:
        f.write(js_content)
    print(f"[✓] Berhasil menulis {BUNDLE_FILE}")
    print(f"[✓] Selesai! Total {len(packs_list)} paket soal aktif.")

if __name__ == "__main__":
    update_packs()
