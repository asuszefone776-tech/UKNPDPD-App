#!/usr/bin/env python3
"""
UKMPPD Multi-Source Batch PDF-to-Pack Parser
Mengekstrak soal, opsi A-E, kunci jawaban eksak, bidang klinis, dan pembahasan
dari PDF sumber Mediko, Medsense Kunci, dan Ingenio Pembahasan.
"""

import os
import re
import json
import logging
from collections import Counter

logging.getLogger("pypdf").setLevel(logging.ERROR)
from pypdf import PdfReader

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS_DIR = os.path.join(APP_DIR, "data", "packs")
REPO_DIR = r"C:\Users\FA506IC\Documents\CBT UKMPPD"

# Keyword classifier for PDFs that don't explicitly label bidang per question (e.g. Medsense Kunci)
BIDANG_RULES = [
    ("Oftalmologi (Mata)", ["mata", "visus", "vod", "vos", "vods", "konjungtiva", "kornea", "lensa", "funduskopi", "oftalmoskopi", "katarak", "glaukoma", "hirschberg", "ptosis", "hordeolum", "kalazion", "pterigium", "blefaritis"]),
    ("THT-KL", ["telinga", "tht", "membran timpani", "audiometri", "rinne", "weber", "hidung", "rhinitis", "sinusitis", "tonsil", "faring", "laring", "epistaksis", "otitis", "serumen", "vertigo", "tinitus", "disfonia"]),
    ("Obstetri & Ginekologi", ["hamil", "kehamilan", "g1p", "g2p", "g3p", "g4p", "gravida", "partus", "persalinan", "nifas", "hpht", "tfu", "djj", "leopold", "plasenta", "ketuban", "serviks", "vagina", "keputihan", "amenore", "haid", "menstruasi", "kb ", "kontrasepsi", "eklampsia", "preeklampsia"]),
    ("Kesehatan Anak (Pediatri)", ["bayi", "neonatus", "balita", "imunisasi", "asi ", "apgar", "anak laki-laki usia", "anak perempuan usia", "anak usia", "berusia 1 tahun", "berusia 2 tahun", "berusia 3 tahun", "berusia 4 tahun", "berusia 5 tahun", "berusia 6 tahun", "berusia 7 tahun", "berusia 8 tahun", "bulan dibawa"]),
    ("Psikiatri", ["halusinasi", "waham", "delusi", "skizofrenia", "depresi", "bipolar", "mania", "cemas", "panik", "insomnia", "bunuh diri", "status mental", "afek", "mood", "mengurung diri", "fobia", "obsesif", "kompulsif", "ptsd"]),
    ("Dermatovenerologi", ["gatal", "ruam", "makula", "papul", "vesikel", "bula", "plak", "skuama", "krusta", "eritema", "dermatitis", "tinea", "skabies", "psoriasis", "herpes", "pioderma", "kusta", "morbus hansen", "sifilis", "gonore", "ulkus durum", "koh "]),
    ("Neurologi", ["kejang", "hemiparesis", "hemiplegi", "babinski", "kaku kuduk", "kernig", "brudzinski", "nervus", "n. vii", "bell's", "stroke", "meningitis", "ensefalitis", "migrain", "nyeri kepala", "gcs", "parestesia", "tremor", "parkinson", "myasthenia", "guillain", "vertigo sentral"]),
    ("Kardiologi & Vaskular", ["ekg", "nyeri dada", "st elevasi", "stemi", "nstemi", "angina", "jvp", "murmur", "bising jantung", "gallop", "atrial fibrilasi", "svt", "av block", "hipertensi", "gagal jantung", "edema tungkai", "varises", "dvt", "troponin"]),
    ("Pulmonologi & Respirasi", ["batuk", "sesak napas", "wheezing", "mengi", "ronki", "ronkhi", "asma", "ppok", "tb paru", "tuberkulosis", "oat", "bta", "pneumonia", "efusi pleura", "pneumotoraks", "spirometri", "foto toraks", "foto thorax"]),
    ("Gastroenterohepatologi", ["nyeri perut", "epigastrium", "mual", "muntah", "diare", "melena", "hematemesis", "ikterus", "hepatomegali", "splenomegali", "asites", "sgot", "sgpt", "bilirubin", "hepatitis", "sirosis", "gastritis", "gerd", "ulkus peptikum", "pankreatitis", "kolesistitis", "murphy"]),
    ("Nefrologi & Urologi", ["berkemih", "bak ", "disuria", "hematuria", "oliguria", "anuria", "nyeri pinggang", "cva", "ureum", "kreatinin", "batu ginjal", "batu buli", "isk", "sindrom nefrotik", "glomerulonefritis", "bph", "prostat", "skrotum", "testis", "torsio", "parafimosis", "fimosis"]),
    ("Endokrinologi & Metabolik", ["diabetes", "gds", "gdp", "hba1c", "insulin", "metformin", "tiroid", "tsh", "ft4", "graves", "hipotiroid", "hipertiroid", "struma", "eksoftalmus", "kolesterol", "ldl", "trigliserida", "dislipidemia", "cushing", "addison", "asam urat", "gout"]),
    ("Hematologi & Onkologi", ["anemia", "hemoglobin", "mcv", "mch", "feritin", "talasemia", "leukemia", "limfoma", "trombositopenia", "itp", "hemofilia", "dic", "koagulasi", "transfusi", "apusan darah"]),
    ("Infeksi Tropis", ["demam berdarah", "dbd", "dengue", "ns1", "malaria", "plasmodium", "tifoid", "widal", "leptospirosis", "filariasis", "cacing", "askariasis", "ankilostoma", "taenia", "hiv", "aids", "rabies", "tetanus"]),
    ("Ilmu Bedah & Ortopedi", ["kecelakaan", "fraktur", "dislokasi", "luka bakar", "apendisitis", "mcburney", "hernia", "ileus", "peritonitis", "defans muskular", "pneumoperitoneum", "epidural", "subdural", "trauma", "orthopedi", "lutut", "sendi", "osteomielitis"]),
    ("Forensik, Medikolegal & IKM", ["visum", "otopsi", "mayat", "jenazah", "luka tembak", "kelim", "tenggelam", "gantung diri", "kode etik", "malpraktik", "informed consent", "bpjs", "puskesmas", "insidensi", "prevalensi", "odds ratio", "risiko relatif", "kohort", "case control", "cross sectional", "sensitivitas", "spesifisitas", "angka kematian"]),
]


def infer_bidang(text):
    low = (text or "").lower()
    best_cat = "Umum"
    best_score = 0
    for cat, kws in BIDANG_RULES:
        score = sum(1 for kw in kws if kw in low)
        if score > best_score:
            best_score = score
            best_cat = cat
    return best_cat


