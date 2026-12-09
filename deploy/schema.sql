-- Skema database PKM backend (tanpa data). Dibuat oleh deploy/dump-schema.php pada 2026-12-09 14:05:07
-- Import ke database KOSONG lewat phpMyAdmin (tab Import).
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `users`;
CREATE TABLE `users` (
  `id_user` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `username` varchar(100) NOT NULL,
  `nama` varchar(100) NOT NULL,
  `password` varchar(255) NOT NULL,
  `sn` varchar(50) DEFAULT NULL,
  `type` varchar(15) DEFAULT NULL,
  `created_date` datetime DEFAULT NULL,
  `update_date` datetime DEFAULT NULL,
  PRIMARY KEY (`id_user`),
  UNIQUE KEY `uniq_users_username` (`username`),
  UNIQUE KEY `uniq_users_sn` (`sn`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `absensi`;
CREATE TABLE `absensi` (
  `id_absensi` char(36) NOT NULL,
  `id_user` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `tanggal` date NOT NULL,
  `check_in` datetime NOT NULL,
  `check_out` datetime DEFAULT NULL,
  `created_date` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `update_date` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `sn` varchar(50) NOT NULL,
  PRIMARY KEY (`id_absensi`),
  UNIQUE KEY `unique_user_tanggal` (`id_user`,`tanggal`),
  KEY `idx_tanggal` (`tanggal`),
  KEY `idx_absensi_sn` (`sn`),
  CONSTRAINT `fk_absensi_user` FOREIGN KEY (`id_user`) REFERENCES `users` (`id_user`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `guru`;
CREATE TABLE `guru` (
  `id_user` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `nama` varchar(100) NOT NULL,
  `type` varchar(15) DEFAULT NULL,
  `created_date` datetime DEFAULT NULL,
  `sn` varchar(100) DEFAULT NULL,
  `update_date` datetime DEFAULT NULL,
  `status` varchar(15) NOT NULL,
  `tempat_lahir` varchar(100) DEFAULT NULL,
  `tanggal_lahir` date DEFAULT NULL,
  `alamat` varchar(255) DEFAULT NULL,
  `no_telp` varchar(20) DEFAULT NULL,
  `foto` varchar(100) DEFAULT NULL,
  `nip` varchar(30) DEFAULT NULL,
  `mata_pelajaran` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`id_user`),
  UNIQUE KEY `uniq_guru_nip` (`nip`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `ekstrakurikuler`;
CREATE TABLE `ekstrakurikuler` (
  `id_ekstrakurikuler` int unsigned NOT NULL AUTO_INCREMENT,
  `nama_ekstrakurikuler` varchar(100) NOT NULL,
  `id_pembina` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `hari` varchar(10) NOT NULL,
  `jam_mulai` time NOT NULL,
  `jam_selesai` time NOT NULL,
  `lokasi` varchar(100) DEFAULT NULL,
  `deskripsi` text,
  `status` varchar(10) NOT NULL DEFAULT 'ACTIVE',
  `created_at` datetime DEFAULT NULL,
  `updated_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id_ekstrakurikuler`),
  KEY `idx_ekstrakurikuler_hari` (`hari`),
  KEY `ekstrakurikuler_id_pembina_foreign` (`id_pembina`),
  CONSTRAINT `ekstrakurikuler_id_pembina_foreign` FOREIGN KEY (`id_pembina`) REFERENCES `guru` (`id_user`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `ekstrakurikuler_foto`;
CREATE TABLE `ekstrakurikuler_foto` (
  `id_foto` int unsigned NOT NULL AUTO_INCREMENT,
  `id_ekstrakurikuler` int unsigned NOT NULL,
  `file_name` varchar(100) NOT NULL,
  `created_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id_foto`),
  UNIQUE KEY `uniq_ekstrakurikuler_foto_file` (`file_name`),
  KEY `ekstrakurikuler_foto_id_ekstrakurikuler_foreign` (`id_ekstrakurikuler`),
  CONSTRAINT `ekstrakurikuler_foto_id_ekstrakurikuler_foreign` FOREIGN KEY (`id_ekstrakurikuler`) REFERENCES `ekstrakurikuler` (`id_ekstrakurikuler`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `kelas`;
CREATE TABLE `kelas` (
  `id_kelas` int NOT NULL AUTO_INCREMENT,
  `nama_kelas` varchar(100) NOT NULL,
  `id_jurusan` int DEFAULT NULL,
  `tahun_ajaran` date DEFAULT NULL,
  `status` varchar(100) DEFAULT NULL,
  `id_wali_kelas` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id_kelas`),
  UNIQUE KEY `uniq_kelas_wali_kelas` (`id_wali_kelas`),
  CONSTRAINT `kelas_id_wali_kelas_foreign` FOREIGN KEY (`id_wali_kelas`) REFERENCES `guru` (`id_user`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `jadwal`;
CREATE TABLE `jadwal` (
  `id_jadwal` int unsigned NOT NULL AUTO_INCREMENT,
  `mata_pelajaran` varchar(100) NOT NULL,
  `id_kelas` int NOT NULL,
  `id_guru` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `hari` varchar(10) NOT NULL,
  `jam_mulai` time NOT NULL,
  `jam_selesai` time NOT NULL,
  `ruangan` varchar(50) DEFAULT NULL,
  `created_at` datetime DEFAULT NULL,
  `updated_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id_jadwal`),
  KEY `idx_jadwal_kelas_hari` (`id_kelas`,`hari`),
  KEY `idx_jadwal_guru_hari` (`id_guru`,`hari`),
  CONSTRAINT `jadwal_id_guru_foreign` FOREIGN KEY (`id_guru`) REFERENCES `guru` (`id_user`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `jadwal_id_kelas_foreign` FOREIGN KEY (`id_kelas`) REFERENCES `kelas` (`id_kelas`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP TABLE IF EXISTS `migrations`;
CREATE TABLE `migrations` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `version` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `class` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `group` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `namespace` varchar(255) COLLATE utf8mb4_general_ci NOT NULL,
  `time` int NOT NULL,
  `batch` int unsigned NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

DROP TABLE IF EXISTS `siswa`;
CREATE TABLE `siswa` (
  `id_siswa` int NOT NULL AUTO_INCREMENT,
  `id_user` varchar(36) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `nama_siswa` varchar(100) NOT NULL,
  `status` varchar(100) DEFAULT NULL,
  `created_date` datetime DEFAULT NULL,
  `update_date` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `sn` varchar(100) DEFAULT NULL,
  `type` varchar(15) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `id_kelas` int DEFAULT NULL,
  `tempat_lahir` varchar(100) DEFAULT NULL,
  `tanggal_lahir` date DEFAULT NULL,
  `alamat` varchar(255) DEFAULT NULL,
  `no_telp` varchar(20) DEFAULT NULL,
  `foto` varchar(100) DEFAULT NULL,
  `nis` varchar(30) DEFAULT NULL,
  PRIMARY KEY (`id_siswa`),
  UNIQUE KEY `uniq_siswa_nis` (`nis`),
  KEY `fk_siswa_users` (`id_user`),
  KEY `siswa_id_kelas_foreign` (`id_kelas`),
  CONSTRAINT `fk_siswa_users` FOREIGN KEY (`id_user`) REFERENCES `users` (`id_user`),
  CONSTRAINT `siswa_id_kelas_foreign` FOREIGN KEY (`id_kelas`) REFERENCES `kelas` (`id_kelas`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-10-15-000001', 'App\\Database\\Migrations\\CreateAbsensi', 'default', 'App', '1792074000', '1');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-10-21-000001', 'App\\Database\\Migrations\\RepairEmptyUserIds', 'default', 'App', '1792592580', '2');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-10-21-000002', 'App\\Database\\Migrations\\AddStudentClass', 'default', 'App', '1792595078', '3');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-10-22-000001', 'App\\Database\\Migrations\\AllowDailyAttendanceCards', 'default', 'App', '1793795709', '4');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-11-04-000001', 'App\\Database\\Migrations\\AddUniqueUserCredentials', 'default', 'App', '1793795709', '4');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-11-04-000002', 'App\\Database\\Migrations\\AddClassHomeroomTeacher', 'default', 'App', '1793799359', '5');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-11-05-000001', 'App\\Database\\Migrations\\CreateEkstrakurikuler', 'default', 'App', '1793874315', '6');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-11-05-000002', 'App\\Database\\Migrations\\AddProfileFields', 'default', 'App', '1793875868', '7');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-11-05-000003', 'App\\Database\\Migrations\\CreateJadwal', 'default', 'App', '1793876814', '8');
INSERT INTO `migrations` (`version`, `class`, `group`, `namespace`, `time`, `batch`) VALUES ('2026-11-05-000004', 'App\\Database\\Migrations\\AddStudentTeacherIdentifiers', 'default', 'App', '1793880243', '9');

SET FOREIGN_KEY_CHECKS = 1;
