# Deploy backend ke shared hosting (cPanel)

Kebutuhan hosting: **PHP 8.2 atau lebih baru** (ekstensi `intl`, `mbstring`, `mysqli`, `json`),
MySQL/MariaDB, Apache dengan `mod_rewrite` (standar cPanel), dan SSL (AutoSSL/Let's Encrypt gratis di cPanel).

## 0. Siapkan paket (di komputer lokal)

```bash
php deploy/dump-schema.php          # hanya bila struktur tabel berubah -> deploy/schema.sql
PHP_BIN=C:/laravel/php/php.exe COMPOSER_PHAR=C:/ProgramData/ComposerSetup/bin/composer.phar bash deploy/build.sh
```

Hasil: `dist/pkm-backend.zip` (kode + vendor produksi, **tanpa** `.env`) dan `dist/schema.sql` (struktur tabel, tanpa data).

## 1. Set versi PHP
cPanel → **Select PHP Version** / **MultiPHP Manager** → pilih **8.2+**; aktifkan ekstensi `intl` dan `mysqli`.

## 2. Buat database
1. cPanel → **MySQL Databases**: buat database (mis. `budi_pkm`) dan user (mis. `budi_pkmuser`) dengan password kuat.
2. **Add User To Database** → centang **ALL PRIVILEGES**.
3. cPanel → **phpMyAdmin** → pilih database tadi → tab **Import** → upload `schema.sql` → **Go**.
   Harus muncul 9 tabel: absensi, ekstrakurikuler, ekstrakurikuler_foto, guru, jadwal, kelas, migrations, siswa, users.
   Bila muncul `#1005 ... errno: 150 "Foreign key constraint is incorrectly formed"`, pastikan `schema.sql`
   hasil `dump-schema.php` terbaru (tabel induk dibuat lebih dulu), lalu matikan **Enable foreign key checks**
   di halaman Import dan ulangi ke database yang masih kosong.
4. **Add User To Database** harus dilakukan (centang ALL PRIVILEGES). User yang hanya dibuat tanpa
   ditambahkan ke database membuat backend error 500 `Access denied`.

## 3. Upload kode
1. cPanel → **File Manager** → buka folder home (sejajar `public_html`, **bukan di dalamnya**).
2. Upload `pkm-backend.zip` → klik kanan → **Extract**. Hasilnya `~/pkm-backend/`.
3. cPanel → **Domains** (atau **Subdomains**) → buat subdomain, mis. `api.domain-kamu.com`,
   dengan **Document Root = `pkm-backend/public`**.

   > Kalau hosting tidak mengizinkan document root ke luar `public_html`, extract ke
   > `public_html/pkm-backend` dan arahkan document root ke `public_html/pkm-backend/public`.
   > Bila document root terpaksa ke folder `pkm-backend` itu sendiri, `.htaccess` di root project
   > meneruskan request ke `public/` dan memblokir `.env`, `app/`, `vendor/`, `writable/`.

## 4. Isi `.env`
Di File Manager, folder `pkm-backend/`: copy `env.production.example` → rename jadi **`.env`** → Edit:
- `app.baseURL` = `https://api.domain-kamu.com/`
- `database.default.*` = nama DB, user, password dari langkah 2 (`hostname = localhost`, `port = 3306`)
- `CORS_ALLOWED_ORIGINS` = alamat frontend, **tetap di dalam tanda kutip** (nilai berspasi tanpa kutip membuat seluruh backend error)
- `cookie.samesite = None` + `cookie.secure = true` bila frontend beda domain/subdomain (wajib HTTPS)

Belum tahu alamat frontend? Isi dulu dengan perkiraan; cukup ubah `.env` nanti, tanpa upload ulang kode.

## 5. Izin folder
Pastikan `pkm-backend/writable/` (beserta isinya) dan `pkm-backend/public/uploads/` bisa ditulis
(permission **755** untuk folder; di kebanyakan cPanel sudah benar secara default).

## 6. SSL
cPanel → **SSL/TLS Status** → **Run AutoSSL** untuk subdomain API. Setelah https aktif, boleh
aktifkan `app.forceGlobalSecureRequests = true` di `.env`.

## 7. Cek & akun guru pertama
1. Buka `https://api.domain-kamu.com/api/data_kelas` → harus JSON `{"status":200, ... "data":[]}`.
2. Buka `https://api.domain-kamu.com/.env` dan `/vendor/` → harus **403/404**, bukan isi file.
3. **Segera** daftarkan akun guru pertama (lewat frontend, atau `POST /api/register` dengan `type: guru`).
   Hanya akun guru pertama yang boleh daftar bebas; setelah itu registrasi guru anonim ditolak (403)
   kecuali SN-nya sudah ditambahkan di Data Guru. Jangan tunda langkah ini agar orang lain tidak mendahului.

## Update berikutnya
Build ulang paket, lalu upload & timpa **kecuali** `.env`, `writable/`, dan `public/uploads/` (berisi sesi, log,
dan foto produksi). Bila ada migration baru: cPanel → **Terminal** → `cd ~/pkm-backend && php spark migrate`
(tanpa Terminal: jalankan SQL perubahan lewat phpMyAdmin).

## Masalah umum
| Gejala | Penyebab / solusi |
| --- | --- |
| Halaman putih / error 500 | Versi PHP < 8.2, `.env` salah ketik (nilai berspasi tanpa kutip), atau DB salah. Lihat `writable/logs/` dan **Errors** di cPanel. |
| Frontend: "CORS error" | Alamat frontend belum ada di `CORS_ALLOWED_ORIGINS` (harus persis, termasuk `https://`, tanpa `/` di akhir tidak masalah). |
| Login berhasil tapi request berikutnya 401 | Cookie sesi tidak terkirim: beda domain butuh `cookie.samesite = None` + `cookie.secure = true` + HTTPS, dan frontend memakai `withCredentials: true`. |
| 404 untuk semua `/api/...` | Document root tidak ke `public/`, atau `mod_rewrite` mati. |
