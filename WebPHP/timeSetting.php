


<?php
// Ces variables contiennent le message à afficher après le traitement du formulaire.
$message = "";
$message_type = "";

// Le traitement ne se lance que si la page a été appelée avec un formulaire envoyé en POST.
if ($_SERVER["REQUEST_METHOD"] === "POST") {

    // Récupère « duration » et vérifie que sa valeur est un entier.
    $duration = filter_input(INPUT_POST, "duration", FILTER_VALIDATE_INT);

    // Accepte uniquement une durée entière comprise entre 1 et 600 secondes.
    if ($duration !== false && $duration !== null
        && $duration > 0 && $duration <= 600) {

        // Prépare les données qui seront converties en JSON.
        $settings = ["duration" => $duration];
        // Formate le JSON pour qu'il reste lisible dans le fichier.
        $json = json_encode($settings, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE);
        // Construit le chemin vers le fichier depuis le dossier de ce script.
        $file = __DIR__ . "/data/game_setting.json";

        // Écrit le fichier en empêchant deux écritures simultanées de se mélanger.
        if ($json !== false && file_put_contents($file, $json, LOCK_EX) !== false) {
            // Confirme l'enregistrement seulement si l'écriture a réussi.
            $message = "Durée enregistrée : $duration secondes.";
            $message_type = "success";
        } else {
            // Signale un échec de conversion JSON ou d'écriture du fichier.
            $message = "Impossible d'enregistrer la configuration.";
            $message_type = "error";
        }

    } else {
        // Informe l'utilisateur si la valeur reçue est absente, invalide ou hors limites.
        $message = "Durée invalide. Choisissez entre 1 et 600 secondes.";
        $message_type = "error";
    }
}
?>

<!DOCTYPE html>
<html lang="fr">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Configuration du jeu</title>

    <style>
        /* Inclut bordures et marges dans les dimensions calculées des éléments. */
        * {
            box-sizing: border-box;
        }

        /* Centre la carte et définit le fond général de la page. */
        body {
            margin: 0;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            background: linear-gradient(135deg, #172554, #312e81);
            font-family: Arial, sans-serif;
            color: #1e293b;
        }

        /* Présente le formulaire dans une carte centrée et légèrement ombrée. */
        .container {
            width: 90%;
            max-width: 430px;
            background: white;
            padding: 35px;
            border-radius: 18px;
            box-shadow: 0 15px 40px rgba(0, 0, 0, 0.25);
        }

        /* Règle la hiérarchie visuelle du titre et du texte d'introduction. */
        h1 {
            margin-top: 0;
            margin-bottom: 10px;
            font-size: 26px;
        }

        .subtitle {
            color: #64748b;
            margin-bottom: 30px;
        }

        /* Affiche le libellé au-dessus du champ et le met en évidence. */
        label {
            display: block;
            margin-bottom: 10px;
            font-weight: bold;
        }

        /* Agrandit le champ pour le rendre plus lisible et facile à utiliser. */
        input {
            width: 100%;
            padding: 13px;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            font-size: 16px;
            margin-bottom: 20px;
        }

        /* Signale visuellement le champ actuellement sélectionné. */
        input:focus {
            outline: none;
            border-color: #4f46e5;
            box-shadow: 0 0 0 3px #c7d2fe;
        }

        /* Donne au bouton principal une apparence et un état interactif. */
        button {
            width: 100%;
            padding: 14px;
            background: #4f46e5;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: background 0.2s;
        }

        button:hover {
            background: #3730a3;
        }

        /* Style commun aux messages de résultat du formulaire. */
        .message {
            margin-top: 20px;
            padding: 13px;
            border-radius: 8px;
            font-size: 14px;
        }

        /* Couleurs du message affiché après un enregistrement réussi. */
        .success {
            background: #dcfce7;
            color: #166534;
        }

        /* Couleurs du message affiché lorsqu'une erreur survient. */
        .error {
            background: #fee2e2;
            color: #991b1b;
        }

        /* Bouton de changement de thème */

        .theme-button {
            width: auto;
            padding: 8px 12px;
            margin-bottom: 20px;
            background: #e2e8f0;
            color: #1e293b;
            font-size: 13px;
        }

        .theme-button:hover {
            background: #cbd5e1;
        }

        /* Thème sombre */

        body.dark {
            background: linear-gradient(135deg, #020617, #1e1b4b);
        }

        .dark .container {
            background: #1e293b;
            color: #f1f5f9;
        }

        .dark .subtitle {
            color: #94a3b8;
        }

        .dark input {
            background: #334155;
            border-color: #475569;
            color: white;
        }

        .dark .theme-button {
            background: #475569;
            color: white;
        }

        .dark .theme-button:hover {
            background: #64748b;
        }

    </style>
</head>

<body>

    <!-- Conteneur principal de la page. -->
    <div class="container">

        <!-- Ce bouton est piloté par le script pour basculer entre les thèmes. -->
        <button type="button" id="themeToggle" class="theme-button">Thème sombre</button>

        <h1>Configuration du jeu</h1>

        <p class="subtitle">
            Personnalisez votre prochaine partie.
        </p>

        <!-- Le formulaire renvoie les données à cette même page avec la méthode POST. -->
        <form method="POST">

            <label for="duration">
                Durée de la partie (secondes)
            </label>

            <!-- Le nom « duration » associe ce champ à la lecture PHP du même nom.
                 Sa valeur est réaffichée après envoi et échappée pour éviter l'injection HTML. -->
            <input
                type="number"
                id="duration"
                name="duration"
                value="<?= htmlspecialchars($_POST["duration"] ?? "60") ?>"
                required
            >

            <button type="submit">
                Enregistrer la configuration
            </button>

        </form>

        <!-- N'affiche cette zone que si le traitement a produit un message. -->
        <?php if ($message !== ""): ?>

            <!-- La classe indique le style du message : succès ou erreur. -->
            <div class="message <?= $message_type ?>">
                <!-- Échappe le texte avant de l'insérer dans la page HTML. -->
                <?= htmlspecialchars($message) ?>
            </div>

        <?php endif; ?>

    </div>

    <script>
    // Récupère le bouton qui permet de changer le thème.
    const button = document.getElementById("themeToggle");

    // Récupération du thème sauvegardé
    let darkMode = localStorage.getItem("darkMode") === "true";

    // Applique le thème choisi et adapte le texte du bouton.
    function updateTheme() {
        document.body.classList.toggle("dark", darkMode);

        button.textContent = darkMode
            ? "Thème clair"
            : "Thème sombre";
    }

    // Initialisation
    updateTheme();

    // Changement de thème
    button.addEventListener("click", () => {
        // Inverse le thème actuellement actif.
        darkMode = !darkMode;

        // Mémorise le choix dans le navigateur pour la prochaine visite.
        localStorage.setItem("darkMode", darkMode);

        updateTheme();
    });
</script>

</body>
</html>