def clean_ws(text):
    text = re.sub(r"[ \t]+", " ", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# =============================================================================
# 1. MEDIKO PREMIUM BUNDLING PARSER (Poppins-Medium = Exact Answer Key)
# =============================================================================
def parse_mediko_bundling(pdf_path, pack_id, judul, deskripsi):
    reader = PdfReader(pdf_path)
    spans = []  # list of (is_medium, text)

    for page in reader.pages:
        page_spans = []

        def visitor(text, cm, tm, font_dict, font_size):
            if not text:
                return
            fn = str(font_dict.get("/BaseFont", "")) if font_dict else ""
            is_med = ("Medium" in fn) or ("Bold" in fn)
            page_spans.append((is_med, text))

        page.extract_text(visitor_text=visitor)
        spans.extend(page_spans)
        spans.append((False, "\n"))

    # Build tagged text where Medium/Bold option lines are marked with <<KEY>>
    # Actually reconstruct lines with font flags
    lines = []
    cur_text = ""
    cur_med = False
    for is_med, txt in spans:
        parts = txt.split("\n")
        for idx, part in enumerate(parts):
            if part:
                cur_text += part
                if is_med and part.strip():
                    cur_med = True
            if idx < len(parts) - 1:
                lines.append((cur_med, cur_text.strip()))
                cur_text = ""
                cur_med = False
    if cur_text.strip():
        lines.append((cur_med, cur_text.strip()))

    # Strip Mediko page header boilerplate
    skip_exact = {
        "Nilai", "0", "Tidak Terjawab 150", "Jawaban Ragu 0", "Semua", "Bidang",
        "Tidak dijawab", "Pembahasan", "Laporkan Soal"
    }
    filtered = []
    i = 0
    while i < len(lines):
        is_med, t = lines[i]
        if not t:
            i += 1
            continue
        if t.startswith("Pembahasan TO ") or t.startswith("Jawaban Benar ") or t.startswith("Waktu 00:") or re.match(r"^(Senin|Selasa|Rabu|Kamis|Jumat|Sabtu|Minggu)\s+\d+", t):
            i += 1
            continue
        if t in skip_exact:
            i += 1
            continue
        # Skip the top page navigation numbers 1..15 (bare digits without dot)
        if re.fullmatch(r"\d{1,2}", t):
            i += 1
            continue
        filtered.append((is_med, t))
        i += 1

    # Split into questions starting at "<num>."
    q_blocks = []
    cur_q = None
    for is_med, t in filtered:
        m_num = re.fullmatch(r"(\d{1,3})\.", t)
        if m_num:
            num = int(m_num.group(1))
            if 1 <= num <= 200:
                if cur_q:
                    q_blocks.append(cur_q)
                cur_q = {"nomor": num, "lines": []}
                continue
        if cur_q is not None:
            cur_q["lines"].append((is_med, t))
    if cur_q:
        q_blocks.append(cur_q)

    soal_list = []
    for blk in q_blocks:
        q_lines = blk["lines"]
        if not q_lines:
            continue
        # First line is Bidang (e.g. "Neurologi dan Psikiatri", "Bedah", etc.)
        bidang = q_lines[0][1]
        if len(bidang) > 60:
            bidang = infer_bidang(" ".join(t for _, t in q_lines))
            body_lines = q_lines
        else:
            body_lines = q_lines[1:]

        vignette_parts = []
        opsi = {}
        kunci = None
        cur_opt = None

        for is_med, t in body_lines:
            m_opt = re.match(r"^([A-E])\.\s*(.*)$", t)
            if m_opt:
                cur_opt = m_opt.group(1)
                opsi[cur_opt] = m_opt.group(2).strip()
                if is_med:
                    kunci = cur_opt
            elif cur_opt is not None:
                opsi[cur_opt] = (opsi[cur_opt] + " " + t).strip()
                if is_med:
                    kunci = cur_opt
            else:
                vignette_parts.append(t)

        pertanyaan = clean_ws(" ".join(vignette_parts))
        if len(opsi) >= 4 and len(pertanyaan) > 20:
            soal_list.append({
                "nomor": blk["nomor"],
                "bidang": bidang,
                "pertanyaan": pertanyaan,
                "gambar_soal": None,
                "opsi": {k: opsi.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
                "kunci_jawaban": kunci or "A",
                "pembahasan_umum": f"Kunci jawaban resmi Mediko: {kunci or 'A'}. ({opsi.get(kunci or 'A', '')})",
                "gambar_pembahasan": None,
                "alasan_opsi": {}
            })

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "Mediko",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


# =============================================================================
# 2. MEDSENSE KUNCI PARSER (Calibri-Bold / BoldItalic = Exact Answer Key)
# =============================================================================
def parse_medsense_kunci(pdf_path, pack_id, judul, deskripsi):
    reader = PdfReader(pdf_path)
    lines = []

    for page in reader.pages:
        page_spans = []

        def visitor(text, cm, tm, font_dict, font_size):
            if not text:
                return
            fn = str(font_dict.get("/BaseFont", "")) if font_dict else ""
            is_bold = "Bold" in fn
            page_spans.append((is_bold, text))

        page.extract_text(visitor_text=visitor)

        cur_text = ""
        cur_bold = False
        for is_bold, txt in page_spans:
            parts = txt.split("\n")
            for idx, part in enumerate(parts):
                if part:
                    cur_text += part
                    if is_bold and part.strip():
                        cur_bold = True
                if idx < len(parts) - 1:
                    s = cur_text.strip()
                    if s and s != "WATERMARK" and not re.fullmatch(r"\d{1,3}", s):
                        lines.append((cur_bold, s))
                    cur_text = ""
                    cur_bold = False
        if cur_text.strip():
            s = cur_text.strip()
            if s != "WATERMARK" and not re.fullmatch(r"\d{1,3}", s):
                lines.append((cur_bold, s))

    # Split into questions starting with "<num>. <text>"
    q_blocks = []
    cur_q = None
    expected_num = 1
    for is_bold, t in lines:
        m_num = re.match(r"^(\d{1,3})\.\s*(.*)$", t)
        if m_num:
            num = int(m_num.group(1))
            if 1 <= num <= 155 and (
                (cur_q is None and num == 1)
                or (cur_q is not None and cur_q["nomor"] < num <= cur_q["nomor"] + 3)
            ):
                if cur_q:
                    q_blocks.append(cur_q)
                cur_q = {"nomor": num, "lines": [(is_bold, m_num.group(2).strip())] if m_num.group(2).strip() else []}
                expected_num = num + 1
                continue
        if cur_q is not None:
            cur_q["lines"].append((is_bold, t))
    if cur_q:
        q_blocks.append(cur_q)

    soal_list = []
    for blk in q_blocks:
        vignette_parts = []
        opsi = {}
        kunci = None
        cur_opt = None

        for is_bold, t in blk["lines"]:
            m_opt = re.match(r"^([A-E])\.\s*(.*)$", t)
            if m_opt:
                cur_opt = m_opt.group(1)
                opsi[cur_opt] = m_opt.group(2).strip()
                if is_bold:
                    kunci = cur_opt
            elif cur_opt is not None:
                opsi[cur_opt] = (opsi[cur_opt] + " " + t).strip()
                if is_bold:
                    kunci = cur_opt
            else:
                vignette_parts.append(t)

        pertanyaan = clean_ws(" ".join(vignette_parts))
        if len(opsi) >= 4 and len(pertanyaan) > 20:
            bidang = infer_bidang(pertanyaan + " " + " ".join(opsi.values()))
            soal_list.append({
                "nomor": blk["nomor"],
                "bidang": bidang,
                "pertanyaan": pertanyaan,
                "gambar_soal": None,
                "opsi": {k: opsi.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
                "kunci_jawaban": kunci or "A",
                "pembahasan_umum": f"Kunci jawaban resmi Medsense: {kunci or 'A'}. ({opsi.get(kunci or 'A', '')})",
                "gambar_pembahasan": None,
                "alasan_opsi": {}
            })

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "Medsense",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


# =============================================================================
# 3. INGENIO PEMBAHASAN PARSER (Full Vignette + Answer Key + Reasons + Pembahasan)
# =============================================================================
def parse_ingenio_pembahasan(pdf_path, pack_id, judul, deskripsi):
    reader = PdfReader(pdf_path)
    current_bidang = "Umum"
    questions = {}  # (bidang, nomor) -> dict
    q_order = []    # preserve insertion order across all bidang
    last_q_key = None

    for page in reader.pages:
        txt = (page.extract_text() or "").strip()
        if not txt:
            continue
        lines = [ln.strip() for ln in txt.split("\n") if ln.strip()]
        if not lines:
            continue

        # Category divider page (short, no SOAL / PEMBAHASAN)
        if len(txt) < 60 and not txt.upper().startswith("SOAL") and not txt.upper().startswith("PEMBAHASAN"):
            cand = " ".join(lines).replace("- ", "").strip()
            if len(cand) >= 3 and not cand.isdigit():
                current_bidang = cand
            continue

        m_soal = re.match(r"^SOAL\s+(\d{1,3})\b", lines[0], re.IGNORECASE)
        if m_soal:
            q_num = int(m_soal.group(1))
            q_key = (current_bidang, q_num)
            last_q_key = q_key
            body_lines = lines[1:]

            # Parse vignette & options
            vignette_parts = []
            opsi_raw = {}
            cur_opt = None
            for ln in body_lines:
                m_opt = re.match(r"^([A-E])\.\s*(.*)$", ln)
                if m_opt:
                    cur_opt = m_opt.group(1)
                    opsi_raw[cur_opt] = m_opt.group(2).strip()
                elif cur_opt is not None:
                    if re.fullmatch(r"\d{1,3}", ln):
                        continue
                    opsi_raw[cur_opt] = (opsi_raw[cur_opt] + " " + ln).strip()
                else:
                    vignette_parts.append(ln)

            has_arrows = sum(1 for v in opsi_raw.values() if "→" in v or "->" in v)

            if q_key not in questions:
                questions[q_key] = {
                    "nomor": len(q_order) + 1,
                    "bidang": current_bidang,
                    "pertanyaan": clean_ws(" ".join(vignette_parts)),
                    "gambar_soal": None,
                    "opsi": {k: opsi_raw.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
                    "kunci_jawaban": None,
                    "pembahasan_umum": "",
                    "gambar_pembahasan": None,
                    "alasan_opsi": {}
                }
                q_order.append(q_key)

            # If this is the answer slide (options have arrows explaining wrong options)
            if has_arrows >= 2:
                q_obj = questions[q_key]
                no_arrow_keys = []
                for k in ["A", "B", "C", "D", "E"]:
                    val = opsi_raw.get(k, "")
                    if "→" in val or "->" in val:
                        sep = "→" if "→" in val else "->"
                        opt_clean, reason = val.split(sep, 1)
                        if not q_obj["opsi"].get(k) or q_obj["opsi"][k] == "-":
                            q_obj["opsi"][k] = opt_clean.strip()
                        q_obj["alasan_opsi"][k] = f"SALAH. {reason.strip()}"
                    else:
                        if val:
                            no_arrow_keys.append(k)
                            if not q_obj["opsi"].get(k) or q_obj["opsi"][k] == "-":
                                q_obj["opsi"][k] = val.strip()
                if len(no_arrow_keys) == 1:
                    key = no_arrow_keys[0]
                    q_obj["kunci_jawaban"] = key
                    q_obj["alasan_opsi"][key] = f"BENAR. {q_obj['opsi'].get(key, '')} merupakan jawaban yang paling tepat."
            continue

        # Pembahasan pages following SOAL N
        if lines[0].upper().startswith("PEMBAHASAN") and last_q_key in questions:
            content = "\n".join(lines[1:]).strip()
            if content:
                q_obj = questions[last_q_key]
                if q_obj["pembahasan_umum"]:
                    q_obj["pembahasan_umum"] += "\n\n" + content
                else:
                    q_obj["pembahasan_umum"] = content

    # Finalize ordered list with sequential 1..N numbering
    soal_list = []
    for q_key in q_order:
        q = questions[q_key]
        if not q["kunci_jawaban"]:
            q["kunci_jawaban"] = "A"
        if not q["pembahasan_umum"]:
            q["pembahasan_umum"] = f"Kunci jawaban Ingenio: {q['kunci_jawaban']}."
        if len(q["pertanyaan"]) > 20:
            q["nomor"] = len(soal_list) + 1
            soal_list.append(q)

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "Ingenio",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


def run_stage_1():
    jobs = [
        ("mediko", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Mediko Premium Bundling 3.pdf",
         "mediko-to-premium-bundling-3-2025", "TO Mediko Premium Bundling 3 (Agustus 2025)",
         "Try Out CBT UKMPPD 150 soal lengkap dari Mediko Premium Bundling 3 Batch III 2025 dengan kunci jawaban resmi.",
         "mediko_to_premium_bundling_3_2025.json"),

        ("mediko", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Mediko Premium Bundling 4.pdf",
         "mediko-to-premium-bundling-4-2025", "TO Mediko Premium Bundling 4 (Agustus 2025)",
         "Try Out CBT UKMPPD 150 soal lengkap dari Mediko Premium Bundling 4 Batch III 2025 dengan kunci jawaban resmi.",
         "mediko_to_premium_bundling_4_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO AIPKI-1 Medsense Kunci.pdf",
         "medsense-to-aipki-1-feb-2025", "TO AIPKI 1 Medsense (Februari 2025)",
         "Try Out AIPKI 1 Medsense Batch I Februari 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_1_feb_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO AIPKI-2 Medsense Kunci.pdf",
         "medsense-to-aipki-2-feb-2025", "TO AIPKI 2 Medsense (Februari 2025)",
         "Try Out AIPKI 2 Medsense Batch I Februari 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_2_feb_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO AIPKI 1 Medsense Kunci.pdf",
         "medsense-to-aipki-1-mei-2025", "TO AIPKI 1 Medsense (Mei 2025)",
         "Try Out AIPKI 1 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_1_mei_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO AIPKI 2 Medsense Kunci.pdf",
         "medsense-to-aipki-2-mei-2025", "TO AIPKI 2 Medsense (Mei 2025)",
         "Try Out AIPKI 2 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_2_mei_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Medsense AIPKI 2 Kunci.pdf",
         "medsense-to-aipki-2-agu-2025", "TO AIPKI 2 Medsense (Agustus 2025)",
         "Try Out AIPKI 2 Medsense Batch III Agustus 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_2_agu_2025.json"),

        ("ingenio", r"Kumpulan TO & Kunci ⭐\2024 Batch IV TO & Kunci November\Ingenio_TO UKMPPD November 2024 Pembahasan.pdf",
         "ingenio-to-ukmppd-nov-2024", "TO UKMPPD Ingenio (November 2024) + Pembahasan",
         "Try Out UKMPPD Ingenio Batch IV November 2024 lengkap dengan kunci jawaban, alasan per opsi A-E, dan pembahasan klinis.",
         "ingenio_to_ukmppd_nov_2024.json"),
    ]

    os.makedirs(PACKS_DIR, exist_ok=True)
    print("=" * 72)
    print("  STAGE 1: EKSTRAKSI 8 PAKET FULL TO (MEDIKO, MEDSENSE, INGENIO)")
    print("=" * 72)

    for parser_type, rel_pdf, pid, judul, desc, out_name in jobs:
        pdf_path = os.path.join(REPO_DIR, rel_pdf)
        if not os.path.exists(pdf_path):
            print(f"[!] SKIP (not found): {rel_pdf}")
            continue

        if parser_type == "mediko":
            pack = parse_mediko_bundling(pdf_path, pid, judul, desc)
        elif parser_type == "medsense":
            pack = parse_medsense_kunci(pdf_path, pid, judul, desc)
        elif parser_type == "ingenio":
            pack = parse_ingenio_pembahasan(pdf_path, pid, judul, desc)
        else:
            continue

        out_path = os.path.join(PACKS_DIR, out_name)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(pack, f, indent=2, ensure_ascii=False)

        soal = pack["soal"]
        key_dist = dict(sorted(Counter(q["kunci_jawaban"] for q in soal).items()))
        valid_opts = sum(1 for q in soal if all(q["opsi"].get(k, "-") != "-" for k in ["A", "B", "C", "D", "E"]))
        print(f"[✓] {judul}")
        print(f"    -> {out_name} | Total: {len(soal)} soal | Full A-E: {valid_opts} | Distribusi Kunci: {key_dist}")


# =============================================================================
# 4. VOSMED PEMBAHASAN PARSER (Explicit JAWABAN + KATA KUNCI + Pembahasan)
# =============================================================================
def parse_vosmed_pembahasan(pdf_path, pack_id, judul, bidang_default, deskripsi):
    reader = PdfReader(pdf_path)
    soal_list = []
    current_q = None

    for page in reader.pages:
        txt = (page.extract_text() or "").strip()
        if not txt:
            continue
        lines = [ln.strip() for ln in txt.split("\n") if ln.strip()]
        if not lines:
            continue

        upper_txt = txt.upper()

        # Answer slide: contains JAWABAN and/or KATA KUNCI DIAGNOSIS
        if "JAWABAN" in upper_txt and current_q is not None:
            m_dx = re.search(r"KATA\s+KUNCI\s+DIAGNOSIS(?:\s+KERJA)?\s*[:\-]?\s*(.+)", txt, re.IGNORECASE)
            if m_dx:
                dx = m_dx.group(1).strip()
                if dx and not current_q["pembahasan_umum"]:
                    current_q["pembahasan_umum"] = f"Diagnosis Kerja: {dx}"
            # Find answer letter after JAWABAN
            m_ans = re.search(r"JAWABAN\s*[:\-]?\s*\n?\s*([A-E])\.\s*([^\n]*)", txt, re.IGNORECASE)
            if m_ans:
                current_q["kunci_jawaban"] = m_ans.group(1).upper()
            continue

        # Question slide: has options A. B. C. D. (and not JAWABAN)
        has_a = bool(re.search(r"(?:^|\n)A\.\s+", txt))
        has_b = bool(re.search(r"(?:^|\n)B\.\s+", txt))
        has_c = bool(re.search(r"(?:^|\n)C\.\s+", txt))
        if has_a and has_b and has_c and "JAWABAN" not in upper_txt:
            vignette_parts = []
            opsi = {}
            cur_opt = None
            for ln in lines:
                m_opt = re.match(r"^([A-E])\.\s*(.*)$", ln)
                if m_opt:
                    cur_opt = m_opt.group(1)
                    opsi[cur_opt] = m_opt.group(2).strip()
                elif cur_opt is not None:
                    if re.fullmatch(r"\d{1,4}", ln):
                        continue
                    opsi[cur_opt] = (opsi[cur_opt] + " " + ln).strip()
                else:
                    vignette_parts.append(ln)

            pertanyaan = clean_ws(" ".join(vignette_parts))
            if len(pertanyaan) > 25 and len(opsi) >= 4:
                current_q = {
                    "nomor": len(soal_list) + 1,
                    "bidang": bidang_default,
                    "pertanyaan": pertanyaan,
                    "gambar_soal": None,
                    "opsi": {k: opsi.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
                    "kunci_jawaban": None,
                    "pembahasan_umum": "",
                    "gambar_pembahasan": None,
                    "alasan_opsi": {}
                }
                soal_list.append(current_q)
            continue

        # Theory / Pembahasan slide following current_q (cap at 1200 chars)
        if current_q is not None and len(current_q["pembahasan_umum"]) < 1200 and len(txt) > 30:
            snippet = clean_ws(txt)
            if current_q["pembahasan_umum"]:
                current_q["pembahasan_umum"] = (current_q["pembahasan_umum"] + "\n\n" + snippet)[:1200]
            else:
                current_q["pembahasan_umum"] = snippet[:1200]

    # Filter only questions where key was found (or finalize cleanly)
    final_soal = []
    for q in soal_list:
        if not q["kunci_jawaban"]:
            continue
        if not q["pembahasan_umum"]:
            q["pembahasan_umum"] = f"Kunci jawaban VOSMED: {q['kunci_jawaban']}. ({q['opsi'].get(q['kunci_jawaban'], '')})"
        q["nomor"] = len(final_soal) + 1
        final_soal.append(q)

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "VOSMED",
            "tipe": "Stase",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": final_soal
    }


# =============================================================================
# 5. SEJAWAT PEMBAHASAN PARSER (Options with arrows + DIAGNOSIS + Pembahasan)
# =============================================================================
def parse_sejawat_pembahasan(pdf_path, pack_id, judul, deskripsi):
    reader = PdfReader(pdf_path)
    soal_list = []
    current_q = None

    for page in reader.pages:
        txt = (page.extract_text() or "").strip()
        if not txt:
            continue
        lines = [ln.strip() for ln in txt.split("\n") if ln.strip()]
        if not lines:
            continue

        has_a = bool(re.search(r"(?:^|\n)A\.\s+", txt))
        has_b = bool(re.search(r"(?:^|\n)B\.\s+", txt))
        has_c = bool(re.search(r"(?:^|\n)C\.\s+", txt))

        if has_a and has_b and has_c:
            vignette_parts = []
            opsi_raw = {}
            cur_opt = None
            dx_line = ""
            bottom_ans_text = ""

            for ln in lines:
                if ln.upper().startswith("DIAGNOSIS"):
                    dx_line = ln
                    cur_opt = None
                    continue
                if ln.upper() in {"SKDI", "4A", "4B", "3A", "3B", "2", "1"}:
                    cur_opt = None
                    continue
                m_opt = re.match(r"^([A-E])\.\s*(.*)$", ln)
                if m_opt:
                    k = m_opt.group(1)
                    val = m_opt.group(2).strip()
                    if dx_line:
                        # Bottom answer line after DIAGNOSIS
                        bottom_ans_text = val
                    elif k not in opsi_raw:
                        cur_opt = k
                        opsi_raw[k] = val
                elif cur_opt is not None:
                    opsi_raw[cur_opt] = (opsi_raw[cur_opt] + " " + ln).strip()
                elif not dx_line:
                    vignette_parts.append(ln)

            pertanyaan = clean_ws(" ".join(vignette_parts))
            if len(pertanyaan) > 25 and len(opsi_raw) >= 4:
                opsi_clean = {}
                alasan_opsi = {}
                no_arrow_keys = []

                for k in ["A", "B", "C", "D", "E"]:
                    raw_v = opsi_raw.get(k, "")
                    if "→" in raw_v or "->" in raw_v:
                        sep = "→" if "→" in raw_v else "->"
                        opt_txt, reason = raw_v.split(sep, 1)
                        opsi_clean[k] = opt_txt.strip() or "-"
                        alasan_opsi[k] = f"SALAH. {reason.strip()}"
                    else:
                        opsi_clean[k] = raw_v.strip() or "-"
                        if raw_v.strip():
                            no_arrow_keys.append(k)

                kunci = None
                if len(no_arrow_keys) == 1:
                    kunci = no_arrow_keys[0]
                elif bottom_ans_text:
                    low_ans = bottom_ans_text.lower()
                    for k in ["A", "B", "C", "D", "E"]:
                        if opsi_clean[k].lower() in low_ans or low_ans in opsi_clean[k].lower():
                            kunci = k
                            break

                if kunci:
                    alasan_opsi[kunci] = f"BENAR. {opsi_clean[kunci]} merupakan jawaban yang tepat."
                    current_q = {
                        "nomor": len(soal_list) + 1,
                        "bidang": infer_bidang(pertanyaan + " " + dx_line),
                        "pertanyaan": pertanyaan,
                        "gambar_soal": None,
                        "opsi": opsi_clean,
                        "kunci_jawaban": kunci,
                        "pembahasan_umum": dx_line if dx_line else f"Kunci jawaban Sejawat: {kunci}. ({opsi_clean[kunci]})",
                        "gambar_pembahasan": None,
                        "alasan_opsi": alasan_opsi
                    }
                    soal_list.append(current_q)
            continue

        # Theory slide following current_q
        if current_q is not None and len(current_q["pembahasan_umum"]) < 1200 and len(txt) > 35:
            snippet = clean_ws(txt)
            current_q["pembahasan_umum"] = (current_q["pembahasan_umum"] + "\n\n" + snippet)[:1200]

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "Sejawat",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


def run_stage_2():
    jobs = [
        # 5 Medsense Full 150-Soal Packs (2025-2026)
        ("medsense", r"Kumpulan TO & Kunci ⭐\2026 Batch I TO & Kunci Februari\[Medsense] TO AIPKI-2 Kunci Jawaban.pdf",
         "medsense-to-aipki-2-feb-2026", "TO AIPKI 2 Medsense (Februari 2026)", None,
         "Try Out AIPKI 2 Medsense Batch I Februari 2026 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_2_feb_2026.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO Pemanasan UKMPPD Medsense Kunci.pdf",
         "medsense-to-pemanasan-feb-2025", "TO Pemanasan UKMPPD Medsense (Februari 2025)", None,
         "Try Out Pemanasan UKMPPD Medsense Batch I Februari 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_pemanasan_feb_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO Prediksi AIPKI Kunci.pdf",
         "medsense-to-prediksi-aipki-feb-2025", "TO Prediksi AIPKI Medsense (Februari 2025)", None,
         "Try Out Prediksi AIPKI Medsense Batch I Februari 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_prediksi_aipki_feb_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO AIPKI 3 Medsense Kunci.pdf",
         "medsense-to-aipki-3-mei-2025", "TO AIPKI 3 Medsense (Mei 2025)", None,
         "Try Out AIPKI 3 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_aipki_3_mei_2025.json"),

        ("medsense", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Medsense UKMPPD 2 Kunci.pdf",
         "medsense-to-ukmppd-2-agu-2025", "TO UKMPPD 2 Medsense (Agustus 2025)", None,
         "Try Out UKMPPD 2 Medsense Batch III Agustus 2025 lengkap dengan kunci jawaban resmi.",
         "medsense_to_ukmppd_2_agu_2025.json"),

        # 5 VOSMED Stase Packs
        ("vosmed", r"VOSMED\PEMBAHASAN\[TOP] Pembahasan Anestesi Batch 4 (2020).pdf",
         "vosmed-stase-anestesi", "Stase Anestesi & Kegawatdaruratan — VOSMED", "Anestesi & Kegawatdaruratan",
         "Paket fokus Stase Anestesi & Kegawatdaruratan VOSMED lengkap dengan kunci jawaban dan pembahasan.",
         "vosmed_stase_anestesi.json"),

        ("vosmed", r"VOSMED\PEMBAHASAN\[TOP] Pembahasan IPD Batch 4 (2020).pdf",
         "vosmed-stase-ipd", "Stase Ilmu Penyakit Dalam (IPD) — VOSMED", "Ilmu Penyakit Dalam",
         "Paket fokus Stase Ilmu Penyakit Dalam VOSMED lengkap dengan kunci jawaban dan pembahasan.",
         "vosmed_stase_ipd.json"),

        ("vosmed", r"VOSMED\PEMBAHASAN\[TOP] Pembahasan KULIT Batch 4 (2020).pdf",
         "vosmed-stase-kulit", "Stase Dermatovenerologi (Kulit) — VOSMED", "Dermatovenerologi",
         "Paket fokus Stase Kulit & Kelamin VOSMED lengkap dengan kunci jawaban dan pembahasan.",
         "vosmed_stase_kulit.json"),

        ("vosmed", r"VOSMED\PEMBAHASAN\[TOP] Pembahasan MATA Batch 4 (2020).pdf",
         "vosmed-stase-mata", "Stase Oftalmologi (Mata) — VOSMED", "Oftalmologi (Mata)",
         "Paket fokus Stase Ilmu Kesehatan Mata VOSMED lengkap dengan kunci jawaban dan pembahasan.",
         "vosmed_stase_mata.json"),

        ("vosmed", r"VOSMED\PEMBAHASAN\[TOP] Pembahasan THT (2020).pdf",
         "vosmed-stase-tht", "Stase THT-KL — VOSMED", "THT-KL",
         "Paket fokus Stase THT-KL VOSMED lengkap dengan kunci jawaban dan pembahasan.",
         "vosmed_stase_tht.json"),

        # 2 Sejawat Full TO Pembahasan Packs
        ("sejawat", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO UI Sejawat 5 Pembahasan.pdf",
         "sejawat-to-ui-5-feb-2025", "TO UI Sejawat 5 (Februari 2025) + Pembahasan", None,
         "Try Out UI Sejawat 5 Batch I Februari 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan.",
         "sejawat_to_ui_5_feb_2025.json"),

        ("sejawat", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO UI Sejawat 1 Pembahasan.pdf",
         "sejawat-to-ui-1-feb-2025", "TO UI Sejawat 1 (Februari 2025) + Pembahasan", None,
         "Try Out UI Sejawat 1 Batch I Februari 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan.",
         "sejawat_to_ui_1_feb_2025.json"),
    ]

    os.makedirs(PACKS_DIR, exist_ok=True)
    print("=" * 72)
    print("  STAGE 2: EKSTRAKSI 12 PAKET (MEDSENSE 2025-2026, VOSMED, SEJAWAT)")
    print("=" * 72)

    for parser_type, rel_pdf, pid, judul, bidang_def, desc, out_name in jobs:
        pdf_path = os.path.join(REPO_DIR, rel_pdf)
        if not os.path.exists(pdf_path):
            print(f"[!] SKIP (not found): {rel_pdf}")
            continue

        try:
            if parser_type == "medsense":
                pack = parse_medsense_kunci(pdf_path, pid, judul, desc)
            elif parser_type == "vosmed":
                pack = parse_vosmed_pembahasan(pdf_path, pid, judul, bidang_def, desc)
            elif parser_type == "sejawat":
                pack = parse_sejawat_pembahasan(pdf_path, pid, judul, desc)
            else:
                continue
        except Exception as e:
            print(f"[!] ERR {judul}: {e}")
            continue

        soal = pack["soal"]
        if len(soal) < 10:
            print(f"[!] SKIP (<10 soal valid): {judul} (hanya {len(soal)} soal)")
            continue

        out_path = os.path.join(PACKS_DIR, out_name)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(pack, f, indent=2, ensure_ascii=False)

        key_dist = dict(sorted(Counter(q["kunci_jawaban"] for q in soal).items()))
        valid_opts = sum(1 for q in soal if all(q["opsi"].get(k, "-") != "-" for k in ["A", "B", "C", "D", "E"]))
        print(f"[✓] {judul}")
        print(f"    -> {out_name} | Total: {len(soal)} soal | Full A-E: {valid_opts} | Distribusi Kunci: {key_dist}")


# =============================================================================
# 6. MEDSENSE PEMBAHASAN PARSER (Official ~1,100-page Pembahasan.pdf)
# =============================================================================
def dedup_doubled_headers(text):
    if not text:
        return ""
    # Fix doubled slide headers like "DefinisiDefinisi", "TatalaksanaTatalaksana", "Manifestasi KlinisManifestasi Klinis"
    text = re.sub(r"\b([A-Z][a-zA-Z]{3,}(?:\s+[A-Z][a-zA-Z]{2,})?)\1\b", r"\1", text)
    return text


def _parse_options_from_lines(lines):
    vignette_parts = []
    opsi = {}
    cur_opt = None
    for ln in lines:
        if ln.lower().startswith("referensi:"):
            continue
        m_opt = re.match(r"^([A-E])\.\s*(.*)$", ln)
        if m_opt:
            cur_opt = m_opt.group(1)
            opsi[cur_opt] = m_opt.group(2).strip()
        elif cur_opt is not None:
            opsi[cur_opt] = (opsi[cur_opt] + " " + ln).strip()
        else:
            vignette_parts.append(ln)
    return clean_ws(" ".join(vignette_parts)), opsi


def parse_medsense_pembahasan(pdf_path, pack_id, judul, deskripsi, existing_json_path=None):
    existing_by_num = {}
    if existing_json_path and os.path.exists(existing_json_path):
        try:
            with open(existing_json_path, "r", encoding="utf-8") as f:
                old_pack = json.load(f)
            for q in old_pack.get("soal", []):
                existing_by_num[int(q.get("nomor", 0))] = q
        except Exception:
            existing_by_num = {}

    reader = PdfReader(pdf_path)
    blocks = []  # list of {"nomor": int, "bidang": str, "pages": list[list[str]]}
    cur_blk = None

    for page in reader.pages:
        raw = (page.extract_text() or "").strip()
        if not raw:
            continue
        lines = [
            ln.strip()
            for ln in raw.split("\n")
            if ln.strip() and ln.strip() != "WATERMARK" and not re.fullmatch(r"\d+\s*/\s*\d+", ln.strip())
        ]
        if not lines:
            continue

        # Detect divider slide:
        # 1) Standard Medsense TO: ["1", "Oftalmologi"]
        # 2) Medsense AKTAPRO: ["GEH", "1"]
        if len(lines) <= 3 and len(raw) < 120:
            m_div_first = re.fullmatch(r"(\d{1,3})", lines[0])
            m_div_last = re.fullmatch(r"(\d{1,3})", lines[-1]) if len(lines) >= 2 else None
            num = None
            bidang_lbl = ""
            if m_div_first:
                num = int(m_div_first.group(1))
                bidang_lbl = " ".join(lines[1:]).strip() if len(lines) > 1 else ""
            elif m_div_last:
                num = int(m_div_last.group(1))
                bidang_lbl = " ".join(lines[:-1]).strip()

            if num is not None and 1 <= num <= 200 and (cur_blk is None or num > cur_blk["nomor"] or num == cur_blk["nomor"] + 1):
                if bidang_lbl and len(bidang_lbl) <= 60:
                    bidang_lbl = dedup_doubled_headers(bidang_lbl)
                else:
                    bidang_lbl = ""
                cur_blk = {"nomor": num, "bidang": bidang_lbl, "pages": []}
                blocks.append(cur_blk)
                continue

        if cur_blk is not None:
            cur_blk["pages"].append(lines)

    soal_list = []
    for blk in blocks:
        num = blk["nomor"]
        old_q = existing_by_num.get(num)
        pertanyaan = ""
        opsi = {}
        kunci = None
        alasan_opsi = {}
        theory_parts = []
        seen_q_slide = False

        for lines in blk["pages"]:
            joined = "\n".join(lines)
            first_low = lines[0].lower()

            # Check if this is "Jawaban Lainnya" slide
            is_jawaban_lainnya = first_low.startswith("jawaban lainnya")
            arrow_count = sum(1 for ln in lines if ("→" in ln or "->" in ln))

            if is_jawaban_lainnya or (arrow_count >= 2 and any(re.match(r"^[A-E]\.\s*", ln) for ln in lines)):
                body = lines[1:] if is_jawaban_lainnya else lines
                _, opt_map = _parse_options_from_lines(body)
                no_arrow = []
                for k in ["A", "B", "C", "D", "E"]:
                    val = opt_map.get(k, "")
                    if not val:
                        continue
                    if "→" in val or "->" in val:
                        sep = "→" if "→" in val else "->"
                        opt_clean, reason = val.split(sep, 1)
                        if k not in opsi or opsi[k] == "-":
                            opsi[k] = opt_clean.strip()
                        alasan_opsi[k] = f"SALAH. {reason.strip()}"
                    else:
                        no_arrow.append(k)
                        if k not in opsi or opsi[k] == "-":
                            opsi[k] = val.strip()
                if len(no_arrow) == 1:
                    kunci = no_arrow[0]
                    alasan_opsi[kunci] = f"BENAR. {opsi.get(kunci, '')} merupakan jawaban yang paling tepat."
                continue

            # Check if this is a question slide (has A., B., C., D.)
            opt_hits = sum(1 for ln in lines if re.match(r"^[A-E]\.\s+", ln))
            if opt_hits >= 4:
                if not seen_q_slide:
                    v_text, opt_map = _parse_options_from_lines(lines)
                    if len(v_text) > 20:
                        pertanyaan = v_text
                        for k, v in opt_map.items():
                            opsi[k] = v
                        seen_q_slide = True
                # Skip duplicate question slide
                continue

            # Otherwise, treat as clinical theory / pembahasan slide
            if len(joined) > 40:
                cleaned = dedup_doubled_headers(clean_ws(joined))
                # Avoid adding duplicate of vignette
                if pertanyaan and cleaned[:50] == pertanyaan[:50]:
                    continue
                theory_parts.append(cleaned)

        # Fallback to existing verified Kunci.pdf data when needed
        if old_q:
            if not pertanyaan or len(pertanyaan) < 20:
                pertanyaan = old_q.get("pertanyaan", "")
            if len(opsi) < 4:
                opsi = old_q.get("opsi", opsi)
            # Preserve verified Kunci.pdf answer key if Jawaban Lainnya didn't yield a unique key
            if not kunci and old_q.get("kunci_jawaban") in ["A", "B", "C", "D", "E"]:
                kunci = old_q["kunci_jawaban"]

        if len(opsi) < 4 or len(pertanyaan) < 20:
            continue

        kunci = kunci or "A"
        bidang = blk["bidang"] or (old_q.get("bidang") if old_q else "") or infer_bidang(pertanyaan + " " + " ".join(opsi.values()))

        pembahasan_umum = "\n\n".join(theory_parts)
        if len(pembahasan_umum) > 1500:
            pembahasan_umum = pembahasan_umum[:1497].rsplit(" ", 1)[0] + "..."
        if not pembahasan_umum:
            pembahasan_umum = f"Kunci jawaban resmi Medsense: {kunci}. ({opsi.get(kunci, '')})"

        soal_list.append({
            "nomor": num,
            "bidang": bidang,
            "pertanyaan": pertanyaan,
            "gambar_soal": old_q.get("gambar_soal") if old_q else None,
            "opsi": {k: opsi.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
            "kunci_jawaban": kunci,
            "pembahasan_umum": pembahasan_umum,
            "gambar_pembahasan": old_q.get("gambar_pembahasan") if old_q else None,
            "alasan_opsi": alasan_opsi
        })

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "Medsense",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


# =============================================================================
# 7. ATRIA DRILLING CLASS PARSER (_unlocked.pdf)
# =============================================================================
def parse_atria_drilling(pdf_path, pack_id, judul, deskripsi):
    reader = PdfReader(pdf_path)
    blocks = []
    cur_blk = None

    for page in reader.pages:
        raw = (page.extract_text() or "").strip()
        if not raw:
            continue
        lines = [ln.strip() for ln in raw.split("\n") if ln.strip()]
        if not lines:
            continue

        # Standalone number divider slide
        if len(lines) == 1 and re.fullmatch(r"\d{1,3}", lines[0]):
            num = int(lines[0])
            if 1 <= num <= 200:
                cur_blk = {"nomor": num, "pages": []}
                blocks.append(cur_blk)
                continue

        if cur_blk is not None:
            cur_blk["pages"].append(lines)

    soal_list = []
    for blk in blocks:
        num = blk["nomor"]
        pertanyaan = ""
        opsi = {}
        kunci = None
        theory_parts = []
        seen_q_slide = False

        for lines in blk["pages"]:
            joined = "\n".join(lines)

            # Check if this is an answer slide ("Jawaban:" followed by "A. ...")
            m_ans = re.search(r"Jawaban\s*:\s*\n?\s*([A-E])[\.\)]\s*(.*)", joined, re.IGNORECASE)
            if m_ans:
                kunci = m_ans.group(1).upper()
                cleaned = clean_ws(joined)
                if len(cleaned) > 30:
                    theory_parts.append(cleaned)
                continue

            # Check if this is the question slide
            opt_hits = sum(1 for ln in lines if re.match(r"^[A-E]\.\s+", ln))
            if opt_hits >= 4 and not seen_q_slide:
                v_text, opt_map = _parse_options_from_lines(lines)
                if len(v_text) > 20:
                    pertanyaan = v_text
                    opsi = opt_map
                    seen_q_slide = True
                    continue

            # Theory slide
            if len(joined) > 40:
                cleaned = clean_ws(joined)
                if pertanyaan and cleaned[:50] == pertanyaan[:50]:
                    continue
                theory_parts.append(cleaned)

        if len(opsi) < 4 or len(pertanyaan) < 20:
            continue

        kunci = kunci or "A"
        bidang = infer_bidang(pertanyaan + " " + " ".join(opsi.values()))
        pembahasan_umum = "\n\n".join(theory_parts)
        if len(pembahasan_umum) > 1400:
            pembahasan_umum = pembahasan_umum[:1397].rsplit(" ", 1)[0] + "..."
        if not pembahasan_umum:
            pembahasan_umum = f"Kunci jawaban resmi Atria: {kunci}. ({opsi.get(kunci, '')})"

        soal_list.append({
            "nomor": num,
            "bidang": bidang,
            "pertanyaan": pertanyaan,
            "gambar_soal": None,
            "opsi": {k: opsi.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
            "kunci_jawaban": kunci,
            "pembahasan_umum": pembahasan_umum,
            "gambar_pembahasan": None,
            "alasan_opsi": {}
        })

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "Atria",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


def run_stage_3():
    jobs = [
        # --- UPGRADE 7 EXISTING MEDSENSE PACKS WITH OFFICIAL PEMBAHASAN.PDF ---
        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO AIPKI-2 Medsense Pembahasan.pdf",
         "medsense-to-aipki-2-feb-2025", "TO AIPKI 2 Medsense (Februari 2025) + Pembahasan",
         "Try Out AIPKI 2 Medsense Batch I Februari 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_2_feb_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO AIPKI 1 Medsense Pembahasan.pdf",
         "medsense-to-aipki-1-mei-2025", "TO AIPKI 1 Medsense (Mei 2025) + Pembahasan",
         "Try Out AIPKI 1 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_1_mei_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO AIPKI 2 Medsense Pembahasan.pdf",
         "medsense-to-aipki-2-mei-2025", "TO AIPKI 2 Medsense (Mei 2025) + Pembahasan",
         "Try Out AIPKI 2 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_2_mei_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO AIPKI 3 Medsense Pembahasan.pdf",
         "medsense-to-aipki-3-mei-2025", "TO AIPKI 3 Medsense (Mei 2025) + Pembahasan",
         "Try Out AIPKI 3 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_3_mei_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Medsense AIPKI 2 Pembahasan.pdf",
         "medsense-to-aipki-2-agu-2025", "TO AIPKI 2 Medsense (Agustus 2025) + Pembahasan",
         "Try Out AIPKI 2 Medsense Batch III Agustus 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_2_agu_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Medsense UKMPPD 2 Pembahasan.pdf",
         "medsense-to-ukmppd-2-agu-2025", "TO UKMPPD 2 Medsense (Agustus 2025) + Pembahasan",
         "Try Out UKMPPD 2 Medsense Batch III Agustus 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_2_agu_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2026 Batch I TO & Kunci Februari\[Medsense] TO AIPKI-2 Pembahasan.pdf",
         "medsense-to-aipki-2-feb-2026", "TO AIPKI 2 Medsense (Februari 2026) + Pembahasan",
         "Try Out AIPKI 2 Medsense Batch I Februari 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_2_feb_2026.json"),

        # --- 5 NEW MEDSENSE 2025-2026 FULL PEMBAHASAN PACKS ---
        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2026 Batch I TO & Kunci Februari\[Medsense] TO AIPKI-1 Pembahasan.pdf",
         "medsense-to-aipki-1-feb-2026", "TO AIPKI 1 Medsense (Februari 2026) + Pembahasan",
         "Try Out AIPKI 1 Medsense Batch I Februari 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_1_feb_2026.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2026 Batch I TO & Kunci Februari\[Medsense] TO AIPKI-3 Pembahasan.pdf",
         "medsense-to-aipki-3-feb-2026", "TO AIPKI 3 Medsense (Februari 2026) + Pembahasan",
         "Try Out AIPKI 3 Medsense Batch I Februari 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_aipki_3_feb_2026.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2026 Batch I TO & Kunci Februari\[Medsense] TO UKMPPD-1 Pembahasan.pdf",
         "medsense-to-ukmppd-1-feb-2026", "TO UKMPPD 1 Medsense (Februari 2026) + Pembahasan",
         "Try Out UKMPPD 1 Medsense Batch I Februari 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_1_feb_2026.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2026 Batch I TO & Kunci Februari\[Medsense] TO UKMPPD-2 Pembahasan.pdf",
         "medsense-to-ukmppd-2-feb-2026", "TO UKMPPD 2 Medsense (Februari 2026) + Pembahasan",
         "Try Out UKMPPD 2 Medsense Batch I Februari 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_2_feb_2026.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch III TO & Kunci Agustus\TO Medsense UKMPPD 1 Pembahasan.pdf",
         "medsense-to-ukmppd-1-agu-2025", "TO UKMPPD 1 Medsense (Agustus 2025) + Pembahasan",
         "Try Out UKMPPD 1 Medsense Batch III Agustus 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_1_agu_2025.json"),

        # --- 4 NEW ATRIA DRILLING CLASS PACKS ---
        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO1_unlocked.pdf",
         "atria-drilling-to-1", "Drilling Class TO 1 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 1 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_1.json"),

        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO3_unlocked.pdf",
         "atria-drilling-to-3", "Drilling Class TO 3 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 3 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_3.json"),

        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO5_unlocked.pdf",
         "atria-drilling-to-5", "Drilling Class TO 5 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 5 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_5.json"),

        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO6_unlocked.pdf",
         "atria-drilling-to-6", "Drilling Class TO 6 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 6 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_6.json"),
    ]

    os.makedirs(PACKS_DIR, exist_ok=True)
    print("=" * 76)
    print("  STAGE 3: UPGRADE 7 MEDSENSE + 5 NEW MEDSENSE + 4 NEW ATRIA DRILLING")
    print("=" * 76)

    for parser_type, rel_pdf, pid, judul, desc, out_name in jobs:
        pdf_path = os.path.join(REPO_DIR, rel_pdf)
        out_path = os.path.join(PACKS_DIR, out_name)
        if not os.path.exists(pdf_path):
            print(f"[!] SKIP (not found): {rel_pdf}")
            continue

        try:
            if parser_type == "medsense_pemb":
                pack = parse_medsense_pembahasan(pdf_path, pid, judul, desc, existing_json_path=out_path if os.path.exists(out_path) else None)
            elif parser_type == "atria":
                pack = parse_atria_drilling(pdf_path, pid, judul, desc)
            else:
                continue
        except Exception as e:
            print(f"[!] ERR {judul}: {e}")
            continue

        soal = pack["soal"]
        if len(soal) < 10:
            print(f"[!] SKIP (<10 soal valid): {judul} (hanya {len(soal)} soal)")
            continue

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(pack, f, indent=2, ensure_ascii=False)

        key_dist = dict(sorted(Counter(q["kunci_jawaban"] for q in soal).items()))
        full_pemb = sum(1 for q in soal if len(q.get("pembahasan_umum", "")) > 120 and not q.get("pembahasan_umum", "").startswith("Kunci jawaban resmi"))
        full_alasan = sum(1 for q in soal if len(q.get("alasan_opsi", {})) >= 5)
        print(f"[✓] {judul}")
        print(f"    -> {out_name} | Total: {len(soal)} | Pemb: {full_pemb} | Alasan5: {full_alasan} | Kunci: {key_dist}")


