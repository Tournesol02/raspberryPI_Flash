<?php

function getGameSettingsFromPost(): array
{
    // Récupère les valeurs du formulaire et les convertit en nombres entiers.
    $step_number = (int) ($_POST["total_steps"] ?? 0);
    $first_round_time = (int) ($_POST["first_round_time"] ?? 5);
    $time_added_per_round = (int) ($_POST["time_added_per_round"] ?? 2);
    $movements = $_POST["movements"] ?? [];

    $settings = [
        "total_steps" => $step_number,
        "first_round_time" => $first_round_time,
        "time_added_per_round" => $time_added_per_round,
    ];

    if ($movements !== []) {
        $settings["movements"] = $movements;
    }

    return $settings;
}

session_start();
if (($_SESSION["logged_in"] ?? false) !== true) {
    header("Location: /login");
    exit;
}

$message = "";
$message_type = "";
$ask_for_name = false;

if ($_SERVER["REQUEST_METHOD"] === "POST") {
    $action = $_POST["action"] ?? "";

    if ($action === "save") {
        $settingName = trim($_POST["setting_name"] ?? "");
        $username = $_SESSION["username"] ?? "";

        if ($settingName === "") {
            // Au premier clic, demande le nom avant d'enregistrer le paramétrage.
            $ask_for_name = true;
        } elseif ($username === "") {
            $message = "Impossible d'identifier l'utilisateur connecté.";
            $message_type = "error";
            $ask_for_name = true;
        } else {
            $settings = getGameSettingsFromPost();
            $movements = $settings["movements"] ?? [];
            $db = new SQLite3(dirname(__DIR__) . "/data/users.db");

            // Vérifie que cet utilisateur n'a pas déjà un paramétrage portant ce nom.
            $checkStatement = $db->prepare(
                "SELECT 1 FROM settings WHERE username = :username AND setting_name = :setting_name LIMIT 1"
            );

            if ($checkStatement === false) {
                $message = "Impossible de vérifier si ce nom est déjà utilisé.";
                $message_type = "error";
                $ask_for_name = true;
            } else {
                $checkStatement->bindValue(":username", $username, SQLITE3_TEXT);
                $checkStatement->bindValue(":setting_name", $settingName, SQLITE3_TEXT);
                $checkResult = $checkStatement->execute();

                if ($checkResult === false) {
                    $message = "Impossible de vérifier si ce nom est déjà utilisé.";
                    $message_type = "error";
                    $ask_for_name = true;
                } elseif ($checkResult->fetchArray(SQLITE3_NUM) !== false) {
                    $message = "Vous avez déjà un paramétrage portant ce nom. Choisissez-en un autre.";
                    $message_type = "error";
                    $ask_for_name = true;
                } else {
                    $statement = $db->prepare(
                        "INSERT INTO settings (
                            username, setting_name, total_steps, first_round_time, time_added_per_round,
                            pas_gauche, pas_droite, pas_avant, pas_arriere,
                            bras_gauche_leve, bras_droit_leve, deux_bras_leves
                        ) VALUES (
                            :username, :setting_name, :total_steps, :first_round_time, :time_added_per_round,
                            :pas_gauche, :pas_droite, :pas_avant, :pas_arriere,
                            :bras_gauche_leve, :bras_droit_leve, :deux_bras_leves
                        )"
                    );

                    if ($statement === false) {
                        $message = "Impossible de préparer l'enregistrement du paramétrage.";
                        $message_type = "error";
                        $ask_for_name = true;
                    } else {
                        $statement->bindValue(":username", $username, SQLITE3_TEXT);
                        $statement->bindValue(":setting_name", $settingName, SQLITE3_TEXT);
                        $statement->bindValue(":total_steps", $settings["total_steps"], SQLITE3_INTEGER);
                        $statement->bindValue(":first_round_time", $settings["first_round_time"], SQLITE3_INTEGER);
                        $statement->bindValue(":time_added_per_round", $settings["time_added_per_round"], SQLITE3_INTEGER);

                        $movementColumns = [
                            "pas_gauche",
                            "pas_droite",
                            "pas_avant",
                            "pas_arriere",
                            "bras_gauche_leve",
                            "bras_droit_leve",
                            "deux_bras_leves",
                        ];

                        foreach ($movementColumns as $movement) {
                            $statement->bindValue(
                                ":" . $movement,
                                in_array($movement, $movements, true) ? 1 : 0,
                                SQLITE3_INTEGER
                            );
                        }

                        $result = $statement->execute();
                        if ($result !== false) {
                            $message = "Paramétrage enregistré.";
                            $message_type = "success";
                        } else {
                            $message = "Enregistrement impossible.";
                            $message_type = "error";
                            $ask_for_name = true;
                        }
                    }
                }
            }
        }
    } elseif ($action === "apply") {
        $settings = getGameSettingsFromPost();

        $json = json_encode($settings, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);
        $file = dirname(__DIR__) . "/data/effective_game_settings.json";

        if ($json !== false && file_put_contents($file, $json, LOCK_EX) !== false) {
            $message = "Paramètres appliqués";
            $message_type = "success";
        } else {
            $message = "Impossible d'enregistrer la configuration.";
            $message_type = "error";
        }
    }
}
?>



