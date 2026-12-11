<?php
session_start();

if (($_SESSION["logged_in"] ?? false) !== true) {
    header("Location: /login");
    exit;
}

$username = $_SESSION["username"];
$message = "";
$messageType = "";
$db = new SQLite3(dirname(__DIR__) . "/data/users.db");

$movementLabels = [
    "pas_gauche" => "Pas à gauche",
    "pas_droite" => "Pas à droite",
    "pas_avant" => "Pas en avant",
    "pas_arriere" => "Pas en arrière",
    "bras_gauche_leve" => "Bras gauche levé",
    "bras_droit_leve" => "Bras droit levé",
    "deux_bras_leves" => "Deux bras levés",
];

if ($_SERVER["REQUEST_METHOD"] === "POST" && ($_POST["action"] ?? "") === "delete") {
    $settingName = $_POST["setting_name"] ?? "";
    $statement = $db->prepare(
        "DELETE FROM settings WHERE username = :username AND setting_name = :setting_name"
    );

    if ($statement !== false) {
        $statement->bindValue(":username", $username, SQLITE3_TEXT);
        $statement->bindValue(":setting_name", $settingName, SQLITE3_TEXT);
        $result = $statement->execute();

        if ($result !== false && $db->changes() > 0) {
            $message = "Paramétrage « " . $settingName . " » supprimé.";
            $messageType = "success";
        } else {
            $message = "Paramétrage introuvable ou impossible à supprimer.";
            $messageType = "error";
        }
    } else {
        $message = "Impossible de préparer la suppression du paramétrage.";
        $messageType = "error";
    }
}

if ($_SERVER["REQUEST_METHOD"] === "POST" && ($_POST["action"] ?? "") === "apply") {
    $settingName = $_POST["setting_name"] ?? "";
    $statement = $db->prepare(
        "SELECT * FROM settings WHERE username = :username AND setting_name = :setting_name"
    );

    if ($statement !== false) {
        $statement->bindValue(":username", $username, SQLITE3_TEXT);
        $statement->bindValue(":setting_name", $settingName, SQLITE3_TEXT);
        $result = $statement->execute();
        $setting = $result !== false ? $result->fetchArray(SQLITE3_ASSOC) : false;

        if ($setting !== false) {
            $allowedMovements = [];
            foreach ($movementLabels as $column => $label) {
                if ((int) $setting[$column] === 1) {
                    $allowedMovements[] = $column;
                }
            }

            $effectiveSettings = [
                "total_steps" => (int) $setting["total_steps"],
                "first_round_time" => (int) $setting["first_round_time"],
                "time_added_per_round" => (int) $setting["time_added_per_round"],
                "movements" => $allowedMovements,
            ];
            $json = json_encode($effectiveSettings, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);
            $file = dirname(__DIR__) . "/data/effective_game_settings.json";

            if ($json !== false && file_put_contents($file, $json, LOCK_EX) !== false) {
                $message = "Le paramétrage « " . $setting["setting_name"] . " » a été appliqué à la partie.";
                $messageType = "success";
            } else {
                $message = "Impossible d'appliquer ce paramétrage.";
                $messageType = "error";
            }
        } else {
            $message = "Paramétrage introuvable pour cet utilisateur.";
            $messageType = "error";
        }
    } else {
        $message = "Impossible de rechercher ce paramétrage.";
        $messageType = "error";
    }
}

$savedSettings = [];
$listStatement = $db->prepare(
    "SELECT * FROM settings WHERE username = :username ORDER BY setting_name"
);

