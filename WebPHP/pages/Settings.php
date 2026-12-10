<?php
session_start();
if(empty($_SESSION['logged_in']))
{
    header('/login');
    exit;
}

$message = "";


// condition vraie quand l'utilisateur soumet ses paramètres

if ($_SERVER["REQUEST_METHOD"] === "POST") {

    // on récupère les paramètre renseigné par l'utilisateur
    // On choisit d'abord la valeur reçue ou sa valeur par défaut, puis on convertit le résultat en entier.
    // Ainsi, si une clé POST manque, ?? fournit le défaut avant que PHP ne tente d'accéder à cette clé.
    $step_number = (int) ($_POST["total_steps"] ?? 0);
    $first_round_time = (int) ($_POST["first_round_time"] ?? 5);
    $time_added_per_round = (int) ($_POST["time_added_per_round"] ?? 2);

    $movements = $_POST['movements'] ?? [];

    $settings = ["total_steps" => $step_number, 
                "first_round_time" => $first_round_time,
                "time_added_per_round" => $time_added_per_round,
                ];

    if($movements != []){

        $settings["movements"] = $movements;
    }
    
    
    $json = json_encode($settings, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);
        // Construit le chemin vers le fichier depuis le dossier de ce script.
        $file = dirname(__DIR__) . "/data/effective_game_setting.json";

    // Écrit le fichier en empêchant deux écritures simultanées de se mélanger.
    if ($json !== false && file_put_contents($file, $json, LOCK_EX) !== false) {
        // Confirme l'enregistrement seulement si l'écriture a réussi.
        $message = "Paramètres enregistrés";
        $message_type = "success";
     } 
    else {
        // Signale un échec de conversion JSON ou d'écriture du fichier.
        $message = "Impossible d'enregistrer la configuration.";
        $message_type = "error";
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

        .field label,
        legend {
            /* Rend les libellés de champs et de groupe plus visibles. */
            font-weight: 650;
        }

        input[type="number"] {
            /* Étire les champs numériques sur toute la largeur disponible. */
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

        input[type="number"]:focus {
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

        <a class="top-button" href="/user">Paramètres enregistrés</a>
        <a class="top-button" href="/user">Retourner au menu principal</a>
        
    </header>

    <main>
        <p class="eyebrow">MemoMove</p>
        <h1>Paramètres de jeu</h1>

        <form action="/settings" method="POST">
            <div class="field">
                <label for="total_steps">Nombre total de pas dans la séquence</label>
                <input type="number" id="total_steps" name="total_steps" min="1" required>
            </div>

            <fieldset>
                <legend>Mouvements autorisés dans la séquence</legend>

                <label for="movement_left"><input type="checkbox" id="movement_left" name="movements[]" value="pas_gauche" checked> Pas à gauche</label>
                <label for="movement_right"><input type="checkbox" id="movement_right" name="movements[]" value="pas_droite" checked> Pas à droite</label>
                <label for="movement_forward"><input type="checkbox" id="movement_forward" name="movements[]" value="pas_avant" checked> Pas en avant</label>
                <label for="movement_backward"><input type="checkbox" id="movement_backward" name="movements[]" value="pas_arriere" checked> Pas en arrière</label>
                <label for="movement_left_arm"><input type="checkbox" id="movement_left_arm" name="movements[]" value="bras_gauche_leve" checked> Bras gauche levé</label>
                <label for="movement_right_arm"><input type="checkbox" id="movement_right_arm" name="movements[]" value="bras_droit_leve" checked> Bras droit levé</label>
                <label for="movement_both_arms"><input type="checkbox" id="movement_both_arms" name="movements[]" value="deux_bras_leves" checked> Deux bras levés</label>
            </fieldset>

            <div class="field">
                <label for="first_round_time">Temps pour terminer le premier round (secondes)</label>
                <input type="number" id="first_round_time" name="first_round_time" min="1" required>
            </div>

            <div class="field">
                <label for="time_added_per_round">Temps ajouté à chaque round (secondes)</label>
                <input type="number" id="time_added_per_round" name="time_added_per_round" min="0" required>
            </div>
            
            <div class="submit-buttons">
                <button type="submit">Appliquer</button>
                <button type="submit">Enregistrer</button>
            </div>
        </form>
    </main>
    <!-- N'affiche cette zone que si le traitement a produit un message. -->
    <?php if ($message !== ""): ?>

        <!-- La classe indique le style du message : succès ou erreur. -->
        <div class="message <?= $message_type ?>">
            <!-- Échappe le texte avant de l'insérer dans la page HTML. -->
            <?= htmlspecialchars($message) ?>
        </div>

    <?php endif; ?>
</body>
</html>
