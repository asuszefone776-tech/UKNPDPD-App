# CBT UKMPPD Simulator & Bank Soal Modular

Aplikasi web simulasi Computer-Based Test (CBT) UKMPPD untuk latihan try out ujian profesi dokter secara mandiri dengan alokasi standar 1 menit per soal, evaluasi otomatis, pembahasan klinis lengkap, dan sistem bank soal modular yang sangat mudah di-update via AI maupun file spreadsheet (Excel / CSV).

---

## 🚀 Cara Menjalankan Aplikasi

### Cara 1: Menggunakan Server Otomatis (Direkomendasikan)
Cukup **klik ganda (double click)** file:
```
start_app.bat
```
Server lokal Python akan otomatis berjalan, memindai paket soal di folder `data/packs/`, dan langsung membuka aplikasi di browser default Anda (`http://localhost:8080/index.html`).

### Cara 2: Langsung Buka File HTML (Tanpa Server / Offline)
Anda juga dapat langsung membuka file:
```
index.html
```
secara langsung dengan browser Google Chrome, Edge, atau Firefox. Aplikasi dilengkapi dengan offline bundler sehingga tetap dapat berjalan lancar tanpa server.

---

## 📁 Struktur Folder Project

```text
UKMPPD App/
├── index.html                   # Halaman antarmuka utama CBT UKMPPD
├── app.js                       # Logika pengerjaan, timer, skor, navigasi & import
├── style.css                    # Styling visual, scrollbar custom, print mode
├── start_app.bat                # Launcher klik ganda untuk Windows
├── start_app.py                 # Server lokal ringan dengan endpoint deteksi live
├── README.md                    # Dokumentasi lengkap panduan aplikasi
│
├── data/
│   ├── index.json               # Daftar metadata paket soal
│   ├── packs_bundle.js          # Bundle paket soal untuk mode offline
│   ├── packs/                   # FOLDER UTAMA TEMPAT MENAMBAH SOAL BARU (.json)
│   │   ├── simulasi_nasional_batch1.json
│   │   ├── tryout_komprehensif_pediatri_interna.json
│   │   ├── stase_neuro_bedahsaraf.json
│   │   └── template_soal.json
│   └── images/                  # Tempat menyimpan gambar soal & gambar pembahasan
│       ├── ct_scan_edh.svg
│       ├── pleksus_brakialis.svg
│       └── ekg_stemi_inferior.svg
│
├── templates/
│   ├── TEMPLATE_SOAL_AI.json    # Template baku JSON untuk di-copy ke AI
│   ├── TEMPLATE_SOAL_EXCEL.csv  # Template format tabel Excel / CSV
│   └── PROMPT_AI_GENERATOR.md   # Panduan prompt siap pakai untuk AI
│
└── tools/
    ├── update_packs.py          # Script otomatis memindai folder data/packs/
    ├── update_packs.bat         # Launcher klik ganda pembaruan index
    └── excel_to_json.py         # Skrip konversi file spreadsheet ke JSON
```

---

## 💡 Cara Menambah / Meng-update Paket Soal

Ada **3 cara mudah** untuk menambah paket soal:

### 1. Menaruh File JSON Langsung ke Folder `data/packs/` (Paling Praktis)
1. Buat atau generate file JSON (misal: `tryout_150soal_batch1.json`).
2. Masukkan ke dalam folder `data/packs/`.
3. Buka aplikasi via `start_app.bat` (atau refresh halaman). Paket soal baru akan **langsung muncul secara otomatis** di dashboard!
4. *(Opsional)* Jika menggunakan mode `file:///index.html` langsung, klik dua kali `tools/update_packs.bat` untuk memperbarui bundle offline.

### 2. Impor Langsung Lewat Antarmuka Web (Drag & Drop)
1. Buka aplikasi web.
2. Klik tombol **`+ Muat Pack Soal (.json / .xlsx / .csv)`** di pojok kanan atas, atau seret (drag & drop) file JSON / Excel langsung ke halaman browser.
3. Paket soal akan langsung dimuat dan tersimpan di penyimpanan browser Anda.

### 3. Menggunakan File Excel (.xlsx / .csv)
1. Buka template di `templates/TEMPLATE_SOAL_EXCEL.csv` menggunakan Microsoft Excel atau Google Sheets.
2. Isi kolom pertanyaan, pilihan A–E, kunci jawaban, dan pembahasan.
3. Simpan dan unggah langsung melalui tombol **`+ Muat Pack Soal`** di web, atau jalankan konversi:
   ```bash
   python tools/excel_to_json.py file_anda.csv
   ```