def run_stage_4():
    jobs = [
        # --- 4 MEDSENSE TO UKMPPD PEMBAHASAN (2024-2025) ---
        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch I TO & Kunci Februari\TO UKMPPD 1 Medsense Pembahasan.pdf",
         "medsense-to-ukmppd-1-feb-2025", "TO UKMPPD 1 Medsense (Februari 2025) + Pembahasan",
         "Try Out UKMPPD 1 Medsense Batch I Februari 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_1_feb_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2025 Batch II TO & Kunci Mei\TO Medsense UKMPPD 1 Pembahasan.pdf",
         "medsense-to-ukmppd-1-mei-2025", "TO UKMPPD 1 Medsense (Mei 2025) + Pembahasan",
         "Try Out UKMPPD 1 Medsense Batch II Mei 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_1_mei_2025.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2024 Batch IV TO & Kunci November\TO Medsense UKMPPD 1 Pembahasan.pdf",
         "medsense-to-ukmppd-1-nov-2024", "TO UKMPPD 1 Medsense (November 2024) + Pembahasan",
         "Try Out UKMPPD 1 Medsense Batch IV November 2024 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_1_nov_2024.json"),

        ("medsense_pemb", r"Kumpulan TO & Kunci ⭐\2024 Batch IV TO & Kunci November\TO Medsense UKMPPD 2 Pembahasan.pdf",
         "medsense-to-ukmppd-2-nov-2024", "TO UKMPPD 2 Medsense (November 2024) + Pembahasan",
         "Try Out UKMPPD 2 Medsense Batch IV November 2024 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_ukmppd_2_nov_2024.json"),

        # --- 5 MEDSENSE PREDIKSI AKTAPRO NOVEMBER 2026 ---
        ("medsense_pemb", r"Kelas Prediksi ⭐\Prediksi 2026 Batch IV November\Medsense Prediksi AKTAPRO November 2026\[Pembahasan] Interna 1.pdf",
         "medsense-aktapro-interna-1-nov-2026", "Prediksi AKTAPRO Interna 1 — Medsense (Nov 2026)",
         "Paket Prediksi AKTAPRO Interna 1 Medsense Batch IV November 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_aktapro_interna_1_nov_2026.json"),

        ("medsense_pemb", r"Kelas Prediksi ⭐\Prediksi 2026 Batch IV November\Medsense Prediksi AKTAPRO November 2026\[Pembahasan] Interna 2.pdf",
         "medsense-aktapro-interna-2-nov-2026", "Prediksi AKTAPRO Interna 2 — Medsense (Nov 2026)",
         "Paket Prediksi AKTAPRO Interna 2 Medsense Batch IV November 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_aktapro_interna_2_nov_2026.json"),

        ("medsense_pemb", r"Kelas Prediksi ⭐\Prediksi 2026 Batch IV November\Medsense Prediksi AKTAPRO November 2026\[Pembahasan] Kardio Pulmo.pdf",
         "medsense-aktapro-kardio-pulmo-nov-2026", "Prediksi AKTAPRO Kardio & Pulmo — Medsense (Nov 2026)",
         "Paket Prediksi AKTAPRO Kardio & Pulmo Medsense Batch IV November 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_aktapro_kardio_pulmo_nov_2026.json"),

        ("medsense_pemb", r"Kelas Prediksi ⭐\Prediksi 2026 Batch IV November\Medsense Prediksi AKTAPRO November 2026\[Pembahasan] Non Sistem.pdf",
         "medsense-aktapro-non-sistem-nov-2026", "Prediksi AKTAPRO Non-Sistem — Medsense (Nov 2026)",
         "Paket Prediksi AKTAPRO Non-Sistem Medsense Batch IV November 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_aktapro_non_sistem_nov_2026.json"),

        ("medsense_pemb", r"Kelas Prediksi ⭐\Prediksi 2026 Batch IV November\Medsense Prediksi AKTAPRO November 2026\[Pembahasan] Pediatri.pdf",
         "medsense-aktapro-pediatri-nov-2026", "Prediksi AKTAPRO Pediatri — Medsense (Nov 2026)",
         "Paket Prediksi AKTAPRO Pediatri Medsense Batch IV November 2026 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_aktapro_pediatri_nov_2026.json"),

        # --- 3 REMAINING ATRIA DRILLING CLASS PACKS ---
        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO2_unlocked.pdf",
         "atria-drilling-to-2", "Drilling Class TO 2 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 2 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_2.json"),

        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO8_unlocked.pdf",
         "atria-drilling-to-8", "Drilling Class TO 8 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 8 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_8.json"),

        ("atria", r"Atria\2022 Batch November Drilling Class\[Batch IV 2022] Pembahasan DC TO10_unlocked.pdf",
         "atria-drilling-to-10", "Drilling Class TO 10 — Atria (Batch IV)",
         "Paket Drilling Class Try Out 10 Atria lengkap dengan kunci jawaban dan pembahasan klinis.",
         "atria_drilling_to_10.json"),
    ]

    os.makedirs(PACKS_DIR, exist_ok=True)
    print("=" * 76)
    print("  STAGE 4: 4 MEDSENSE TO + 5 MEDSENSE AKTAPRO NOV 2026 + 3 ATRIA DRILLING")
    print("=" * 76)

    for parser_type, rel_pdf, pid, judul, desc, out_name in jobs:
        pdf_path = os.path.join(REPO_DIR, rel_pdf)
        out_path = os.path.join(PACKS_DIR, out_name)
        if not os.path.exists(pdf_path):
            print(f"[!] SKIP (not found): {rel_pdf}")
            continue

        try:
            if parser_type == "medsense_pemb":
                pack = parse_medsense_pembahasan(pdf_path, pid, judul, desc, existing_json_path=out_path if os.path.exists(out_path) else None)
            elif parser_type == "atria":
                pack = parse_atria_drilling(pdf_path, pid, judul, desc)
            else:
                continue
        except Exception as e:
            print(f"[!] ERR {judul}: {e}")
            continue

        soal = pack["soal"]
        if len(soal) < 10:
            print(f"[!] SKIP (<10 soal valid): {judul} (hanya {len(soal)} soal)")
            continue

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(pack, f, indent=2, ensure_ascii=False)

        key_dist = dict(sorted(Counter(q["kunci_jawaban"] for q in soal).items()))
        full_pemb = sum(1 for q in soal if len(q.get("pembahasan_umum", "")) > 100 and not q.get("pembahasan_umum", "").startswith("Kunci jawaban resmi"))
        full_alasan = sum(1 for q in soal if len(q.get("alasan_opsi", {})) >= 5)
        print(f"[✓] {judul}")
        print(f"    -> {out_name} | Total: {len(soal)} | Pemb: {full_pemb} | Alasan5: {full_alasan} | Kunci: {key_dist}")


