<?php

/**
 * Menghasilkan deploy/schema.sql: STRUKTUR semua tabel (tanpa data) + isi tabel migrations,
 * untuk di-import lewat phpMyAdmin di hosting. Migration di repo hanya membuat tabel absensi;
 * tabel lain (users, siswa, guru, kelas, ...) hanya ada di DB lokal, jadi skema diambil dari sana.
 *
 * Pakai: php deploy/dump-schema.php [.env] [output]
 */
$envFile = $argv[1] ?? __DIR__ . '/../.env';
$output = $argv[2] ?? __DIR__ . '/schema.sql';

$env = [];
foreach (file($envFile) as $line) {
    if (preg_match('/^\s*database\.default\.(\w+)\s*=\s*(.*)$/', $line, $m)) {
        $env[$m[1]] = trim($m[2]);
    }
}

$db = new mysqli($env['hostname'], $env['username'], $env['password'], $env['database'], (int) ($env['port'] ?: 3306));
$db->set_charset('utf8mb4');

$sql = [
    '-- Skema database PKM backend (tanpa data). Dibuat oleh deploy/dump-schema.php pada ' . date('Y-m-d H:i:s'),
    '-- Import ke database KOSONG lewat phpMyAdmin (tab Import).',
    'SET NAMES utf8mb4;',
    'SET FOREIGN_KEY_CHECKS = 0;',
    '',
];

$tables = [];
foreach ($db->query("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'") as $row) {
    $tables[] = array_values($row)[0];
}
sort($tables);

// Urutkan agar tabel induk dibuat sebelum tabel yang mereferensikannya. phpMyAdmin di sebagian
// hosting tidak menghormati SET FOREIGN_KEY_CHECKS = 0, sehingga urutan alfabet gagal (errno 150).
$parents = array_fill_keys($tables, []);
$fk = $db->query(
    'SELECT TABLE_NAME, REFERENCED_TABLE_NAME FROM information_schema.KEY_COLUMN_USAGE '
    . 'WHERE TABLE_SCHEMA = DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL'
);
foreach ($fk as $row) {
    if ($row['TABLE_NAME'] !== $row['REFERENCED_TABLE_NAME'] && isset($parents[$row['TABLE_NAME']])) {
        $parents[$row['TABLE_NAME']][$row['REFERENCED_TABLE_NAME']] = true;
    }
}
$ordered = [];
$visit = static function (string $table, array $path = []) use (&$visit, &$ordered, $parents): void {
    if (in_array($table, $ordered, true)) {
        return;
    }
    if (in_array($table, $path, true)) {
        throw new RuntimeException('Foreign key melingkar: ' . implode(' -> ', [...$path, $table]));
    }
    foreach (array_keys($parents[$table] ?? []) as $parent) {
        $visit($parent, [...$path, $table]);
    }
    $ordered[] = $table;
};
foreach ($tables as $table) {
    $visit($table);
}
$tables = $ordered;

foreach ($tables as $table) {
    $create = $db->query("SHOW CREATE TABLE `{$table}`")->fetch_row()[1];
    // Kompatibel dengan MariaDB/MySQL lama di shared hosting.
    $create = str_replace('utf8mb4_0900_ai_ci', 'utf8mb4_unicode_ci', $create);
    $create = preg_replace('/ AUTO_INCREMENT=\d+/', '', $create);
    $sql[] = "DROP TABLE IF EXISTS `{$table}`;";
    $sql[] = $create . ';';
    $sql[] = '';
}

// Tandai migration yang sudah diterapkan, supaya `php spark migrate` di hosting tidak mengulang.
if (in_array('migrations', $tables, true)) {
    foreach ($db->query('SELECT version, class, `group`, namespace, time, batch FROM migrations ORDER BY id') as $row) {
        $values = implode(', ', array_map(static fn ($v) => $v === null ? 'NULL' : "'" . $db->real_escape_string((string) $v) . "'", $row));
        $sql[] = "INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ({$values});";
    }
    $sql[] = '';
}

$sql[] = 'SET FOREIGN_KEY_CHECKS = 1;';
file_put_contents($output, implode("\n", $sql) . "\n");
echo 'Skema ' . count($tables) . " tabel ditulis ke {$output}\n";
