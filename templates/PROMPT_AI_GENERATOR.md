# Spesifikasi Format Paket Soal & Panduan Prompt Ekstraksi AI

Dokumen ini memuat spesifikasi teknis format data paket soal UKMPPD serta instruksi prompt terstruktur untuk mengekstrak naskah soal berbasis PDF atau dokumen teks menjadi format JSON standar aplikasi CBT UKMPPD.

---

## 1. Prompt Utama Ekstraksi Naskah Soal ke JSON

Gunakan template prompt berikut untuk memproses naskah soal:

```text
Bertindaklah sebagai parser naskah soal ujian UKMPPD dan spesialis kedokteran klinis.

TUGAS:
Ekstrak dan konversikan naskah/dokumen soal terlampir menjadi format JSON terstruktur standar UKMPPD.

PETUNJUK TEKNIS:
1. Rentang Nomor Soal:
   - Konversikan butir soal nomor [SEBUTKAN RANGE, CONTOH: 1 SAMPAI 20] secara lengkap tanpa pengurangan data.

2. Identitas Paket:
   - Tetapkan judul paket berdasarkan judul naskah asli (Contoh: "Try Out CBT AIPKI Batch 4").
   - Tipe paket: "CBT" atau "Stase".

3. Taksonomi Bidang Klinis SKDI:
   Klasifikasikan setiap butir soal ke salah satu bidang spesifik:
   Neurologi & Psikiatri, Kardiologi & Vaskular, Pulmonologi & Respirasi, Gastroenterohepatologi, Nefrologi & Urologi, Endokrinologi & Metabolik, Infeksi Tropis & Imunologi, Hematologi & Onkologi, Bedah Umum & Traumatologi, Bedah Saraf & Ortopedi, Obstetri & Ginekologi (Obgyn), Kesehatan Anak (Pediatri), Dermatovenerologi, THT-KL & Mata, Forensik & IKM.

4. Penanganan Ilustrasi & Gambar:
   - Jika butir soal memuat foto klinis, EKG, atau radiologi:
     a. Tetapkan "gambar_soal": "data/images/soal_[NOMOR].jpg"
     b. Sertakan ringkasan temuan visual pada awal teks pertanyaan, contoh: "[Gambar: Foto thorax proyeksi PA menunjukkan infiltrat pada apeks kanan]..."
   - Jika tidak memiliki gambar: "gambar_soal": null

5. Struktur Skema JSON:
{
  "pack_info": {
    "id": "nama-id-paket",
    "judul": "[Judul Dokumen / Paket Ujian]",
    "tipe": "CBT",
    "durasi_per_soal_detik": 60,
    "deskripsi": "Paket latihan soal UKMPPD"
  },
  "soal": [
    {
      "nomor": 1,
      "bidang": "[Nama Bidang SKDI]",
      "pertanyaan": "Vignette klinis lengkap...",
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
        "A": "BENAR. Penjelasan opsi A...",
        "B": "SALAH. Penjelasan opsi B...",
        "C": "SALAH. Penjelasan opsi C...",
        "D": "SALAH. Penjelasan opsi D...",
        "E": "SALAH. Penjelasan opsi E..."
      }
    }
  ]
}
```

---

## 2. Prompt Sekuensial (Ekstraksi Nomor Lanjutan)

Untuk naskah soal bervolume besar, gunakan prompt lanjutan ini untuk melanjutkan konversi butir berikutnya:

```text
Lanjutkan konversi untuk butir soal nomor [SEBUTKAN RANGE, CONTOH: 21 SAMPAI 40] dari naskah sebelumnya.
Gunakan struktur JSON yang sama persis dan pertahankan penomoran berurutan.
```

---

## 3. Penggabungan Berkas JSON

Apabila konversi dilakukan dalam beberapa berkas terpisah (misal nomor 1–20 dan 21–40), berkas-berkas tersebut dapat disatukan secara otomatis melalui fitur **"Gabung Paket (Merge)"** pada menu utama aplikasi.
