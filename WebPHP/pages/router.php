<?php

$path = parse_url($_SERVER["REQUEST_URI"], PHP_URL_PATH);

// Laisse le serveur PHP servir directement les fichiers présents dans pages/assets.
// Résout le chemin réel du dossier pages/assets à partir du dossier du routeur.
$assetsDirectory = realpath(__DIR__ . "/assets");

// Vérifie que l'URL demandée commence par /pages/assets/ et que le dossier existe.
if (strpos($path, "/pages/assets/") === 0 && $assetsDirectory !== false) {
    // Retire /pages/assets/ de l'URL pour obtenir le chemin relatif du fichier demandé.
    $assetRelativePath = substr($path, strlen("/pages/assets/"));
    // Construit puis résout le chemin réel du fichier dans le dossier assets.
    $assetPath = realpath($assetsDirectory . DIRECTORY_SEPARATOR . $assetRelativePath);

    // Vérifie que le fichier existe et que son chemin reste à l'intérieur de pages/assets.
    if (
        $assetPath !== false
        && is_file($assetPath)
        && strpos($assetPath, $assetsDirectory . DIRECTORY_SEPARATOR) === 0
    ) {
        // Indique au serveur PHP intégré de renvoyer le fichier statique sans passer par les routes.
        return false;
    }
}

if ($path === "/settings") {
    require "Settings.php";
} elseif ($path === "/") {
    require "welcome.php";
} elseif ($path === "/login"){
    require "login.php";
} elseif ($path === "/user") {
    require "userspace.php";
} elseif ($path === "/settings/personnal"){
    require "personnalSettings.php";
} elseif ($path === "/logout"){
    require "logout.php";
} elseif ($path === "/dashboard"){
    require __DIR__ . "/dashboard.php";
}

else {
    http_response_code(404);
    echo "Page introuvable";
}

# php -S localhost:8000 router.php
