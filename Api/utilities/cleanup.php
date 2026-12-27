<?php
/**
 * Nettoyage des donnees de test (prefixe QA-) dans la base MySQL FitClub.
 * Appele par conftest.py avant et apres la campagne de tests d'API.
 * Usage : php cleanup.php <host> <base> <user> <password>
 */
$host = $argv[1] ?? '127.0.0.1';
$base = $argv[2] ?? 'fitclub';
$user = $argv[3] ?? 'root';
$pass = $argv[4] ?? '';

try {
    $pdo = new PDO("mysql:host=$host;dbname=$base;charset=utf8mb4", $user, $pass, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    ]);

    // 1. E-mails de test (table sans cle etrangere)
    $pdo->exec("DELETE FROM mail_messages WHERE destinataire LIKE 'qa.%@test.local' OR destinataire LIKE 'qa.%@fitclub.test'");

    // 2. Comptes QA : les suppressions en cascade nettoient members, coaches,
    //    member_subscriptions, payments, seances, plannings et reservations lies.
    $pdo->exec("DELETE FROM users WHERE email LIKE 'qa.%@fitclub.test'");

    // 3. Seances creees par l'admin pour les tests (coach de demonstration).
    $pdo->exec("DELETE FROM seances WHERE titre LIKE 'QA-%'");

    // 3 bis. Adherent orphelin cree par le test CRUD (sans compte utilisateur).
    $pdo->exec("DELETE FROM members WHERE user_id IS NULL AND statut = 'inactif' AND date_inscription = '2026-01-15'");

    // 4. Formules et specialites de test (nom ou description prefixes QA-).
    $pdo->exec("DELETE FROM subscriptions WHERE nom LIKE 'QA-%' OR description LIKE 'QA-%'");
    $pdo->exec("DELETE FROM specialties WHERE nom LIKE 'QA-%' OR description LIKE 'QA-%'");

    echo "Nettoyage QA termine." . PHP_EOL;
} catch (Throwable $e) {
    fwrite(STDERR, "Erreur nettoyage : " . $e->getMessage() . PHP_EOL);
    exit(1);
}