---

## 🤖 Cara Menghasilkan Soal UKMPPD Menggunakan AI (Gemini / ChatGPT / Claude)

Buka ChatGPT, Google Gemini, atau Claude, lalu salin prompt berikut:

```text
Bertindaklah sebagai pembuat soal ujian UKMPPD dan spesialis kedokteran klinis.
Buatkan saya [JUMLAH SOAL, misal: 10 atau 150] soal latihan UKMPPD berbasis kasus klinis (vignette) lengkap dengan pembahasan klinis mendalam dan alasan rinci untuk SETIAP opsi pilihan jawaban A sampai E.

Keluarkan HANYA format JSON valid persis seperti berikut:
{
  "pack_info": {
    "id": "pack-ai-batch-1",
    "judul": "Simulasi UKMPPD 150 Soal",
    "tipe": "CBT",
    "durasi_per_soal_detik": 60,
    "deskripsi": "Paket latihan soal UKMPPD komprehensif"
  },
  "soal": [
    {
      "nomor": 1,
      "bidang": "Kardiologi",
      "pertanyaan": "Seorang laki-laki usia 58 tahun datang dengan keluhan nyeri dada...",
      "gambar_soal": null,
      "opsi": {
        "A": "Pilihan A",
        "B": "Pilihan B",
        "C": "Pilihan C",
        "D": "Pilihan D",
        "E": "Pilihan E"
      },
      "kunci_jawaban": "A",
      "pembahasan_umum": "Pembahasan patofisiologi dan tatalaksana lini 1...",
      "gambar_pembahasan": null,
      "alasan_opsi": {
        "A": "BENAR. Penjelasan...",
        "B": "SALAH. Penjelasan...",
        "C": "SALAH. Penjelasan...",
        "D": "SALAH. Penjelasan...",
        "E": "SALAH. Penjelasan..."
      }
    }
  ]
}
```

Simpan hasil JSON yang diberikan AI ke dalam folder `data/packs/` dengan ekstensi `.json`.

---

## 🖼️ Penggunaan Gambar pada Soal & Pembahasan

Aplikasi mendukung gambar pada soal (`gambar_soal`) maupun pada pembahasan (`gambar_pembahasan`).
Anda dapat menggunakan:
1. **File lokal**: Simpan gambar (JPG, PNG, SVG) di folder `data/images/` lalu masukkan path `"gambar_soal": "data/images/nama_gambar.jpg"`.
2. **URL Web**: Masukkan tautan web `"gambar_soal": "https://example.com/foto.jpg"`.
3. **Data URI (Base64 / SVG)**: `"gambar_soal": "data:image/svg+xml,... "`

Pada tampilan pengerjaan maupun pembahasan, **klik pada gambar** untuk memperbesar gambar (modal zoom).

---

## ⌨️ Pintasan Keyboard (Shortcuts) Selama Ujian

Untuk mempercepat latihan dan menyamai kondisi ujian nyata:
- `A`, `B`, `C`, `D`, `E` : Memilih opsi jawaban
- `F` : Menandai ragu-ragu (Flag)
- `ArrowRight` atau `N` : Soal berikutnya
- `ArrowLeft` atau `P` : Soal sebelumnya
- `Nilai Normal` : Membuka tabel rujukan nilai laboratorium standar UKMPPD

---

## 📊 Fitur Evaluasi & Pembahasan

Setelah waktu habis atau setelah menekan tombol **Selesai**:
1. **Skor Akhir & Status Kelulusan**: Menghitung persentase nilai akhir dengan acuan batas kelulusan nasional (Passing Grade ≥ 66.00%).
2. **Statistik Lengkap**: Jumlah jawaban benar, salah, kosong, serta waktu pengerjaan.
3. **Analisis Bidang / Stase**: Diagram kemampuan per sistem organ (Neurologi, Kardiologi, Bedah, IPD, Obgyn, dll).
4. **Pembahasan Interaktif**: Klik tiap opsi A–E untuk membaca alasan mengapa opsi tersebut salah atau benar.
5. **Cetak PDF**: Tombol sekali klik untuk mencetak lembar pembahasan ke format PDF atau kertas fisik tanpa elemen antarmuka yang mengganggu.
