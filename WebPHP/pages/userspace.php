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
    <style>


        body {
            min-height: 100vh;
            margin: 0;
            display: flex;
            flex-direction: column;
            padding: 24px;
            background: linear-gradient(rgba(255, 255, 255, 0.60), rgba(255, 255, 255, 0.60)), url("/pages/assets/bgimg.png") center / cover no-repeat fixed;
            color: #172554;
            font-family: system-ui, sans-serif;
        }

        .main-container {
            margin: auto;
            padding: 24px 32px;
            border-radius: 16px;
            background: rgba(255, 255, 255, 0.8);
            text-align: center;
        }

        .top-bar {
            display: flex;
            justify-content: flex-end;
            align-items: flex-start;
            min-height: 60px;
        }

        .top-button {
            margin: 10px;
            padding: 12px 20px;
            border: 0;
            border-radius: 12px;
            background: #4f46e5;
            color: white;
            font: inherit;
            font-weight: 700;
            text-decoration: none;
            cursor: pointer;
            box-shadow: 0 8px 18px rgba(79, 70, 229, 0.3);
            transition: transform 0.2s, box-shadow 0.2s;
        }

        .top-button:hover {
            transform: translateY(-2px);
            box-shadow: 0 12px 24px rgba(79, 70, 229, 0.35);
        }

        .top-button:focus-visible {
            outline: 3px solid #a5b4fc;
            outline-offset: 3px;
        }
        
    </style>

    
</head>

<body>

    <header class="top-bar">
            <a class="top-button" href="/dashboard">Sessions d'analyse</a>
            <a class="top-button" href="/settings">Paramètres</a>
            <a class="top-button" href="/logout">Déconnexion</a>
    </header>

    <main class="main-container">
        <h1>Bienvenue, <?= htmlspecialchars($_SESSION["username"] ?? "utilisateur", ENT_QUOTES, "UTF-8") ?></h1>
    </main>

</body>
</html>
