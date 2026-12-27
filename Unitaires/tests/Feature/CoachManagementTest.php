<?php

namespace FitClubTests\Feature;

use App\Mail\CoachCredentialsMail;
use App\Models\Coach;
use App\Models\Specialty;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Mail;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — Gestion des coachs par l'admin.
 * Les e-mails réels sont simulés avec Mail::fake() (aucun envoi SMTP).
 */
class CoachManagementTest extends TestCase
{
    use RefreshDatabase;

    private User $admin;

    protected function setUp(): void
    {
        parent::setUp();
        Mail::fake();
        $this->admin = User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);
    }

    private function donneesCoach(array $surcharge = []): array
    {
        return array_merge([
            'name' => 'Nour Mefteh',
            'email_contact' => 'nour.perso@test.local',
            'experience' => 5,
            'disponibilite' => '1',
        ], $surcharge);
    }

    public function test_creation_coach_genere_les_identifiants_et_envoie_le_mail(): void
    {
        $specialty = Specialty::create(['nom' => 'Yoga']);

        $this->actingAs($this->admin)->post('/admin/coaches', $this->donneesCoach(['specialty_id' => $specialty->id]))
            ->assertRedirect(route('admin.coaches.index'))
            ->assertSessionHas('status')
            ->assertSessionHas('mail_preview');

        $user = User::where('email', 'nour.mefteh@fitclub.test')->firstOrFail();
        $this->assertSame('coach', $user->role);
        $this->assertSame('nour.perso@test.local', $user->email_contact);
        $this->assertDatabaseHas('coaches', [
            'user_id' => $user->id,
            'specialty_id' => $specialty->id,
            'experience' => 5,
            'disponibilite' => true,
        ]);
        Mail::assertSent(CoachCredentialsMail::class, fn ($mail) => $mail->hasTo('nour.perso@test.local')
            && $mail->email === 'nour.mefteh@fitclub.test');
        $this->assertDatabaseHas('mail_messages', ['destinataire' => 'nour.perso@test.local', 'statut' => 'envoye']);
    }

    public function test_creation_coach_avec_identifiant_et_mot_de_passe_explicites(): void
    {
        $this->actingAs($this->admin)->post('/admin/coaches', $this->donneesCoach([
            'name' => 'Karim Ben Salah',
            'email' => 'karim@fitclub.test',
            'password' => 'MotDePasse1',
            'telephone' => '23 456 789',
        ]))->assertRedirect(route('admin.coaches.index'));

        $user = User::where('email', 'karim@fitclub.test')->firstOrFail();
        $this->assertTrue(Hash::check('MotDePasse1', $user->getAttributes()['password']));
        $this->assertSame('+21623456789', $user->telephone);
    }

    public function test_creation_coach_refuse_email_deja_utilise(): void
    {
        User::factory()->create(['email' => 'karim@fitclub.test']);

        $this->actingAs($this->admin)->from('/admin/coaches/create')->post('/admin/coaches', $this->donneesCoach([
            'email' => 'karim@fitclub.test',
        ]))->assertSessionHasErrors('email');

        $this->assertSame(1, User::where('email', 'karim@fitclub.test')->count());
        Mail::assertNothingSent();
    }

    public function test_creation_coach_validation_des_champs(): void
    {
        $this->actingAs($this->admin)->from('/admin/coaches/create')->post('/admin/coaches', [
            'name' => '',
            'email_contact' => 'pas-un-email',
            'email' => 'pas-un-email',
            'password' => 'abc', // < 8 caractères
            'experience' => -1,
            'specialty_id' => 99999,
        ])->assertSessionHasErrors(['name', 'email_contact', 'email', 'password', 'experience', 'specialty_id']);

        Mail::assertNothingSent();
    }

    /**
     * Valeurs limites : expérience 0 acceptée, -1 refusée.
     */
    public function test_valeurs_limites_experience(): void
    {
        $this->actingAs($this->admin)->from('/admin/coaches/create')->post('/admin/coaches', $this->donneesCoach([
            'email_contact' => 'zero@test.local',
            'experience' => -1,
        ]))->assertSessionHasErrors('experience');

        $this->actingAs($this->admin)->post('/admin/coaches', $this->donneesCoach([
            'name' => 'Débutant',
            'email_contact' => 'zero@test.local',
            'experience' => 0,
        ]))->assertRedirect(route('admin.coaches.index'));

        $this->assertDatabaseHas('coaches', ['experience' => 0]);
    }

    public function test_admin_modifie_un_coach(): void
    {
        $user = User::factory()->create(['role' => 'coach', 'email' => 'coach@fitclub.test', 'email_contact' => 'old@test.local', 'password' => 'Coach12345*']);
        $coach = Coach::create(['user_id' => $user->id, 'experience' => 2, 'disponibilite' => true]);

        $this->actingAs($this->admin)->put("/admin/coaches/{$coach->id}", $this->donneesCoach([
            'name' => 'Sarah Ben Ali',
            'email' => 'coach@fitclub.test',
            'email_contact' => 'new@test.local',
            'experience' => 7,
            'disponibilite' => '0',
        ]))->assertRedirect(route('admin.coaches.index'))
            ->assertSessionHas('status', 'Coach mis à jour.');

        $this->assertDatabaseHas('users', ['id' => $user->id, 'name' => 'Sarah Ben Ali', 'email_contact' => 'new@test.local']);
        $this->assertDatabaseHas('coaches', ['id' => $coach->id, 'experience' => 7, 'disponibilite' => false]);
        // La mise à jour d'un coach existant ne renvoie pas de mail.
        Mail::assertNothingSent();
    }

    public function test_renvoyer_identifiants_regenere_le_mot_de_passe_et_envoie_un_mail(): void
    {
        $user = User::factory()->create(['role' => 'coach', 'email' => 'coach@fitclub.test', 'email_contact' => 'coach.perso@test.local', 'password' => 'Ancien12345']);
        $coach = Coach::create(['user_id' => $user->id, 'experience' => 2, 'disponibilite' => true]);

        $this->actingAs($this->admin)->from('/admin/coaches')
            ->post("/admin/coaches/{$coach->id}/renvoyer")
            ->assertRedirect('/admin/coaches')
            ->assertSessionHas('mail_preview');

        $user->refresh();
        $this->assertFalse(Hash::check('Ancien12345', $user->getAttributes()['password']));
        Mail::assertSent(CoachCredentialsMail::class, fn ($mail) => $mail->hasTo('coach.perso@test.local'));
    }

    public function test_admin_supprime_un_coach(): void
    {
        $user = User::factory()->create(['role' => 'coach', 'password' => 'Coach12345*']);
        $coach = Coach::create(['user_id' => $user->id, 'experience' => 2, 'disponibilite' => true]);

        $this->actingAs($this->admin)->delete("/admin/coaches/{$coach->id}")
            ->assertRedirect(route('admin.coaches.index'))
            ->assertSessionHas('status', 'Coach supprimé.');

        $this->assertDatabaseMissing('coaches', ['id' => $coach->id]);
    }
}
