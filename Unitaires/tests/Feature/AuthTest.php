<?php

namespace FitClubTests\Feature;

use App\Models\Member;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — Technique : Boîte noire (partitions d'équivalence + valeurs limites)
 * sur l'authentification : inscription, connexion, déconnexion.
 */
class AuthTest extends TestCase
{
    use RefreshDatabase;

    public function test_page_d_accueil_accessible(): void
    {
        $this->get('/')->assertOk()->assertSee('FitClub');
    }

    public function test_page_de_connexion_accessible(): void
    {
        $this->get('/login')->assertOk()->assertSee('Connexion');
    }

    public function test_register_valide_cree_un_member_et_connecte(): void
    {
        $this->post('/register', [
            'name' => 'Nouveau Adhérent',
            'email' => 'nouveau@fitclub.test',
            'password' => 'Passe1234',
            'password_confirmation' => 'Passe1234',
        ])->assertRedirect(route('dashboard'));

        $this->assertAuthenticated();
        $user = User::where('email', 'nouveau@fitclub.test')->firstOrFail();
        $this->assertSame('member', $user->role);
        $this->assertDatabaseHas('members', ['user_id' => $user->id, 'statut' => 'actif']);
        $this->assertTrue(Hash::check('Passe1234', $user->getAttributes()['password']));
    }

    public function test_register_refuse_un_email_deja_utilise(): void
    {
        User::factory()->create(['email' => 'existe@fitclub.test']);

        $this->from('/register')->post('/register', [
            'name' => 'Doublon',
            'email' => 'existe@fitclub.test',
            'password' => 'Passe1234',
            'password_confirmation' => 'Passe1234',
        ])->assertRedirect('/register')->assertSessionHasErrors('email');

        $this->assertGuest();
        $this->assertSame(1, User::where('email', 'existe@fitclub.test')->count());
    }

    /**
     * Valeurs limites du mot de passe : 7 caractères refusé, 8 accepté.
     */
    public function test_register_longueur_minimale_du_mot_de_passe(): void
    {
        $this->from('/register')->post('/register', [
            'name' => 'Court',
            'email' => 'court@fitclub.test',
            'password' => 'Passe12', // 7 caractères
            'password_confirmation' => 'Passe12',
        ])->assertSessionHasErrors('password');
        $this->assertGuest();

        $this->post('/register', [
            'name' => 'Limite',
            'email' => 'limite@fitclub.test',
            'password' => 'Passe123', // 8 caractères : limite basse acceptée
            'password_confirmation' => 'Passe123',
        ])->assertRedirect(route('dashboard'));
        $this->assertAuthenticated();
    }

    public function test_register_exige_la_confirmation_du_mot_de_passe(): void
    {
        $this->from('/register')->post('/register', [
            'name' => 'Confirmation',
            'email' => 'confirmation@fitclub.test',
            'password' => 'Passe1234',
            'password_confirmation' => 'Autre1234',
        ])->assertSessionHasErrors('password');
        $this->assertGuest();
    }

    public function test_register_refuse_un_email_invalide(): void
    {
        $this->from('/register')->post('/register', [
            'name' => 'Bad Email',
            'email' => 'pas-un-email',
            'password' => 'Passe1234',
            'password_confirmation' => 'Passe1234',
        ])->assertSessionHasErrors('email');
        $this->assertGuest();
    }

    public function test_login_valide_redirige_vers_le_tableau_de_bord(): void
    {
        $user = User::factory()->create(['email' => 'admin@fitclub.test', 'role' => 'admin', 'password' => 'Admin12345*']);

        $this->post('/login', ['email' => 'admin@fitclub.test', 'password' => 'Admin12345*'])
            ->assertRedirect(route('dashboard'));

        $this->assertAuthenticatedAs($user);
        $this->get('/dashboard')->assertOk()->assertSee('Espace administration');
    }

    public function test_login_mauvais_mot_de_passe_refuse(): void
    {
        User::factory()->create(['email' => 'admin@fitclub.test', 'role' => 'admin', 'password' => 'Admin12345*']);

        $this->from('/login')->post('/login', ['email' => 'admin@fitclub.test', 'password' => 'Mauvais123'])
            ->assertRedirect('/login')
            ->assertSessionHasErrors('email');

        $this->assertGuest();
    }

    public function test_login_email_inconnu_refuse_avec_le_meme_message(): void
    {
        $this->from('/login')->post('/login', ['email' => 'inconnu@fitclub.test', 'password' => 'Admin12345*'])
            ->assertSessionHasErrors(['email' => 'Identifiants invalides.']);
        $this->assertGuest();
    }

    public function test_login_email_invalide_refuse(): void
    {
        $this->from('/login')->post('/login', ['email' => 'pas-un-email', 'password' => 'Admin12345*'])
            ->assertSessionHasErrors('email');
        $this->assertGuest();
    }

    public function test_invite_redirige_vers_login(): void
    {
        $this->get('/dashboard')->assertRedirect('/login');
    }

    public function test_logout_deconnecte_et_redirige_vers_accueil(): void
    {
        $user = User::factory()->create(['role' => 'member']);
        Member::create(['user_id' => $user->id, 'date_inscription' => now(), 'statut' => 'actif']);

        $this->actingAs($user)->post('/logout')->assertRedirect(route('home'));
        $this->assertGuest();
    }
}
