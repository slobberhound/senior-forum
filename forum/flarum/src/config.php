<?php return array (
  'debug' => false,
  'database' => 
  array (
    'driver' => 'pgsql',
    'database' => 'flarum',
    'prefix' => NULL,
    'prefix_indexes' => true,
    'host' => 'db',
    'port' => 5432,
    'username' => 'flarum',
    'password' => 'your_secure_password',
    'charset' => 'utf8',
    'search_path' => 'public',
    'sslmode' => 'prefer',
  ),
  'url' => 'http://flarum.localhost:8080',
  'paths' => 
  array (
    'api' => 'api',
    'admin' => 'admin',
  ),
  'headers' => 
  array (
    'poweredByHeader' => true,
    'referrerPolicy' => 'same-origin',
  ),
  'queue' => 
  array (
    'driver' => 'sync',
  ),
);