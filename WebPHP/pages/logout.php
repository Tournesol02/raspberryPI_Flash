<?php
session_start();
if(empty($_SESSION['logged_in']) || $_SESSION['logged_in'] === false){

    header("Location: /");
    exit;
}
$_SESSION['username'] = "";
$_SESSION['logged_in'] = false;
session_destroy();
?>


<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Déconnexion</title>

    <style>
        * {
            box-sizing: border-box;
        }

        body {
            min-height: 100vh;
            margin: 0;
            display: flex;
            flex-direction: column;
            padding: 24px;
            background: linear-gradient(135deg, #dbeafe, #ede9fe);
            color: #172554;
            font-family: system-ui, sans-serif;
        }

        .top-bar {
            display: flex;
            justify-content: flex-end;
            gap: 10px;
            min-height: 60px;
        }

        .main-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;
            width: min(100%, 560px);
            margin: auto;
            padding: 56px 40px;
            border: 1px solid rgba(255, 255, 255, 0.8);
            border-radius: 24px;
            background: rgba(255, 255, 255, 0.88);
            box-shadow: 0 24px 60px rgba(49, 46, 129, 0.15);
            text-align: center;
        }

        .eyebrow {
            margin: 0 0 4px;
            color: #4f46e5;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }

        h1 {
            margin: 0;
            font-size: clamp(2rem, 7vw, 3.5rem);
            letter-spacing: -0.05em;
        }

        .top-button {
            padding: 13px 18px;
            border: 0;
            border-radius: 12px;
            background: #4f46e5;
            color: #fff;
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

        @media (max-width: 480px) {
            body {
                padding: 16px;
            }

            .main-container {
                padding: 42px 24px;
            }

            .top-bar {
                min-height: auto;
                flex-wrap: wrap;
            }
        }
    </style>
</head>
<body>

    <header class="top-bar">
        <a class="top-button" href="/">Accueil</a>
        <a class="top-button" href="/login">Se connecter</a>
    </header>

    <main class="main-container">
        <p class="eyebrow">MemoMove</p>
        <h1>Vous êtes déconnecté</h1>
    </main>
</body>
</html>
