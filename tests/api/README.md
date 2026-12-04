# Test API (smoke / regression)

Test hitam-putih yang menembak server yang sedang jalan, melengkapi PHPUnit (`tests/feature`).
Mencakup: smoke semua endpoint GET (guru & siswa), auth (401/403/429), validasi positive/negative
register, kelas, siswa, guru, jadwal, ekskul, profil, password, alur absensi tap, riwayat,
RBAC siswa read-only, edge case (ID/halaman tidak valid, SQLi/XSS/emoji di pencarian), dan
pengecekan keamanan (enumerasi username, registrasi guru anonim, kebocoran SN, CORS, sesi).

> Hanya untuk DB **development lokal**: skrip membuat lalu menghapus data dengan prefix `QA<7 digit>`.

## Cara pakai

```bash
php spark serve --port 8080                 # server harus jalan
python tests/api/api_test.py                # default http://127.0.0.1:8080, exit code 1 jika ada FAIL
php tests/api/cleanup.php .env              # dry run: hitung baris QA yang tersisa
php tests/api/cleanup.php .env --delete     # hapus semua data test QA
```

- Pakai `127.0.0.1`, bukan `localhost` (di Windows fallback IPv6 menambah ~2 detik per request).
- Butuh Python 3 (tanpa library tambahan) dan `php` di PATH, atau set `PHP_BIN` ke path php.exe.
  `seed_guru.php` menambahkan satu baris Data Guru (tanpa akun) agar akun guru test bisa dibuat
  lewat alur klaim, karena registrasi guru anonim tanpa data sekolah ditolak (403).
- Hasil per test ditulis ke `writable/api-test/results.json` (di-ignore git).
- Test lockout login memakai username palsu, jadi tidak mengunci akun asli.
