<?php

namespace FitClubTests\Feature;

use App\Models\Coach;
use App\Models\Member;
use App\Models\Planning;
use App\Models\Reservation;
use App\Models\Session as Seance;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — Réservation de séances par un adhérent.
 * Techniques : partitions d'équivalence, valeurs limites (capacité) et règles métier.
 */
class ReservationFlowTest extends TestCase
{
    use RefreshDatabase;

    private User $admin;
    private Coach $coach;
    private Member $member;
    private User $memberUser;
    private Seance $seance;

    protected function setUp(): void
    {
        parent::setUp();

        $this->admin = User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);

        $coachUser = User::factory()->create(['role' => 'coach', 'password' => 'Coach12345*']);
        $this->coach = Coach::create(['user_id' => $coachUser->id, 'experience' => 3, 'disponibilite' => true]);

        $this->memberUser = User::factory()->create(['role' => 'member', 'password' => 'Membre12345*']);
        $this->member = Member::create(['user_id' => $this->memberUser->id, 'date_inscription' => now(), 'statut' => 'actif']);

        $this->seance = Seance::create([
            'coach_id' => $this->coach->id,
            'titre' => 'Yoga du matin',
            'type' => 'collectif',
            'capacite' => 15,
            'duree_minutes' => 60,
        ]);
    }

    private function creerPlanning(array $surcharge = []): Planning
    {
        return Planning::create(array_merge([
            'session_id' => $this->seance->id,
            'date_seance' => now()->addDays(2)->toDateString(),
            'heure_debut' => '08:00',
            'heure_fin' => '09:00',
            'salle' => 'Salle A',
        ], $surcharge));
    }

    private function autreMember(): User
    {
        $user = User::factory()->create(['role' => 'member', 'password' => 'Membre12345*']);
        Member::create(['user_id' => $user->id, 'date_inscription' => now(), 'statut' => 'actif']);

        return $user;
    }

    public function test_le_planning_affiche_les_creneaux_a_venir(): void
    {
        $this->creerPlanning();
        $this->creerPlanning(['date_seance' => now()->subDays(3)->toDateString()]);

        $this->actingAs($this->memberUser)->get('/planning')
            ->assertOk()
            ->assertSee('Yoga du matin')
            ->assertDontSee(now()->subDays(3)->format('d/m/Y'));
    }

    public function test_member_reserve_une_seance_a_venir(): void
    {
        $planning = $this->creerPlanning();

        $this->actingAs($this->memberUser)->from('/planning')
            ->post("/planning/{$planning->id}/reserver")
            ->assertRedirect('/planning')
            ->assertSessionHas('status');

        $this->assertDatabaseHas('reservations', [
            'member_id' => $this->member->id,
            'planning_id' => $planning->id,
            'statut' => 'en_attente',
        ]);
    }

    public function test_double_reservation_est_refusee_sans_doublon(): void
    {
        $planning = $this->creerPlanning();

        $this->actingAs($this->memberUser)->post("/planning/{$planning->id}/reserver");
        $this->actingAs($this->memberUser)->from('/planning')
            ->post("/planning/{$planning->id}/reserver")
            ->assertSessionHas('status', 'Vous avez déjà réservé cette séance.');

        $this->assertSame(1, Reservation::where('member_id', $this->member->id)->where('planning_id', $planning->id)->count());
    }

    /**
     * Valeur limite : capacité = 1. Le 1er adhérent réserve, le 2e est refusé (séance complète).
     */
    public function test_seance_complete_refuse_les_reservations_suivantes(): void
    {
        $this->seance->update(['capacite' => 1]);
        $planning = $this->creerPlanning();

        $this->actingAs($this->memberUser)->post("/planning/{$planning->id}/reserver")
            ->assertSessionHas('status');

        $this->actingAs($this->autreMember())->from('/planning')
            ->post("/planning/{$planning->id}/reserver")
            ->assertSessionHasErrors(['planning' => 'Cette séance est complète.']);

        $this->assertSame(1, Reservation::where('planning_id', $planning->id)->count());
    }

    /**
     * Une réservation annulée ne compte plus dans la capacité.
     */
    public function test_annulation_libere_une_place(): void
    {
        $this->seance->update(['capacite' => 1]);
        $planning = $this->creerPlanning();

        $this->actingAs($this->memberUser)->post("/planning/{$planning->id}/reserver");
        $reservation = Reservation::firstOrFail();
        $this->actingAs($this->memberUser)->delete("/mes-reservations/{$reservation->id}");

        $this->actingAs($this->autreMember())->from('/planning')
            ->post("/planning/{$planning->id}/reserver")
            ->assertSessionHas('status');
        $this->assertSame(1, Reservation::where('planning_id', $planning->id)->count());
    }

    public function test_reservation_d_une_seance_passee_refusee(): void
    {
        $planning = $this->creerPlanning(['date_seance' => now()->subDay()->toDateString()]);

        $this->actingAs($this->memberUser)->from('/planning')
            ->post("/planning/{$planning->id}/reserver")
            ->assertSessionHasErrors(['planning' => 'Cette séance est déjà passée.']);

        $this->assertDatabaseCount('reservations', 0);
    }

    public function test_member_annule_sa_propre_reservation(): void
    {
        $planning = $this->creerPlanning();
        $reservation = Reservation::create([
            'member_id' => $this->member->id,
            'planning_id' => $planning->id,
            'date_reservation' => now()->toDateString(),
            'statut' => 'en_attente',
        ]);

        $this->actingAs($this->memberUser)->from('/planning')
            ->delete("/mes-reservations/{$reservation->id}")
            ->assertRedirect('/planning')
            ->assertSessionHas('status', 'Réservation annulée.');

        $this->assertDatabaseMissing('reservations', ['id' => $reservation->id]);
    }

    public function test_member_ne_peut_pas_annuler_la_reservation_d_un_autre(): void
    {
        $planning = $this->creerPlanning();
        $reservation = Reservation::create([
            'member_id' => $this->member->id,
            'planning_id' => $planning->id,
            'date_reservation' => now()->toDateString(),
            'statut' => 'en_attente',
        ]);

        $this->actingAs($this->autreMember())->delete("/mes-reservations/{$reservation->id}")->assertForbidden();
        $this->assertDatabaseHas('reservations', ['id' => $reservation->id]);
    }

    public function test_une_reservation_annulee_peut_etre_refaite(): void
    {
        $planning = $this->creerPlanning();
        $reservation = Reservation::create([
            'member_id' => $this->member->id,
            'planning_id' => $planning->id,
            'date_reservation' => now()->toDateString(),
            'statut' => 'annulee',
        ]);

        $this->actingAs($this->memberUser)->from('/planning')
            ->post("/planning/{$planning->id}/reserver")
            ->assertSessionHas('status');

        $this->assertDatabaseHas('reservations', ['id' => $reservation->id, 'statut' => 'en_attente']);
        $this->assertSame(1, Reservation::where('planning_id', $planning->id)->count());
    }

    public function test_admin_peut_creer_et_supprimer_une_reservation(): void
    {
        $planning = $this->creerPlanning();

        $this->actingAs($this->admin)->post('/admin/reservations', [
            'member_id' => $this->member->id,
            'planning_id' => $planning->id,
            'date_reservation' => now()->toDateString(),
            'statut' => 'confirmee',
        ])->assertRedirect(route('admin.reservations.index'));

        $reservation = Reservation::firstOrFail();
        $this->assertSame('confirmee', $reservation->statut);

        $this->actingAs($this->admin)->delete("/admin/reservations/{$reservation->id}")
            ->assertRedirect(route('admin.reservations.index'));
        $this->assertDatabaseMissing('reservations', ['id' => $reservation->id]);
    }

    public function test_admin_refuse_un_statut_de_reservation_invalide(): void
    {
        $planning = $this->creerPlanning();

        $this->actingAs($this->admin)->from('/admin/reservations/create')
            ->post('/admin/reservations', [
                'member_id' => $this->member->id,
                'planning_id' => $planning->id,
                'date_reservation' => now()->toDateString(),
                'statut' => 'inconnu',
            ])->assertSessionHasErrors('statut');
    }
}
