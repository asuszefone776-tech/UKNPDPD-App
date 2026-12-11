#!/usr/bin/env python3
"""
UKMPPD CSV / Excel to JSON Converter
Konversi file spreadsheet soal ke format standar JSON UKMPPD
Usage:
  python tools/excel_to_json.py input.csv [output.json]
"""

import sys
import os
import json
import csv

def convert_csv_to_json(csv_path, output_json=None):
    if not os.path.exists(csv_path):
        print(f"[!] File {csv_path} tidak ditemukan.")
        return False

    base_name = os.path.splitext(os.path.basename(csv_path))[0]
    if not output_json:
        output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "packs")
        output_json = os.path.join(output_dir, f"{base_name}.json")

    soal_list = []
    with open(csv_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            nomor = int(row.get("nomor", i + 1) or (i + 1))
            bidang = (row.get("bidang") or "Umum").strip()
            pertanyaan = (row.get("pertanyaan") or "").strip()
            gambar_soal = (row.get("gambar_soal") or "").strip() or None
            
            opsi = {
                "A": (row.get("opsi_a") or "").strip(),
                "B": (row.get("opsi_b") or "").strip(),
                "C": (row.get("opsi_c") or "").strip(),
                "D": (row.get("opsi_d") or "").strip(),
                "E": (row.get("opsi_e") or "").strip()
            }
            kunci = (row.get("kunci_jawaban") or "A").strip().upper()
            pembahasan = (row.get("pembahasan_umum") or "").strip()
            gambar_pembahasan = (row.get("gambar_pembahasan") or "").strip() or None
            
            alasan = {
                "A": (row.get("alasan_a") or "").strip(),
                "B": (row.get("alasan_b") or "").strip(),
                "C": (row.get("alasan_c") or "").strip(),
                "D": (row.get("alasan_d") or "").strip(),
                "E": (row.get("alasan_e") or "").strip()
            }

            soal_list.append({
                "nomor": nomor,
                "bidang": bidang,
                "pertanyaan": pertanyaan,
                "gambar_soal": gambar_soal,
                "opsi": opsi,
                "kunci_jawaban": kunci,
                "pembahasan_umum": pembahasan,
                "gambar_pembahasan": gambar_pembahasan,
                "alasan_opsi": alasan
            })

    pack_data = {
      "pack_info": {
        "id": base_name.lower().replace(" ", "-"),
        "judul": base_name.replace("_", " ").title(),
        "tipe": "CBT",
        "durasi_per_soal_detik": 60,
        "deskripsi": f"Paket soal diimpor dari file {os.path.basename(csv_path)}"
      },
      "soal": soal_list
    }

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(pack_data, f, indent=2, ensure_ascii=False)

    print(f"[✓] Berhasil mengonversi {len(soal_list)} soal ke {output_json}")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Penggunaan: python tools/excel_to_json.py <file.csv> [output.json]")
    else:
        out = sys.argv[2] if len(sys.argv) > 2 else None
        convert_csv_to_json(sys.argv[1], out)
