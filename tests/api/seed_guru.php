<?php
// Hanya untuk tests/api/api_test.py di DB development lokal. Jangan dijalankan ke DB produksi.
// usage: php seed_guru.php <envfile> <prefix>   -> inserts data_guru row (no account) with SN <prefix>SNG
$env = [];
foreach (file($argv[1]) as $l) { if (preg_match('/^\s*database\.default\.(\w+)\s*=\s*(.*)$/', $l, $m)) $env[$m[1]] = trim($m[2]); }
$db = new mysqli($env['hostname'], $env['username'], $env['password'], $env['database'], (int)$env['port']);
$p = $argv[2];
$id = sprintf('%08x-0000-4000-8000-%012d', crc32($p), 1);
$now = date('Y-m-d H:i:s');
$st = $db->prepare("INSERT INTO guru (id_user, nama, nip, mata_pelajaran, sn, type, status, created_date, update_date) VALUES (?,?,?,?,?,'guru','ACTIVE',?,?)");
$nama = "$p Guru"; $nip = "{$p}NIP0"; $mapel = 'QA'; $sn = "{$p}SNG";
$st->bind_param('sssssss', $id, $nama, $nip, $mapel, $sn, $now, $now);
$st->execute();
echo "seeded guru $id sn=$sn\n";
