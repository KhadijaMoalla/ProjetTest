<?php

namespace FitClubTests\Feature;

use App\Models\Coach;
use App\Models\Member;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — Technique : Boîte noire (matrice de contrôle d'accès).
 * Vérifie le middleware « role » : invité -> /login, mauvais rôle -> 403, bon rôle -> 200.
 */
class AccessControlTest extends TestCase
{
    use RefreshDatabase;

    private function admin(): User
    {
        return User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);
    }

    private function coach(): User
    {
        $user = User::factory()->create(['role' => 'coach', 'password' => 'Coach12345*']);
        Coach::create(['user_id' => $user->id, 'experience' => 3, 'disponibilite' => true]);

        return $user;
    }

    private function member(): User
    {
        $user = User::factory()->create(['role' => 'member', 'password' => 'Membre12345*']);
        Member::create(['user_id' => $user->id, 'date_inscription' => now(), 'statut' => 'actif']);

        return $user;
    }

    public static function routesProtegees(): array
    {
        return [
            'dashboard' => ['/dashboard'],
            'admin spécialités' => ['/admin/specialties'],
            'admin adhérents' => ['/admin/members'],
            'admin coachs' => ['/admin/coaches'],
            'admin séances' => ['/admin/sessions'],
            'admin plannings' => ['/admin/plannings'],
            'admin réservations' => ['/admin/reservations'],
            'admin paiements' => ['/admin/payments'],
            'coach séances' => ['/coach/seances'],
            'coach planning' => ['/coach/planning'],
            'adhérent planning' => ['/planning'],
            'adhérent abonnements' => ['/mon-espace/abonnements'],
            'adhérent planning perso' => ['/mon-espace/planning'],
            'adhérent paiements' => ['/mon-espace/paiements'],
        ];
    }

    #[DataProvider('routesProtegees')]
    public function test_invite_redirige_vers_login(string $uri): void
    {
        $this->get($uri)->assertRedirect('/login');
    }

    public static function routesAdmin(): array
    {
        return [
            ['/admin/specialties'],
            ['/admin/members'],
            ['/admin/coaches'],
            ['/admin/subscriptions'],
            ['/admin/member-subscriptions'],
            ['/admin/payments'],
            ['/admin/sessions'],
            ['/admin/plannings'],
            ['/admin/reservations'],
            ['/admin/emails'],
        ];
    }

    #[DataProvider('routesAdmin')]
    public function test_member_interdit_sur_admin(string $uri): void
    {
        $this->actingAs($this->member())->get($uri)->assertForbidden();
    }

    #[DataProvider('routesAdmin')]
    public function test_coach_interdit_sur_admin(string $uri): void
    {
        $this->actingAs($this->coach())->get($uri)->assertForbidden();
    }

    #[DataProvider('routesAdmin')]
    public function test_admin_autorise_sur_admin(string $uri): void
    {
        $this->actingAs($this->admin())->get($uri)->assertOk();
    }

    public function test_member_interdit_sur_espace_coach(): void
    {
        $user = $this->member();
        $this->actingAs($user)->get('/coach/seances')->assertForbidden();
        $this->actingAs($user)->get('/coach/planning')->assertForbidden();
    }

    public function test_coach_interdit_sur_espace_member(): void
    {
        $user = $this->coach();
        $this->actingAs($user)->get('/planning')->assertForbidden();
        $this->actingAs($user)->get('/mon-espace/abonnements')->assertForbidden();
        $this->actingAs($user)->get('/mon-espace/paiements')->assertForbidden();
    }

    public function test_admin_interdit_sur_espaces_coach_et_member(): void
    {
        $user = $this->admin();
        $this->actingAs($user)->get('/coach/seances')->assertForbidden();
        $this->actingAs($user)->get('/planning')->assertForbidden();
    }

    public function test_coach_autorise_sur_espace_coach(): void
    {
        $user = $this->coach();
        $this->actingAs($user)->get('/coach/seances')->assertOk();
        $this->actingAs($user)->get('/coach/planning')->assertOk();
    }

    public function test_member_autorise_sur_espace_member(): void
    {
        $user = $this->member();
        $this->actingAs($user)->get('/planning')->assertOk();
        $this->actingAs($user)->get('/mon-espace/abonnements')->assertOk();
        $this->actingAs($user)->get('/mon-espace/planning')->assertOk();
        $this->actingAs($user)->get('/mon-espace/paiements')->assertOk();
    }

    public function test_profil_accessible_a_tous_les_roles(): void
    {
        $this->actingAs($this->admin())->get('/profil')->assertOk();
        $this->actingAs($this->coach())->get('/profil')->assertOk();
        $this->actingAs($this->member())->get('/profil')->assertOk();
    }
}