<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Paramètres du jeu</title>
    <style>
        * {
            /* Inclut bordures et marges dans la largeur et la hauteur calculées des éléments. */
            box-sizing: border-box;
        }

        body {
            /* Garantit une hauteur au moins égale à celle de la fenêtre. */
            min-height: 100vh;
            /* Supprime les marges automatiques autour de la page. */
            margin: 0;
            /* Dispose les éléments principaux en colonne. */
            display: flex;
            /* Empile les éléments de la page verticalement. */
            flex-direction: column;
            /* Ajoute de l'espace entre le contenu et les bords de l'écran. */
            padding: 24px;
            /* Applique un dégradé bleu et violet en arrière-plan. */
            background: linear-gradient(135deg, #dbeafe, #ede9fe);
            /* Définit la couleur du texte par défaut en bleu nuit. */
            color: #172554;
            /* Utilise la police système de l'appareil. */
            font-family: system-ui, sans-serif;
        }

        .top-bar {
            /* Place les éléments de la barre sur une même ligne. */
            display: flex;
            /* Aligne le lien de retour à droite. */
            justify-content: flex-end;
            /* Sépare la barre de navigation du panneau principal. */
            margin-bottom: 24px;
            gap:10px
        }

        main {
            /* Limite la largeur du panneau sans dépasser l'écran. */
            width: min(100%, 620px);
            /* Centre le panneau dans l'espace disponible. */
            margin: auto;
            /* Crée un espace intérieur autour du formulaire. */
            padding: 42px 36px;
            /* Ajoute un fin contour blanc translucide. */
            border: 1px solid rgba(255, 255, 255, 0.8);
            /* Arrondit les coins du panneau. */
            border-radius: 24px;
            /* Donne au panneau un fond blanc légèrement transparent. */
            background: rgba(255, 255, 255, 0.88);
            /* Ajoute une ombre douce sous le panneau pour le détacher du fond. */
            box-shadow: 0 24px 60px rgba(49, 46, 129, 0.15);
        }

        .eyebrow {
            /* Resserre le bloc et laisse un petit espace sous le texte. */
            margin: 0 0 8px;
            /* Colore le petit texte de marque en violet. */
            color: #4f46e5;
            /* Réduit la taille du texte de marque. */
            font-size: 0.8rem;
            /* Met le texte de marque en gras. */
            font-weight: 700;
            /* Écarte légèrement les lettres pour un aspect de surtitre. */
            letter-spacing: 0.14em;
            /* Affiche les lettres du surtitre en majuscules. */
            text-transform: uppercase;
        }

        h1 {
            /* Supprime les marges hautes et espace le titre du formulaire. */
            margin: 0 0 24px;
            /* Agrandit le titre principal. */
            font-size: 2rem;
            /* Resserre les lettres du titre pour un rendu compact. */
            letter-spacing: -0.05em;
        }

        form,
        .field {
            /* Active la disposition flexible pour organiser les champs. */
            display: flex;
            /* Empile les éléments du formulaire verticalement. */
            flex-direction: column;
            /* Ajoute un espacement régulier entre les éléments. */
            gap: 10px;
        }

        form {
            /* Augmente l'espace entre les groupes de champs du formulaire. */
            gap: 20px;
        }

        #setting-name-field[hidden] {
            display: none;
        }

        .field label,
        legend {
            /* Rend les libellés de champs et de groupe plus visibles. */
            font-weight: 650;
        }

        input[type="number"],
        input[type="text"] {
            /* Étire les champs texte et numériques sur toute la largeur disponible. */
            width: 100%;
            /* Agrandit l'espace intérieur pour rendre les champs plus confortables. */
            padding: 13px 15px;
            /* Dessine un contour gris clair autour des champs. */
            border: 1px solid #cbd5e1;
            /* Arrondit les coins des champs numériques. */
            border-radius: 12px;
            /* Donne aux champs un fond gris très clair. */
            background: #f8fafc;
            /* Affiche le texte saisi en bleu très sombre. */
            color: #0f172a;
            /* Reprend la police et la taille de texte de la page. */
            font: inherit;
            /* Anime doucement la bordure, l'ombre et le fond lors du focus. */
            transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
        }

        input[type="number"]:focus,
        input[type="text"]:focus {
            /* Retire le contour de focus par défaut du navigateur. */
            outline: none;
            /* Colore la bordure en violet quand le champ est sélectionné. */
            border-color: #4f46e5;
            /* Éclaircit le fond du champ sélectionné. */
            background: #fff;
            /* Ajoute un halo violet discret autour du champ sélectionné. */
            box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.15);
        }

        fieldset {
            /* Dispose les options de mouvement dans une grille. */
            display: grid;
            /* Crée des colonnes adaptatives d'au moins 190px. */
            grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
            /* Espace les options dans la grille. */
            gap: 12px;
            /* Supprime les marges par défaut autour du groupe. */
            margin: 0;
            /* Ajoute un espace intérieur autour des options. */
            padding: 16px;
            /* Encadre le groupe d'options d'un trait gris clair. */
            border: 1px solid #cbd5e1;
            /* Arrondit les coins du cadre des options. */
            border-radius: 12px;
        }

        legend {
            /* Ajoute un petit espace de chaque côté du titre du cadre. */
            padding: 0 6px;
        }

        fieldset label {
            /* Place la case et son texte sur une même ligne. */
            display: flex;
            /* Centre verticalement la case par rapport à son texte. */
            align-items: center;
            /* Sépare légèrement la case de son libellé. */
            gap: 9px;
            /* Donne aux libellés une teinte bleu-gris. */
            color: #334155;
            /* Affiche le curseur de clic au survol des libellés. */
            cursor: pointer;
        }

        input[type="checkbox"] {
            /* Fixe la largeur de chaque case à cocher. */
            width: 18px;
            /* Fixe la hauteur de chaque case à cocher. */
            height: 18px;
            /* Supprime la marge native autour des cases. */
            margin: 0;
            /* Colore la coche en violet lorsqu'elle est activée. */
            accent-color: #4f46e5;
        }

        .submit-buttons {
            display: flex;
            width: 100%;
            gap: 12px;
        }

        .submit-buttons button {
            flex: 1;
        }

        .submit-buttons button[hidden] {
            display: none;
        }

        .cancel-button {
            background: #64748b;
        }

        button,
        .top-button {
            /* Agrandit la zone cliquable à l'intérieur des boutons. */
            padding: 13px 18px;
            /* Supprime la bordure native des boutons. */
            border: 0;
            /* Arrondit les coins des boutons et du lien de retour. */
            border-radius: 12px;
            /* Applique le violet utilisé comme couleur principale du site. */
            background: #4f46e5;
            /* Affiche le texte des boutons en blanc. */
            color: #fff;
            /* Reprend la police de la page dans les boutons. */
            font: inherit;
            /* Met le texte des boutons en gras. */
            font-weight: 700;
            /* Retire le soulignement du lien de retour. */
            text-decoration: none;
            /* Affiche un curseur de clic au survol. */
            cursor: pointer;
            /* Ajoute une ombre violette sous les boutons. */
            box-shadow: 0 8px 18px rgba(79, 70, 229, 0.25);
            /* Rend fluides les changements de position et d'ombre au survol. */
            transition: transform 0.2s, box-shadow 0.2s;
        }

        button:hover,
        .top-button:hover {
            /* Remonte légèrement le bouton au survol. */
            transform: translateY(-2px);
            /* Renforce l'ombre au survol pour accentuer l'interactivité. */
            box-shadow: 0 12px 24px rgba(79, 70, 229, 0.35);
        }

        button:focus-visible,
        .top-button:focus-visible {
            /* Affiche un contour visible au clavier autour de l'élément actif. */
            outline: 3px solid #a5b4fc;
            /* Écarte le contour du bord du bouton pour le rendre lisible. */
            outline-offset: 3px;
        }

        .message {
            margin-top: 20px;
            padding: 13px;
            border-radius: 8px;
            font-size: 14px;
        }

        @media (max-width: 480px) {
            body {
                /* Réduit les marges intérieures de la page sur petit écran. */
                padding: 16px;
            }

            main {
                /* Réduit l'espace intérieur du panneau sur petit écran. */
                padding: 32px 22px;
            }
        }
    </style>