# =============================================================================
# 8. BOOSTMED TO PARSER (TO TRIAL, TO PREMIUM 1 & 2)
# =============================================================================
def parse_boostmed_to(pdf_path, pack_id, judul, deskripsi):
    reader = PdfReader(pdf_path)
    soal_list = []
    current_q = None

    for page in reader.pages:
        raw = (page.extract_text() or "").strip()
        if not raw:
            continue
        # Normalize Wingdings arrow extracted as 'à'
        raw_norm = re.sub(r"\s+à\s+", " → ", raw)
        lines = [ln.strip() for ln in raw_norm.split("\n") if ln.strip()]
        if not lines:
            continue
        upper_raw = raw_norm.upper()

        # Check if this is a question slide (>= 4 options a.-e./A.-E. and NOT KATA KUNCI / JAWABAN / PILIHAN LAIN)
        opt_hits = sum(1 for ln in lines if re.match(r"^[a-eA-E]\.\s+", ln))
        is_meta_slide = ("KATA KUNCI" in upper_raw) or ("JAWABAN" in upper_raw) or ("PILIHAN LAIN" in upper_raw)

        if opt_hits >= 4 and not is_meta_slide:
            # Extract trailing question number if present
            num = len(soal_list) + 1
            body_lines = list(lines)
            if body_lines and re.fullmatch(r"\d{1,3}", body_lines[-1]):
                cand_num = int(body_lines[-1])
                if 1 <= cand_num <= 250:
                    num = cand_num
                    body_lines = body_lines[:-1]

            vignette_parts = []
            opsi = {}
            cur_opt = None
            for ln in body_lines:
                m_opt = re.match(r"^([a-eA-E])\.\s*(.*)$", ln)
                if m_opt:
                    cur_opt = m_opt.group(1).upper()
                    opsi[cur_opt] = m_opt.group(2).strip()
                elif cur_opt is not None:
                    opsi[cur_opt] = (opsi[cur_opt] + " " + ln).strip()
                else:
                    vignette_parts.append(ln)

            pertanyaan = clean_ws(" ".join(vignette_parts))
            if len(opsi) >= 4 and len(pertanyaan) > 20:
                current_q = {
                    "nomor": num,
                    "bidang": infer_bidang(pertanyaan + " " + " ".join(opsi.values())),
                    "pertanyaan": pertanyaan,
                    "gambar_soal": None,
                    "opsi": {k: opsi.get(k, "-") for k in ["A", "B", "C", "D", "E"]},
                    "kunci_jawaban": "A",
                    "pembahasan_umum": "",
                    "gambar_pembahasan": None,
                    "alasan_opsi": {}
                }
                soal_list.append(current_q)
            continue

        if current_q is None:
            continue

        # Answer slide (KATA KUNCI / JAWABAN)
        if "JAWABAN" in upper_raw or "KATA KUNCI" in upper_raw:
            m_ans = re.search(r"JAWABAN\s*\n\s*([A-Ea-e])\.\s*(.*)", raw_norm, re.IGNORECASE)
            if m_ans:
                current_q["kunci_jawaban"] = m_ans.group(1).upper()
            # Extract key points before KATA KUNCI
            before_kk = re.split(r"KATA KUNCI", raw_norm, flags=re.IGNORECASE)[0].strip()
            before_kk = re.sub(r"\n\d{1,3}\s*$", "", before_kk).strip()
            if len(before_kk) > 25:
                snippet = "Kata Kunci:\n" + clean_ws(before_kk)
                if not current_q["pembahasan_umum"]:
                    current_q["pembahasan_umum"] = snippet
            continue

        # PILIHAN LAIN slide
        if "PILIHAN LAIN" in upper_raw:
            if "penjelasan pilihan lain di slide pembahasan" in raw_norm.lower():
                continue
            body = [ln for ln in lines if ln.upper() != "PILIHAN LAIN" and not re.fullmatch(r"\d{1,3}", ln)]
            opt_map = {}
            cur_opt = None
            for ln in body:
                m_opt = re.match(r"^([a-eA-E])\.\s*(.*)$", ln)
                if m_opt:
                    cur_opt = m_opt.group(1).upper()
                    opt_map[cur_opt] = m_opt.group(2).strip()
                elif cur_opt is not None:
                    opt_map[cur_opt] = (opt_map[cur_opt] + " " + ln).strip()
            has_any_reason = False
            for k, val in opt_map.items():
                if "→" in val or "->" in val:
                    sep = "→" if "→" in val else "->"
                    _, reason = val.split(sep, 1)
                    if len(reason.strip()) > 5:
                        current_q["alasan_opsi"][k] = f"SALAH. {reason.strip()}"
                        has_any_reason = True
            if has_any_reason:
                kunci = current_q["kunci_jawaban"]
                current_q["alasan_opsi"][kunci] = f"BENAR. {current_q['opsi'].get(kunci, '')} merupakan jawaban yang paling tepat."
            continue

        # Theory slide
        if len(raw_norm) > 40 and len(current_q["pembahasan_umum"]) < 1400:
            cleaned = clean_ws(raw_norm)
            if current_q["pertanyaan"] and cleaned[:50] == current_q["pertanyaan"][:50]:
                continue
            if current_q["pembahasan_umum"]:
                combined = current_q["pembahasan_umum"] + "\n\n" + cleaned
            else:
                combined = cleaned
            if len(combined) > 1400:
                combined = combined[:1397].rsplit(" ", 1)[0] + "..."
            current_q["pembahasan_umum"] = combined

    # Ensure fallback pembahasan_umum if empty
    for q in soal_list:
        if not q["pembahasan_umum"]:
            k = q["kunci_jawaban"]
            q["pembahasan_umum"] = f"Kunci jawaban resmi BoostMED: {k}. ({q['opsi'].get(k, '')})"

    return {
        "pack_info": {
            "id": pack_id,
            "judul": judul,
            "sumber": "BoostMED",
            "tipe": "CBT",
            "durasi_per_soal_detik": 60,
            "deskripsi": deskripsi
        },
        "soal": soal_list
    }


