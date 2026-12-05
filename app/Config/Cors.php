<?php

namespace Config;

use CodeIgniter\Config\BaseConfig;

/**
 * Cross-Origin Resource Sharing (CORS) Configuration
 *
 * @see https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS
 */
class Cors extends BaseConfig
{
    /**
     * The default CORS configuration.
     *
     * @var array{
     *      allowedOrigins: list<string>,
     *      allowedOriginsPatterns: list<string>,
     *      supportsCredentials: bool,
     *      allowedHeaders: list<string>,
     *      exposedHeaders: list<string>,
     *      allowedMethods: list<string>,
     *      maxAge: int,
     *  }
     */
    public array $default = [
    'allowedOrigins' => [
        'http://localhost:5173',
        'http://localhost:5174',
    ],
    'allowedOriginsPatterns' => [],
    'supportsCredentials' => true,
    'allowedHeaders' => [
        'Accept',
        'Content-Type',
        'Authorization',
    ],
    'exposedHeaders' => [],
    'allowedMethods' => [
        'GET',
        'POST',
        'PUT',
        'PATCH',
        'DELETE',
        'OPTIONS',
    ],
    'maxAge' => 7200,
];

    public function __construct()
    {
        parent::__construct();

        // Produksi: isi CORS_ALLOWED_ORIGINS di .env (pisahkan dengan koma), mis.
        // CORS_ALLOWED_ORIGINS = https://app.sekolah.sch.id,https://www.app.sekolah.sch.id
        // Bila kosong, origin development (localhost) di atas yang dipakai.
        $origins = env('CORS_ALLOWED_ORIGINS');
        if (is_string($origins) && trim($origins) !== '') {
            $this->default['allowedOrigins'] = array_values(array_filter(
                array_map(static fn (string $origin): string => rtrim(trim($origin), '/'), explode(',', $origins)),
                static fn (string $origin): bool => $origin !== '',
            ));
        }
    }
}
