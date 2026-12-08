
<!DOCTYPE html>
<html lang="fr">
    
<body>

    <form method="POST">
        <label>Durée de la partie :</label>

        <input type="number" name="duration" value="60">

        <button type="submit">Enregistrer</button>
    </form>

    <?php
    if ($_SERVER["REQUEST_METHOD"] === "POST") {

        $duration = (int) $_POST["duration"];

        if ($duration > 0 && $duration <= 600) {
            echo "<p>Durée enregistrée : "
                . htmlspecialchars((string)$duration)
                . " secondes</p>";
        } else {
            echo "<p>Durée invalide !</p>";
        }
    }
    ?>

</body>
</html>
