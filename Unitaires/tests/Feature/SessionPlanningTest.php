<?php

namespace FitClubTests\Feature;

use App\Models\Coach;
use App\Models\Planning;
use App\Models\Session as Seance;
use App\Models\Specialty;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — Séances et planning (admin + coach).
 * Techniques : partitions d'équivalence + valeurs limites (capacité, durée, horaires).
 */
class SessionPlanningTest extends TestCase
{
    use RefreshDatabase;

    private User $admin;
    private Coach $coach;

    protected function setUp(): void
    {
        parent::setUp();

        $this->admin = User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);

        $coachUser = User::factory()->create(['role' => 'coach', 'password' => 'Coach12345*']);
        $this->coach = Coach::create([
            'user_id' => $coachUser->id,
            'specialty_id' => Specialty::create(['nom' => 'Musculation'])->id,
            'experience' => 4,
            'disponibilite' => true,
        ]);
    }

    private function donneesSeance(array $surcharge = []): array
    {
        return array_merge([
            'coach_id' => $this->coach->id,
            'titre' => 'CrossFit WOD',
            'type' => 'collectif',
            'description' => 'Séance intense',
            'capacite' => 20,
            'duree_minutes' => 45,
        ], $surcharge);
    }

    private function donneesPlanning(Seance $seance, array $surcharge = []): array
    {
        return array_merge([
            'session_id' => $seance->id,
            'date_seance' => now()->addDays(3)->toDateString(),
            'heure_debut' => '18:00',
            'heure_fin' => '19:00',
            'salle' => 'Salle A',
        ], $surcharge);
    }

    public function test_admin_cree_une_seance(): void
    {
        $this->actingAs($this->admin)->post('/admin/sessions', $this->donneesSeance())
            ->assertRedirect(route('admin.sessions.index'))
            ->assertSessionHas('status', 'Séance créée avec succès.');

        $this->assertDatabaseHas('seances', ['titre' => 'CrossFit WOD', 'coach_id' => $this->coach->id, 'capacite' => 20]);
    }

    public function test_seance_exige_les_champs_obligatoires(): void
    {
        $this->actingAs($this->admin)->from('/admin/sessions/create')
            ->post('/admin/sessions', ['coach_id' => '', 'titre' => '', 'type' => '', 'capacite' => '', 'duree_minutes' => ''])
            ->assertSessionHasErrors(['coach_id', 'titre', 'type', 'capacite', 'duree_minutes']);
        $this->assertDatabaseCount('seances', 0);
    }

    /**
     * Valeurs limites : capacité et durée minimales à 1, 0 refusé.
     */
    public function test_valeurs_limites_capacite_et_duree(): void
    {
        $admin = $this->admin;

        $this->actingAs($admin)->from('/admin/sessions/create')
            ->post('/admin/sessions', $this->donneesSeance(['capacite' => 0, 'duree_minutes' => 0]))
            ->assertSessionHasErrors(['capacite', 'duree_minutes']);
        $this->assertDatabaseCount('seances', 0);

        $this->actingAs($admin)->post('/admin/sessions', $this->donneesSeance(['capacite' => 1, 'duree_minutes' => 1]))
            ->assertRedirect(route('admin.sessions.index'));
        $this->assertDatabaseHas('seances', ['capacite' => 1, 'duree_minutes' => 1]);
    }

    public function test_seance_refuse_un_coach_inexistant(): void
    {
        $this->actingAs($this->admin)->from('/admin/sessions/create')
            ->post('/admin/sessions', $this->donneesSeance(['coach_id' => 99999]))
            ->assertSessionHasErrors('coach_id');
    }

    public function test_admin_cree_un_planning(): void
    {
        $seance = Seance::create($this->donneesSeance());

        $this->actingAs($this->admin)->post('/admin/plannings', $this->donneesPlanning($seance))
            ->assertRedirect(route('admin.plannings.index'))
            ->assertSessionHas('status', 'Planning créé avec succès.');

        $this->assertDatabaseHas('plannings', ['session_id' => $seance->id, 'salle' => 'Salle A', 'heure_debut' => '18:00']);
    }

    /**
     * Valeurs limites : heure_fin = heure_debut refusée, heure_fin < heure_debut refusée,
     * heure_fin = heure_debut + 1 minute acceptée.
     */
    public function test_valeurs_limites_heure_de_fin(): void
    {
        $seance = Seance::create($this->donneesSeance());
        $admin = $this->admin;

        $this->actingAs($admin)->from('/admin/plannings/create')
            ->post('/admin/plannings', $this->donneesPlanning($seance, ['heure_fin' => '18:00']))
            ->assertSessionHasErrors('heure_fin');

        $this->actingAs($admin)->from('/admin/plannings/create')
            ->post('/admin/plannings', $this->donneesPlanning($seance, ['heure_fin' => '17:59']))
            ->assertSessionHasErrors('heure_fin');

        $this->actingAs($admin)->post('/admin/plannings', $this->donneesPlanning($seance, ['heure_fin' => '18:01']))
            ->assertRedirect(route('admin.plannings.index'));
        $this->assertDatabaseCount('plannings', 1);
    }

    public function test_planning_exige_salle_et_format_horaire(): void
    {
        $seance = Seance::create($this->donneesSeance());

        $this->actingAs($this->admin)->from('/admin/plannings/create')
            ->post('/admin/plannings', $this->donneesPlanning($seance, ['salle' => '', 'heure_debut' => '8h']))
            ->assertSessionHasErrors(['salle', 'heure_debut']);
    }

    public function test_admin_modifie_et_supprime_un_planning(): void
    {
        $seance = Seance::create($this->donneesSeance());
        $planning = Planning::create($this->donneesPlanning($seance));

        $this->actingAs($this->admin)->put("/admin/plannings/{$planning->id}", $this->donneesPlanning($seance, ['salle' => 'Salle B']))
            ->assertRedirect(route('admin.plannings.index'));
        $this->assertDatabaseHas('plannings', ['id' => $planning->id, 'salle' => 'Salle B']);

        $this->actingAs($this->admin)->delete("/admin/plannings/{$planning->id}")
            ->assertRedirect(route('admin.plannings.index'));
        $this->assertDatabaseMissing('plannings', ['id' => $planning->id]);
    }

    public function test_supprimer_une_seance_supprime_ses_plannings(): void
    {
        $seance = Seance::create($this->donneesSeance());
        $planning = Planning::create($this->donneesPlanning($seance));

        $this->actingAs($this->admin)->delete("/admin/sessions/{$seance->id}")
            ->assertRedirect(route('admin.sessions.index'));

        $this->assertDatabaseMissing('seances', ['id' => $seance->id]);
        $this->assertDatabaseMissing('plannings', ['id' => $planning->id]);
    }

    public function test_coach_cree_sa_seance_et_son_creneau(): void
    {
        $coachUser = $this->coach->user;

        $this->actingAs($coachUser)->post('/coach/seances', [
            'titre' => 'Yoga du soir',
            'type' => 'collectif',
            'description' => 'Relaxation',
            'capacite' => 12,
            'duree_minutes' => 60,
        ])->assertRedirect();

        $seance = Seance::where('titre', 'Yoga du soir')->firstOrFail();
        $this->assertSame($this->coach->id, $seance->coach_id);

        $this->actingAs($coachUser)->post('/coach/planning', [
            'session_id' => $seance->id,
            'date_seance' => now()->addDays(2)->toDateString(),
            'heure_debut' => '19:00',
            'heure_fin' => '20:00',
            'salle' => 'Salle Yoga',
        ])->assertRedirect();

        $this->assertDatabaseHas('plannings', ['session_id' => $seance->id, 'salle' => 'Salle Yoga']);
    }

    public function test_coach_ne_peut_pas_gerer_la_seance_d_un_autre(): void
    {
        $autreUser = User::factory()->create(['role' => 'coach', 'password' => 'Coach12345*']);
        $autreCoach = Coach::create(['user_id' => $autreUser->id, 'experience' => 1, 'disponibilite' => true]);
        $seance = Seance::create($this->donneesSeance(['coach_id' => $autreCoach->id]));

        // Le coach connecté n'est pas propriétaire de la séance de l'autre coach.
        $this->actingAs($this->coach->user)->put("/coach/seances/{$seance->id}", [
            'titre' => 'Piratage',
            'type' => 'collectif',
            'capacite' => 10,
            'duree_minutes' => 30,
        ])->assertForbidden();

        $this->actingAs($this->coach->user)->delete("/coach/seances/{$seance->id}")->assertForbidden();
        $this->assertDatabaseHas('seances', ['id' => $seance->id, 'titre' => 'CrossFit WOD']);
    }
}