def run_stage_5():
    jobs = [
        ("boostmed", r"BoostMED\TO TRIAL.pdf",
         "boostmed-to-trial", "Try Out Trial UKMPPD — BoostMED",
         "Paket Try Out Trial UKMPPD BoostMED lengkap dengan kunci jawaban, alasan opsi, dan pembahasan klinis.",
         "boostmed_to_trial.json"),

        ("boostmed", r"BoostMED\TO PREMIUM 1.pdf",
         "boostmed-to-premium-1", "Try Out Premium 1 UKMPPD — BoostMED",
         "Paket Try Out Premium 1 UKMPPD BoostMED lengkap dengan kunci jawaban, alasan opsi, dan pembahasan klinis.",
         "boostmed_to_premium_1.json"),

        ("boostmed", r"BoostMED\TO PREMIUM 2.pdf",
         "boostmed-to-premium-2", "Try Out Premium 2 UKMPPD — BoostMED",
         "Paket Try Out Premium 2 UKMPPD BoostMED lengkap dengan kunci jawaban, alasan opsi, dan pembahasan klinis.",
         "boostmed_to_premium_2.json"),

        ("medsense_pemb", r"Kelas Prediksi ⭐\Prediksi 2025 Batch III Agustus\Medsense Prediksi AIPKI Agustus 2025\[Materi] Try Out Prediksi AIPKI - Batch Agustus 2025.pdf",
         "medsense-to-prediksi-aipki-agu-2025", "TO Prediksi AIPKI Medsense (Agustus 2025) + Pembahasan",
         "Try Out Prediksi AIPKI Medsense Batch III Agustus 2025 lengkap dengan kunci jawaban, alasan opsi, dan pembahasan resmi.",
         "medsense_to_prediksi_aipki_agu_2025.json"),
    ]

    os.makedirs(PACKS_DIR, exist_ok=True)
    print("=" * 76)
    print("  STAGE 5: BOOSTMED (3 PAKET) + MEDSENSE PREDIKSI AIPKI AGU 2025")
    print("=" * 76)

    for parser_type, rel_pdf, pid, judul, desc, out_name in jobs:
        pdf_path = os.path.join(REPO_DIR, rel_pdf)
        out_path = os.path.join(PACKS_DIR, out_name)
        if not os.path.exists(pdf_path):
            print(f"[!] SKIP (not found): {rel_pdf}")
            continue

        try:
            if parser_type == "boostmed":
                pack = parse_boostmed_to(pdf_path, pid, judul, desc)
            elif parser_type == "medsense_pemb":
                pack = parse_medsense_pembahasan(pdf_path, pid, judul, desc, existing_json_path=out_path if os.path.exists(out_path) else None)
            else:
                continue
        except Exception as e:
            print(f"[!] ERR {judul}: {e}")
            continue

        soal = pack["soal"]
        if len(soal) < 10:
            print(f"[!] SKIP (<10 soal valid): {judul} (hanya {len(soal)} soal)")
            continue

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(pack, f, indent=2, ensure_ascii=False)

        key_dist = dict(sorted(Counter(q["kunci_jawaban"] for q in soal).items()))
        full_pemb = sum(1 for q in soal if len(q.get("pembahasan_umum", "")) > 100 and not q.get("pembahasan_umum", "").startswith("Kunci jawaban resmi"))
        full_alasan = sum(1 for q in soal if len(q.get("alasan_opsi", {})) >= 5)
        print(f"[✓] {judul}")
        print(f"    -> {out_name} | Total: {len(soal)} | Pemb: {full_pemb} | Alasan5: {full_alasan} | Kunci: {key_dist}")


if __name__ == "__main__":
    import sys
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    if arg == "stage2":
        run_stage_2()
    elif arg == "stage3":
        run_stage_3()
    elif arg == "stage4":
        run_stage_4()
    elif arg == "stage5":
        run_stage_5()
    else:
        run_stage_1()
