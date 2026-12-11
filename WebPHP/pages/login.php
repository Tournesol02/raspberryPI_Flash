<?php
session_start();
if(empty($_SESSION['logged_in'])){
    $_SESSION['logged_in'] = false;
}
else if($_SESSION['logged_in'] === true){
    header("Location: /user");
    exit;
}
$message = "";

// quand l'utilisateur va soumettre son formulaire contenant mot de passe et username, la requête POST est soumise au serveur
//  la page se recharge et cette partie de code php est executé

if ($_SERVER["REQUEST_METHOD"] === "POST") {

    // on récupère les credentials, nulle si l'un d'eux n'est pas remplit
    $id = $_POST["id"] ?? "";
    $mdp = $_POST["mdp"] ?? "";

    // connexion à la db

    $db = new SQLite3(dirname(__DIR__) . "/data/users.db");
    $statement = $db->prepare(
        "SELECT username FROM users WHERE username = :username AND passwrd = :password"
    );

    // formater la requête avec les champs donnée par l'user, SQLITE_TEXT pour indiquer que c'est des chaîne sde caractères

    $statement->bindValue(":username", $id, SQLITE3_TEXT);
    $statement->bindValue(":password", $mdp, SQLITE3_TEXT);

    // execution de la requête

    $result = $statement->execute();

    // lit une ligne à la fois dans result. mais ici une ligne devrait être retourné si les credentials sont bon

    $user = $result->fetchArray(SQLITE3_ASSOC);

    // header charge la page situé à cette route avant le chargement de cette page. Pour effectuer la redirection
    
    if ($user !== false) {
        $_SESSION['logged_in'] = true;
        $_SESSION['username'] = $user['username'];

        header("Location: /user");
        exit;
    } 
    else {
        $message = "Connexion refusée";
    }
    
}
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Connexion</title>
    <style>
        * {
            box-sizing: border-box;
        }

        body {
            min-height: 100vh;
            margin: 0;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            padding: 24px;
            background: linear-gradient(135deg, #dbeafe, #ede9fe);
            color: #172554;
            font-family: system-ui, sans-serif;
        }

        .main-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;
            width: min(100%, 420px);
            padding: 42px 36px;
            border: 1px solid rgba(255, 255, 255, 0.8);
            border-radius: 24px;
            background: rgba(255, 255, 255, 0.88);
            box-shadow: 0 24px 60px rgba(49, 46, 129, 0.15);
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
            margin: 0 0 12px;
            font-size: 2rem;
            letter-spacing: -0.05em;
            text-align: center;
        }

        .main-container input {
            width: 100%;
            padding: 13px 15px;
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            background: #f8fafc;
            color: #0f172a;
            font: inherit;
            transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
        }

        .main-container input::placeholder {
            color: #64748b;
        }

        .main-container input:focus {
            outline: none;
            border-color: #4f46e5;
            background: #ffffff;
            box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.15);
        }

        .main-container [role="alert"] {
            margin: 4px 0 0;
            color: #b91c1c;
            font-size: 0.95rem;
            font-weight: 600;
            text-align: center;
        }

        .top-button {
            width: 100%;
            margin-top: 6px;
            padding: 13px 18px;
            border: 0;
            border-radius: 12px;
            background: #4f46e5;
            color: #ffffff;
            font: inherit;
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 8px 18px rgba(79, 70, 229, 0.25);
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

    <main class="main-container">
        <p class="eyebrow">MemoMove</p>
        <h1>Connexion</h1>
        <form method="POST" action="/login">
            <input type="text" placeholder="Identifiant" name="id">
            <input type="password" placeholder="Mot de passe" name="mdp">
            <button class="top-button" type="submit">Se connecter</button>
        </form>
        <?php if ($message !== ""): ?>
            <p role="alert"><?= htmlspecialchars($message, ENT_QUOTES, "UTF-8") ?></p>
        <?php endif; ?>
    </main>
</body>
</html>
