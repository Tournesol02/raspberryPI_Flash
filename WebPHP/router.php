<?php

$path = parse_url($_SERVER["REQUEST_URI"], PHP_URL_PATH);

if ($path === "/settings") {
    require "timeSetting.php";
} elseif ($path === "/") {
    require "welcome.php";
} elseif ($path === "/login"){
    require "login.php";
} elseif ($path === "/user") {
    require "userspace.php";
}

else {
    http_response_code(404);
    echo "Page introuvable";
}

# php -S localhost:8000 router.php
