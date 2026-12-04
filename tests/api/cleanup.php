<?php
// Hanya untuk tests/api/api_test.py di DB development lokal. Jangan dijalankan ke DB produksi.
// usage: php cleanup.php <envfile> [--delete]
$env = [];
foreach (file($argv[1]) as $l) { if (preg_match('/^\s*database\.default\.(\w+)\s*=\s*(.*)$/', $l, $m)) $env[$m[1]] = trim($m[2]); }
$db = new mysqli($env['hostname'], $env['username'], $env['password'], $env['database'], (int)$env['port']);
$re = "'^QA[0-9]{7}'";
$q = [
 'absensi'         => "id_user IN (SELECT id_user FROM users WHERE username REGEXP $re)",
 'jadwal'          => "mata_pelajaran REGEXP $re",
 'ekstrakurikuler' => "nama_ekstrakurikuler REGEXP $re",
 'siswa'           => "nama_siswa REGEXP $re OR nis REGEXP $re",
 'guru'            => "nama REGEXP $re OR nip REGEXP $re",
 'users'           => "username REGEXP $re",
 'kelas'           => "nama_kelas REGEXP $re",
];
$del = in_array('--delete', $argv, true);
if ($del) $db->begin_transaction();
foreach ($q as $t => $w) {
  $n = $db->query("SELECT COUNT(*) c FROM `$t` WHERE $w")->fetch_assoc()['c'];
  echo str_pad($t, 16), " matches: $n\n";
  if ($del && $n) { $db->query("DELETE FROM `$t` WHERE $w"); echo "  deleted ", $db->affected_rows, "\n"; }
}
if ($del) $db->commit();