if ($listStatement !== false) {
    $listStatement->bindValue(":username", $username, SQLITE3_TEXT);
    $listResult = $listStatement->execute();

    if ($listResult !== false) {
        while ($setting = $listResult->fetchArray(SQLITE3_ASSOC)) {
            $savedSettings[] = $setting;
        }
    }
}
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mes paramétrages</title>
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
            margin-bottom: 24px;
        }

        main {
            width: min(100%, 700px);
            margin: auto;
            padding: 42px 36px;
            border: 1px solid rgba(255, 255, 255, 0.8);
            border-radius: 24px;
            background: rgba(255, 255, 255, 0.88);
            box-shadow: 0 24px 60px rgba(49, 46, 129, 0.15);
        }

        .eyebrow {
            margin: 0 0 8px;
            color: #4f46e5;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }

        h1 {
            margin: 0 0 24px;
            font-size: 2rem;
            letter-spacing: -0.05em;
        }

        .settings-list {
            display: grid;
            gap: 12px;
            margin: 0;
            padding: 0;
            list-style: none;
        }

        .settings-list li {
            overflow: hidden;
            border: 1px solid #cbd5e1;
            border-radius: 14px;
            background: #f8fafc;
        }

        .settings-list summary {
            padding: 17px 20px;
            color: #3730a3;
            font-size: 1.05rem;
            font-weight: 700;
            cursor: pointer;
        }

        .settings-list details[open] summary {
            border-bottom: 1px solid #cbd5e1;
        }

        .setting-content {
            display: grid;
            gap: 16px;
            padding: 18px 20px 20px;
        }

        .setting-details {
            display: grid;
            gap: 6px;
            margin: 0;
            color: #334155;
        }

        .apply-button,
        .top-button {
            display: inline-block;
            padding: 12px 18px;
            border: 0;
            border-radius: 12px;
            background: #4f46e5;
            color: #fff;
            font: inherit;
            font-weight: 700;
            text-decoration: none;
            cursor: pointer;
        }

        .delete-button {
            display: inline-block;
            padding: 12px 18px;
            border: 0;
            border-radius: 12px;
            background: #b91c1c;
            color: #fff;
            font: inherit;
            font-weight: 700;
            cursor: pointer;
        }

        .message {
            margin-bottom: 20px;
            padding: 13px;
            border-radius: 10px;
        }

        .success {
            background: #dcfce7;
            color: #166534;
        }

        .error {
            background: #fee2e2;
            color: #991b1b;
        }

        .empty-message {
            color: #64748b;
        }

        @media (max-width: 480px) {
            body {
                padding: 16px;
            }

            main {
                padding: 32px 22px;
            }
        }
    </style>
</head>
<body>
    <header class="top-bar">
        <a class="top-button" href="/settings">Créer un paramétrage</a>
        <a class="top-button" href="/user">Menu principal</a>
    </header>

    <main>
        <p class="eyebrow">MemoMove</p>
        <h1>Mes paramétrages</h1>

        <?php if ($message !== ""): ?>
            <div class="message <?= htmlspecialchars($messageType, ENT_QUOTES, "UTF-8") ?>">
                <?= htmlspecialchars($message, ENT_QUOTES, "UTF-8") ?>
            </div>
        <?php endif; ?>

        <?php if ($savedSettings === []): ?>
            <p class="empty-message">Vous n’avez pas encore enregistré de paramétrage.</p>
        <?php else: ?>
            <ul class="settings-list">
                <?php foreach ($savedSettings as $setting): ?>
                    <li>
                        <details>
                            <summary><?= htmlspecialchars($setting["setting_name"], ENT_QUOTES, "UTF-8") ?></summary>
                            <div class="setting-content">
                                <div class="setting-details">
                                    <div>Nombre total de pas : <?= (int) $setting["total_steps"] ?></div>
                                    <div>Temps du premier round : <?= (int) $setting["first_round_time"] ?> secondes</div>
                                    <div>Temps ajouté par round : <?= (int) $setting["time_added_per_round"] ?> secondes</div>
                                    <div>Mouvements autorisés :
                                        <?php
                                        $allowedLabels = [];
                                        foreach ($movementLabels as $column => $label) {
                                            if ((int) $setting[$column] === 1) {
                                                $allowedLabels[] = $label;
                                            }
                                        }
                                        echo htmlspecialchars(
                                            $allowedLabels === [] ? "Aucun" : implode(", ", $allowedLabels),
                                            ENT_QUOTES,
                                            "UTF-8"
                                        );
                                        ?>
                                    </div>
                                </div>

                                <form action="/settings/personnal" method="POST">
                                    <input type="hidden" name="setting_name" value="<?= htmlspecialchars($setting["setting_name"], ENT_QUOTES, "UTF-8") ?>">
                                    <button class="apply-button" type="submit" name="action" value="apply">Appliquer ce paramétrage</button>
                                </form>
                                <form action="/settings/personnal" method="POST">
                                    <input type="hidden" name="setting_name" value="<?= htmlspecialchars($setting["setting_name"], ENT_QUOTES, "UTF-8") ?>">
                                    <button class="delete-button" type="submit" name="action" value="delete">Supprimer ce paramétrage</button>
                                </form>
                            </div>
                        </details>
                    </li>
                <?php endforeach; ?>
            </ul>
        <?php endif; ?>
    </main>
</body>
</html>
