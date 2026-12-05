#!/usr/bin/env bash
# Membuat paket upload untuk shared hosting: dist/pkm-backend.zip
# Isi: kode app + vendor produksi (tanpa dependency dev) + writable kosong + template .env.
# TIDAK ikut: .env lokal, .git, tests, foto upload lokal, log/sesi/cache lokal.
#
# Pakai (Git Bash):  bash deploy/build.sh
# Butuh: php (atau set PHP_BIN), composer (atau set COMPOSER_PHAR), python 3 untuk zip.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PHP_BIN="${PHP_BIN:-php}"
COMPOSER_PHAR="${COMPOSER_PHAR:-}"
DIST="$ROOT/dist"
STAGE="$DIST/pkm-backend"

rm -rf "$STAGE" "$DIST/pkm-backend.zip"
mkdir -p "$STAGE"

# Kode aplikasi (hanya file yang ada di git, supaya file lokal/rahasia tidak ikut).
cd "$ROOT"
git ls-files -z -- app public spark composer.json composer.lock .htaccess LICENSE \
    | xargs -0 -I{} cp --parents "{}" "$STAGE/"

# Folder upload: kosong (foto lokal tidak ikut), tapi folder & index.html penjaga tetap ada.
for dir in public/uploads/ekstrakurikuler public/uploads/profil; do
    rm -rf "${STAGE:?}/$dir"
    mkdir -p "$STAGE/$dir"
    printf '<!DOCTYPE html><title>403 Forbidden</title><p>Directory access is forbidden.</p>\n' > "$STAGE/$dir/index.html"
done

# writable/: struktur kosong + index.html penjaga.
for dir in cache debugbar logs session uploads; do
    mkdir -p "$STAGE/writable/$dir"
    cp "$ROOT/writable/$dir/index.html" "$STAGE/writable/$dir/index.html" 2>/dev/null || true
done
cp "$ROOT/writable/index.html" "$STAGE/writable/index.html" 2>/dev/null || true
cp "$ROOT/writable/.htaccess" "$STAGE/writable/.htaccess" 2>/dev/null || true

# Template .env produksi + skema database.
cp "$ROOT/deploy/env.production.example" "$STAGE/env.production.example"
cp "$ROOT/deploy/schema.sql" "$DIST/schema.sql"

# vendor/ produksi.
cd "$STAGE"
if [ -n "$COMPOSER_PHAR" ]; then
    "$PHP_BIN" "$COMPOSER_PHAR" install --no-dev --optimize-autoloader --no-interaction --no-progress --quiet
else
    composer install --no-dev --optimize-autoloader --no-interaction --no-progress --quiet
fi

# Zip (pakai python supaya jalan di Windows tanpa perintah zip).
cd "$DIST"
python - <<'PY'
import os, zipfile
with zipfile.ZipFile("pkm-backend.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for base, dirs, files in os.walk("pkm-backend"):
        if not files and not dirs:
            z.write(base, base + "/")
        for f in files:
            z.write(os.path.join(base, f))
PY

echo "Selesai:"
echo "  $DIST/pkm-backend.zip  (upload & extract di hosting)"
echo "  $DIST/schema.sql       (import lewat phpMyAdmin ke database kosong)"
