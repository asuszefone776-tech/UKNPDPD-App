#!/usr/bin/env python3
"""
UKMPPD PDF Extractor & Asset Scanner
Mengekstrak teks dan gambar dari file PDF soal UKMPPD.
Menyimpan gambar ke data/images/ dan menghasilkan draf JSON atau teks siap kirim ke AI.

Penggunaan:
  python tools/extract_pdf.py dokumen_soal.pdf [output_pack.json]
"""

import sys
import os
import re
import json
from pypdf import PdfReader

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES_DIR = os.path.join(BASE_DIR, "data", "images")
PACKS_DIR = os.path.join(BASE_DIR, "data", "packs")

def extract_pdf(pdf_path, output_json=None):
    if not os.path.exists(pdf_path):
        print(f"[!] File {pdf_path} tidak ditemukan.")
        return False

    pdf_basename = os.path.splitext(os.path.basename(pdf_path))[0]
    safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', pdf_basename).lower()
    
    print(f"[*] Membuka PDF: {pdf_path}")
    reader = PdfReader(pdf_path)
    num_pages = len(reader.pages)
    print(f"[*] Total Halaman: {num_pages}")

    # 1. Ekstrak gambar dari setiap halaman
    os.makedirs(IMAGES_DIR, exist_ok=True)
    extracted_images = []
    img_counter = 0

    print("[*] Mengekstrak gambar pendukung dari PDF...")
    for p_idx, page in enumerate(reader.pages):
        try:
            for count, image_file_object in enumerate(page.images):
                img_counter += 1
                img_ext = os.path.splitext(image_file_object.name)[1] or ".png"
                img_filename = f"{safe_name}_hal{p_idx+1}_img{count+1}{img_ext}"
                target_path = os.path.join(IMAGES_DIR, img_filename)
                
                with open(target_path, "wb") as fp:
                    fp.write(image_file_object.data)
                
                extracted_images.append({
                    "page": p_idx + 1,
                    "filename": img_filename,
                    "relative_path": f"data/images/{img_filename}"
                })
        except Exception as e:
            pass

    print(f"[✓] Berhasil mengekstrak {len(extracted_images)} gambar ke {IMAGES_DIR}")

    # 2. Ekstrak teks dari PDF
    print("[*] Mengekstrak teks soal...")
    full_text = ""
    for idx, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        full_text += f"\n--- HALAMAN {idx + 1} ---\n" + page_text

    # Simpan teks hasil ekstraksi untuk memudahkan copy-paste ke AI
    txt_dump_path = os.path.join(PACKS_DIR, f"{safe_name}_teks_mentah.txt")
    with open(txt_dump_path, "w", encoding="utf-8") as f:
        f.write(full_text)
    print(f"[✓] Teks mentah PDF tersimpan di: {txt_dump_path}")

    # 3. Heuristic Regex Parser untuk memisahkan butir soal
    # Mencari pola nomor soal: misal "1.", "2.", "1 )"
    q_pattern = re.compile(r'(?:^|\n)\s*(\d{1,3})\s*[\.\)]\s*(.*?)(?=(?:\n\s*\d{1,3}\s*[\.\)]|\Z))', re.DOTALL)
    matches = list(q_pattern.finditer(full_text))

    soal_list = []
    print(f"[*] Mendeteksi perkiraan butir soal melalui pola nomor...")

    for m in matches:
        q_num = int(m.group(1))
        q_raw = m.group(2).strip()

        # Pisahkan pertanyaan dan opsi A-E
        # Mencari pola A. B. C. D. E.
        opts = {"A": "", "B": "", "C": "", "D": "", "E": ""}
        opt_pattern = re.compile(r'([A-E])\s*[\.\)]\s*(.*?)(?=(?:[A-E]\s*[\.\)]|\n\s*Kunci|\n\s*Jawaban|\Z))', re.DOTALL)
        opt_matches = list(opt_pattern.finditer(q_raw))

        vignette = q_raw
        if opt_matches:
            first_opt_start = opt_matches[0].start()
            vignette = q_raw[:first_opt_start].strip()
            for om in opt_matches:
                k = om.group(1)
                opts[k] = om.group(2).strip()

        # Deteksi kunci jika ada di teks
        kunci_match = re.search(r'(?:kunci|jawaban|pembahasan)\s*[:=]?\s*([A-E])', q_raw, re.IGNORECASE)
        kunci = kunci_match.group(1).upper() if kunci_match else "A"

        # Hubungkan gambar jika ada gambar di halaman yang berdekatan
        associated_image = None
        if len(extracted_images) > 0 and ("gambar" in vignette.lower() or "ct scan" in vignette.lower() or "ekg" in vignette.lower() or "rontgen" in vignette.lower()):
            associated_image = extracted_images[0]["relative_path"]

        soal_list.append({
            "nomor": q_num,
            "bidang": "Umum",
            "pertanyaan": vignette,
            "gambar_soal": associated_image,
            "opsi": opts,
            "kunci_jawaban": kunci,
            "pembahasan_umum": "Pembahasan dapat ditambahkan atau di-generate via AI.",
            "gambar_pembahasan": None,
            "alasan_opsi": {
                "A": "", "B": "", "C": "", "D": "", "E": ""
            }
        })

    print(f"[✓] Terdeteksi {len(soal_list)} butir soal.")

    # 4. Bangun file JSON hasil ekstraksi
    if not output_json:
        output_json = os.path.join(PACKS_DIR, f"{safe_name}.json")

    pack_data = {
        "pack_info": {
            "id": safe_name,
            "judul": pdf_basename.replace("_", " ").title(),
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": f"Hasil ekstraksi otomatis dari PDF '{os.path.basename(pdf_path)}' ({len(soal_list)} soal, {len(extracted_images)} gambar)."
        },
        "soal": soal_list
    }

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(pack_data, f, indent=2, ensure_ascii=False)

    print(f"[✓] File paket JSON tersimpan di: {output_json}")
    print(f"[*] Anda sekarang dapat mengedit nama/butir soal langsung melalui aplikasi web!")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Penggunaan: python tools/extract_pdf.py <dokumen.pdf> [output.json]")
    else:
        out_f = sys.argv[2] if len(sys.argv) > 2 else None
        extract_pdf(sys.argv[1], out_f)
