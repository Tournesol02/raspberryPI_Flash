<?php

$path = parse_url($_SERVER["REQUEST_URI"], PHP_URL_PATH);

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
}

else {
    http_response_code(404);
    echo "Page introuvable";
}

# php -S localhost:8000 router.php