</head>
<body>
    <header class="top-bar">

        <a class="top-button" href="/settings/personnal">Paramètres enregistrés</a>
        <a class="top-button" href="/user">Retourner au menu principal</a>
        
    </header>

    <main>
        <p class="eyebrow">MemoMove</p>
        <h1>Paramètres de jeu</h1>

        <form action="/settings" method="POST">
            <div class="field">
                <label for="total_steps">Nombre total de pas dans la séquence</label>
                
                <input type="number" id="total_steps" name="total_steps" min="1" value="<?= htmlspecialchars($_POST["total_steps"] ?? "", ENT_QUOTES, "UTF-8") ?>" required>
            </div>

            <fieldset>
                <legend>Mouvements autorisés dans la séquence</legend>

                <label for="movement_left"><input type="checkbox" id="movement_left" name="movements[]" value="pas_gauche" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("pas_gauche", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Pas à gauche</label>
                <label for="movement_right"><input type="checkbox" id="movement_right" name="movements[]" value="pas_droite" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("pas_droite", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Pas à droite</label>
                <label for="movement_forward"><input type="checkbox" id="movement_forward" name="movements[]" value="pas_avant" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("pas_avant", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Pas en avant</label>
                <label for="movement_backward"><input type="checkbox" id="movement_backward" name="movements[]" value="pas_arriere" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("pas_arriere", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Pas en arrière</label>
                <label for="movement_left_arm"><input type="checkbox" id="movement_left_arm" name="movements[]" value="bras_gauche_leve" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("bras_gauche_leve", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Bras gauche levé</label>
                <label for="movement_right_arm"><input type="checkbox" id="movement_right_arm" name="movements[]" value="bras_droit_leve" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("bras_droit_leve", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Bras droit levé</label>
                <label for="movement_both_arms"><input type="checkbox" id="movement_both_arms" name="movements[]" value="deux_bras_leves" <?= $_SERVER["REQUEST_METHOD"] !== "POST" || in_array("deux_bras_leves", $_POST["movements"] ?? [], true) ? "checked" : "" ?>> Deux bras levés</label>
            </fieldset>

            <div class="field">
                <label for="first_round_time">Temps pour terminer le premier round (secondes)</label>
                <input type="number" id="first_round_time" name="first_round_time" min="1" value="<?= htmlspecialchars($_POST["first_round_time"] ?? "", ENT_QUOTES, "UTF-8") ?>" required>
            </div>

            <div class="field">
                <label for="time_added_per_round">Temps ajouté à chaque round (secondes)</label>
                <input type="number" id="time_added_per_round" name="time_added_per_round" min="0" value="<?= htmlspecialchars($_POST["time_added_per_round"] ?? "", ENT_QUOTES, "UTF-8") ?>" required>
            </div>
            
            <div class="field" id="setting-name-field" <?= $ask_for_name ? "" : "hidden" ?>>
                <label for="setting_name">Nom du paramétrage</label>
                <input type="text" id="setting_name" name="setting_name" maxlength="100" value="<?= htmlspecialchars($_POST["setting_name"] ?? "", ENT_QUOTES, "UTF-8") ?>" <?= $ask_for_name ? "required autofocus" : "" ?>>
            </div>

            <div class="submit-buttons">
                <?php if ($ask_for_name): ?>
                    <button class="cancel-button" type="submit" name="action" value="cancel">Annuler l'enregistrement</button>
                    <button type="submit" name="action" value="save">Enregistrer</button>
                <?php else: ?>
                    <button type="submit" name="action" value="apply" id="apply-settings-button">Appliquer</button>
                    <button type="submit" name="action" value="save" id="save-settings-button">Enregistrer</button>
                    <button class="cancel-button" type="button" id="cancel-save-button" hidden>Annuler l'enregistrement</button>
                <?php endif; ?>
            </div>

            <!-- Affiche le résultat juste sous les boutons du formulaire. -->
            <?php if ($message !== ""): ?>
                <div class="message <?= $message_type ?>">
                    <?= htmlspecialchars($message) ?>
                </div>
            <?php endif; ?>
        </form>
    </main>

    <script>
        // Repère le formulaire qui envoie les paramètres à la route /settings.
        const settingsForm = document.querySelector('form[action="/settings"]');
        // Repère le conteneur qui affiche le champ du nom.
        const nameField = document.getElementById("setting-name-field");
        // Repère le champ où l'utilisateur saisit le nom du paramétrage.
        const nameInput = document.getElementById("setting_name");
        // Repère le bouton qui déclenche l'enregistrement.
        const saveButton = document.getElementById("save-settings-button");
        const applyButton = document.getElementById("apply-settings-button");
        const cancelSaveButton = document.getElementById("cancel-save-button");

        // Continue seulement si les éléments nécessaires existent dans la page.
        if (settingsForm && nameField && nameInput && saveButton && applyButton && cancelSaveButton) {
            // Au premier clic sur « Enregistrer », affiche le champ du nom sans envoyer le formulaire.
            saveButton.addEventListener("click", (event) => {
                if (nameField.hidden) {
                    // Empêche le rechargement de la page à cette première étape.
                    event.preventDefault();

                    // Vérifie les autres champs obligatoires avant de demander le nom.
                    if (!settingsForm.reportValidity()) {
                        return;
                    }

                    // Affiche et rend obligatoire le champ du nom.
                    nameField.hidden = false;
                    nameInput.required = true;
                    // Masque « Appliquer » et affiche « Annuler l'enregistrement ».
                    applyButton.hidden = true;
                    cancelSaveButton.hidden = false;
                    // Place le curseur dans le champ puis fait défiler la page jusqu'à lui.
                    nameInput.focus({ preventScroll: true });
                    nameField.scrollIntoView({ behavior: "smooth", block: "center" });
                }
                // Au clic suivant sur « Enregistrer », le formulaire est envoyé normalement à PHP.
            });

            // Permet de revenir à l'état initial sans envoyer le formulaire.
            cancelSaveButton.addEventListener("click", () => {
                nameField.hidden = true;
                nameInput.required = false;
                nameInput.value = "";
                applyButton.hidden = false;
                cancelSaveButton.hidden = true;
            });
        }
    </script>
</body>
</html>
