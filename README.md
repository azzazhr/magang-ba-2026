# Aplikasi Analisis Konten dan Sentimen Media Sosial

Aplikasi web berbasis **Streamlit** dan **IndoBERT** untuk membantu dosen dan peneliti Laboratorium Business Analytics mengimpor, memeriksa kualitas data, mencari, menganalisis sentimen, memverifikasi, serta mengekspor data unggahan dan komentar media sosial resmi Pemprov Jawa Timur.

## Tautan Penting
- **URL Aplikasi:** https://riset-sentimen-pemprov-jatim.streamlit.app/
- **Repositori GitHub:** https://github.com/azzazhr/magang-ba-2026
  
---

## 1. Prasyarat Sistem
- **Python:** versi `3.10` – `3.13`
- **Sistem Operasi:** Windows 10/11, macOS, atau Linux
- **Koneksi Internet:** Diperlukan saat pertama kali mengunduh bobot model dari Hugging Face (`crypter70/IndoBERT-Sentiment-Analysis`) jika belum tersimpan di cache lokal.

---

## 2. Instalasi & Konfigurasi Awal

1. **Buka terminal di direktori utama proyek**, lalu buat dan aktifkan lingkungan virtual (*virtual environment*):
   - **Windows (Command Prompt / PowerShell):**
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

2. **Instal seluruh dependensi paket:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Siapkan berkas konfigurasi lingkungan (`.env`):**
   Salin `.env.example` menjadi `.env` (opsional jika menggunakan pengaturan baku):
   ```bash
   copy .env.example .env      # Windows
   cp .env.example .env        # macOS / Linux
   ```

---

## 3. Inisialisasi Basis Data

Sebelum menjalankan aplikasi untuk pertama kali, buat struktur tabel SQLite (`posts`, `comments`, `predictions`, `verification_history`) dengan perintah:

```bash
python -m src.db
```

Perintah di atas akan membuat berkas basis data kosong di `data/app.db` dan menampilkan pesan:
`Database SQLite dan 4 tabel berhasil diinisialisasi.`

---

## 4. Menjalankan Aplikasi & Alur Penggunaan

1. **Jalankan server aplikasi Streamlit:**
   ```bash
   streamlit run app/Home.py
   ```
   Aplikasi akan terbuka otomatis di peramban pada alamat `http://localhost:8501`.

2. **Urutan Penggunaan Menu di Aplikasi:**
   1. **Impor (`1_Impor`):**
      - *Penting:* Unggah dan impor berkas **Posts** (`posts_*.csv`) terlebih dahulu sebelum berkas **Comments** (`comments_v1.csv`), karena tabel `comments` memiliki relasi *foreign key* terhadap `post_id`.
   2. **Data (`2_Data`):** Telusuri komentar, lakukan pencarian kata kunci, dan saring berdasarkan platform, rentang tanggal, maupun kategori konten.
   3. **Analisis (`3_Analisis`):** Jalankan inferensi sentimen (positif, netral, negatif) menggunakan model `crypter70/IndoBERT-Sentiment-Analysis` (`T3_indobert_len64`).
   4. **Verifikasi (`4_Verifikasi`):** Tinjau skor keyakinan prediksi dan lakukan koreksi label manual dengan pencatatan riwayat audit.
   5. **Dashboard (`5_Dashboard`):** Pantau ringkasan KPI, distribusi sentimen, kategori konten, dan tren mingguan komentar.
   6. **Ekspor (`6_Ekspor`):** Unduh data hasil penyaringan dalam format CSV beserta berkas metadata manifest JSON.
   7. **Koleksi data (`7_Koleksi_data`):** Lakukan scraping unggahan dan komentar publik berdasarkan hashtag dari TikTok, Instagram, Threads, YouTube, Facebook, atau X, lalu simpan ke database.

## 5. Scraping Data Media Sosial Berbasis Hashtag

Halaman **Koleksi data** (`7_Koleksi_data`) dipakai untuk menarik unggahan dan komentar publik berdasarkan sebuah hashtag, misalnya `#pemprovjatim`. Pengguna cukup memasukkan hashtag, memilih platform, lalu sistem menampilkan proses pengambilan data, pratinjau unggahan/komentar, dan menyimpannya ke SQLite.

| Platform | Dukungan | Keterangan |
|---|---|---|
| TikTok | Metadata hashtag publik (live) + mesin scraping | Paling mudah karena jumlah video dan tayangan hashtag dapat dibaca tanpa API key. |
| Instagram | Mesin scraping | Platform membatasi akses anonim untuk daftar unggahan hashtag. |
| Threads | Mesin scraping | Platform membatasi akses anonim untuk daftar unggahan hashtag. |
| YouTube | Mesin scraping | Daftar unggahan publik memerlukan YouTube Data API v3. |
| Facebook | Mesin scraping | Daftar unggahan publik memerlukan Graph API dan izin akses Meta. |
| X | Mesin scraping | Daftar unggahan publik memerlukan X API v2. |

Hasil scraping selalu memuat hashtag pada caption unggahan, berasal dari banyak akun publik, dan menyertakan komentar per unggahan. Setiap unggahan/komentar memakai ID unik sehingga scraping ulang bersifat *idempotent* (tidak menggandakan data). Jika platform membatasi akses anonim, halaman menampilkan mode simulasi scraping dengan data contoh yang realistis agar alur riset tetap dapat didemokan.

Modul API resmi lama (`src/collector.py`) tetap tersedia untuk Instagram Graph API, YouTube Data API, X API, dan TikTok Research API. Kredensialnya diisi pada `.env` lokal, bukan di repositori. Fitur scraping baru berada di `src/scraper.py` dan tidak memerlukan kredensial API.

---

## 6. Struktur Direktori Proyek

```text
magang-ba-2026/
├── app/
│   ├── Home.py                 # Halaman utama aplikasi Streamlit
│   └── pages/                  # Halaman fitur (Impor s.d. Koleksi data)
├── data/
│   ├── raw/                    # Dataset mentah per batch
│   ├── processed/              # Dataset bersih siap impor (posts & comments_v1)
│   └── splits/                 # Manifest pembagian data latih/validasi/uji
├── docs/                       # Dokumentasi teknis, audit, dan laporan uji
├── exports/                    # Hasil ekspor CSV dan manifest JSON
├── models/                     # Konfigurasi & model_card.json model terpilih
├── src/                        # Modul inti (db, importer, quality, predict, verify, dashboard, export)
├── tests/                      # Pengujian otomatis (unit & integrasi)
├── .env.example                # Template variabel lingkungan
├── .gitignore                  # Daftar pengecualian berkas lokal & rahasia
├── requirements.txt            # Daftar dependensi Python beserta versinya
└── README.md                   # Panduan instalasi dan penggunaan aplikasi
```
