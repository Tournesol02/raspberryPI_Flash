<?php
session_start();
if (($_SESSION["logged_in"] ?? false) !== true) {
    header("Location: /login");
    exit;
}
?>

<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard</title>
    
</head>
<body>
    <header>

    </header>
    <main>
    </main>
</body>
</html>