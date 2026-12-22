# Forex Fundamental & Geopolitical Intelligence Terminal

Paket komplit aplikasi web analisis fundamental forex dengan pembaruan otomatis (*auto-running & real-time sync*) yang dirancang khusus untuk GitHub Pages.

## Fitur Utama
1. **Multi-Source RSS Engine (Bank Sentral & Geopolitik)**:
   - Menarik berita resmi dari **Federal Reserve (The Fed)**, **European Central Bank (ECB)**, **FXStreet**, serta **CNBC World & Geopolitics**.
   - Dilengkapi filter berdasarkan kategori (**Bank Sentral**, **Geopolitik**, **Politik/Fiskal**) dan mata uang (**USD, EUR, GBP, JPY, XAU, AUD/CAD/CHF**).
2. **Automasi Ganda (GitHub Actions + Live Browser)**:
   - **GitHub Actions Cron**: Otomatis memperbarui file `data/news.json` setiap **30 menit** di server GitHub.
   - **Browser Real-Time Sync**: Otomatis menyegarkan berita langsung di browser setiap **3 menit** atau kapan saja saat tombol **Sync Real-Time Sekarang** diklik.
3. **Executive Fundamental Summary & Pair Pantauan**:
   - Klik berita mana saja untuk otomatis merangkum inti fakta, mendeteksi bias arah (*Bullish/Bearish*), tingkat dampak (*High/Medium Impact*), serta rekomendasi pasangan mata uang (*pair*) yang paling relevan.
4. **Indikator Sesi Pasar WIB & Sentimen Global**:
   - Menampilkan sesi pasar aktif dalam waktu Indonesia Barat (Tokyo, London, Overlap London-NY, New York) dan barometer sentimen global (*Risk-On* vs *Risk-Off*).
5. **Kalkulator Selisih Suku Bunga & Matriks Korelasi**:
   - Tersedia tombol preset cepat (`USD/JPY`, `EUR/USD`, `GBP/USD`, `AUD/JPY`) serta tabel korelasi aset cepat.

---

## Panduan Cara Upload ke GitHub (Termasuk Folder `.github`)

Karena Windows Explorer / Mac Finder sering menyembunyikan folder yang diawali tanda titik (`.github`), ikuti salah satu cara di bawah ini agar folder otomatisasi tidak tertinggal:

### Cara 1: Lewat Browser GitHub (Tanpa Install Aplikasi)
1. Ekstrak file ZIP ini ke folder komputer Anda.
2. Buat repository baru di GitHub (misalnya: `forex-terminal`).
3. Klik **uploading an existing file**, lalu drag & drop `index.html`, `style.css`, `app.js`, `README.md`, folder `data`, dan folder `scripts`, lalu klik **Commit changes**.
4. Untuk menambahkan folder `.github`:
   - Klik tombol **Add file** > **Create new file** di halaman utama repository GitHub Anda.
   - Pada kotak nama file, ketik persis: `.github/workflows/update-news.yml` (GitHub akan otomatis membuatkan foldernya).
   - Buka file `update-news.yml` dari hasil ekstrak ZIP di komputer Anda menggunakan Notepad, salin semua isinya, tempel ke GitHub, lalu klik **Commit changes**.

### Cara 2: Lewat Terminal Git (Sekali Perintah)
Buka terminal/CMD di dalam folder hasil ekstrak ZIP, lalu jalankan:
```bash
git init
git add .
git commit -m "Initial commit Forex Terminal"
git branch -M main
git remote add origin https://github.com/USERNAME_ANDA/NAMA_REPO.git
git push -u origin main
```

---

## Aktivasi Website & Robot Auto-Update
1. **Aktifkan Website (GitHub Pages)**:
   - Buka **Settings** > **Pages** > pilih **Branch: `main`** dan folder **`/ (root)`** > klik **Save**.
2. **Aktifkan Robot Pembaruan Otomatis**:
   - Buka **Settings** > **Actions** > **General** > bagian **Workflow permissions** > pilih **Read and write permissions** > klik **Save**.
   - Buka tab **Actions** > pilih **Auto Update Forex Fundamental & Geopolitics** > klik **Run workflow** untuk menjalankan sinkronisasi perdana.
