<?php

namespace FitClubTests\Unit;

use App\Models\User;
use Illuminate\Support\Facades\Hash;
use Tests\TestCase;

/**
 * Niveau : Unitaire — Technique : Boîte noire (partitions d'équivalence)
 * sur le modèle User : rôles, hachage du mot de passe, champs cachés.
 * Exigences couvertes : gestion des rôles (admin / coach / member).
 */
class UserRoleTest extends TestCase
{
    private function user(string $role): User
    {
        return User::factory()->make(['role' => $role]);
    }

    public function test_admin_role_helpers(): void
    {
        $user = $this->user('admin');
        $this->assertTrue($user->isAdmin());
        $this->assertFalse($user->isCoach());
        $this->assertFalse($user->isMember());
    }

    public function test_coach_role_helpers(): void
    {
        $user = $this->user('coach');
        $this->assertFalse($user->isAdmin());
        $this->assertTrue($user->isCoach());
        $this->assertFalse($user->isMember());
    }

    public function test_member_role_helpers(): void
    {
        $user = $this->user('member');
        $this->assertFalse($user->isAdmin());
        $this->assertFalse($user->isCoach());
        $this->assertTrue($user->isMember());
    }

    public function test_role_inconnu_n_accorde_aucun_droit(): void
    {
        // Partition invalide : un rôle non prévu ne doit ouvrir aucun espace.
        $user = $this->user('invite');
        $this->assertFalse($user->isAdmin());
        $this->assertFalse($user->isCoach());
        $this->assertFalse($user->isMember());
    }

    public function test_mot_de_passe_est_hache_a_l_affectation(): void
    {
        $user = new User(['password' => 'Secret123']);
        $this->assertNotSame('Secret123', $user->getAttributes()['password']);
        $this->assertTrue(Hash::check('Secret123', $user->getAttributes()['password']));
    }

    public function test_mot_de_passe_et_remember_token_caches(): void
    {
        $user = new User(['name' => 'Test', 'email' => 'test@fitclub.test', 'password' => 'Secret123', 'remember_token' => 'abc']);
        $tableau = $user->toArray();
        $this->assertArrayNotHasKey('password', $tableau);
        $this->assertArrayNotHasKey('remember_token', $tableau);
    }

    public function test_champs_fillable_attendus(): void
    {
        $user = new User();
        $fillable = $user->getFillable();
        foreach (['name', 'email', 'email_contact', 'telephone', 'role', 'password'] as $champ) {
            $this->assertContains($champ, $fillable, "Le champ $champ doit être fillable.");
        }
    }
}
