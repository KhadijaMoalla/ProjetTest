<?php

namespace FitClubTests\Feature;

use App\Models\Member;
use App\Models\MemberSubscription;
use App\Models\Payment;
use App\Models\Subscription;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — Souscription d'un abonnement et paiement en ligne (adhérent).
 */
class MemberSubscriptionPaymentTest extends TestCase
{
    use RefreshDatabase;

    private User $memberUser;
    private Member $member;
    private Subscription $formule;

    protected function setUp(): void
    {
        parent::setUp();

        $this->memberUser = User::factory()->create(['role' => 'member', 'password' => 'Membre12345*']);
        $this->member = Member::create([
            'user_id' => $this->memberUser->id,
            'date_inscription' => now(),
            'statut' => 'actif',
        ]);

        $this->formule = Subscription::create([
            'nom' => 'Mensuel',
            'description' => 'Abonnement mensuel',
            'duree_mois' => 1,
            'prix' => 49.90,
        ]);
    }

    public function test_member_souscrit_a_un_abonnement(): void
    {
        $this->actingAs($this->memberUser)
            ->post("/mon-espace/abonnements/{$this->formule->id}/souscrire")
            ->assertRedirect();

        $abonnement = MemberSubscription::firstOrFail();
        $this->assertSame($this->member->id, $abonnement->member_id);
        $this->assertSame($this->formule->id, $abonnement->subscription_id);
        $this->assertSame('actif', $abonnement->statut);
        $this->assertTrue($abonnement->date_fin->equalTo(now()->addMonth()->startOfDay()));
    }

    public function test_member_voit_les_formules_et_ses_abonnements(): void
    {
        $this->actingAs($this->memberUser)->get('/mon-espace/abonnements')
            ->assertOk()
            ->assertSee('Mensuel')
            ->assertSee('49,90 DT');
    }

    public function test_member_paie_son_abonnement_et_obtient_une_facture(): void
    {
        $abonnement = MemberSubscription::create([
            'member_id' => $this->member->id,
            'subscription_id' => $this->formule->id,
            'date_debut' => now()->toDateString(),
            'date_fin' => now()->addMonth()->toDateString(),
            'statut' => 'actif',
        ]);

        $this->actingAs($this->memberUser)->post('/mon-espace/paiements', [
            'member_subscription_id' => $abonnement->id,
            'montant' => 49.90,
            'date_paiement' => now()->toDateString(),
            'methode' => 'carte',
        ])->assertRedirect();

        $paiement = Payment::firstOrFail();
        $this->assertSame($this->member->id, $paiement->member_id);
        $this->assertSame('paye', $paiement->statut);
        $this->assertSame('carte', $paiement->methode);
        $this->assertStringStartsWith('PAY-', $paiement->reference);

        $this->actingAs($this->memberUser)->get("/mon-espace/paiements/{$paiement->id}/facture")
            ->assertOk()
            ->assertSee($paiement->reference)
            ->assertSee('49,90');
    }

    public function test_paiement_refuse_une_methode_inconnue(): void
    {
        $abonnement = MemberSubscription::create([
            'member_id' => $this->member->id,
            'subscription_id' => $this->formule->id,
            'date_debut' => now()->toDateString(),
            'date_fin' => now()->addMonth()->toDateString(),
            'statut' => 'actif',
        ]);

        $this->actingAs($this->memberUser)->from('/mon-espace/paiements/nouveau')
            ->post('/mon-espace/paiements', [
                'member_subscription_id' => $abonnement->id,
                'montant' => 49.90,
                'date_paiement' => now()->toDateString(),
                'methode' => 'bitcoin',
            ])->assertSessionHasErrors('methode');

        $this->assertDatabaseCount('payments', 0);
    }

    public function test_paiement_refuse_un_montant_negatif(): void
    {
        $abonnement = MemberSubscription::create([
            'member_id' => $this->member->id,
            'subscription_id' => $this->formule->id,
            'date_debut' => now()->toDateString(),
            'date_fin' => now()->addMonth()->toDateString(),
            'statut' => 'actif',
        ]);

        $this->actingAs($this->memberUser)->from('/mon-espace/paiements/nouveau')
            ->post('/mon-espace/paiements', [
                'member_subscription_id' => $abonnement->id,
                'montant' => -0.01,
                'date_paiement' => now()->toDateString(),
                'methode' => 'espece',
            ])->assertSessionHasErrors('montant');
    }

    public function test_member_ne_peut_pas_voir_la_facture_d_un_autre(): void
    {
        $autreUser = User::factory()->create(['role' => 'member', 'password' => 'Membre12345*']);
        $autreMember = Member::create(['user_id' => $autreUser->id, 'date_inscription' => now(), 'statut' => 'actif']);

        $paiement = Payment::create([
            'member_id' => $autreMember->id,
            'montant' => 49.90,
            'date_paiement' => now()->toDateString(),
            'methode' => 'espece',
            'statut' => 'paye',
            'reference' => 'PAY-9999',
        ]);

        $this->actingAs($this->memberUser)->get("/mon-espace/paiements/{$paiement->id}/facture")->assertForbidden();
    }

    public function test_admin_cree_une_formule_et_une_souscription(): void
    {
        $admin = User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);

        $this->actingAs($admin)->post('/admin/subscriptions', [
            'nom' => 'Annuel',
            'description' => 'Douze mois',
            'duree_mois' => 12,
            'prix' => 449.90,
        ])->assertRedirect(route('admin.subscriptions.index'));
        $annuel = Subscription::where('nom', 'Annuel')->firstOrFail();

        $this->actingAs($admin)->post('/admin/member-subscriptions', [
            'member_id' => $this->member->id,
            'subscription_id' => $annuel->id,
            'date_debut' => now()->toDateString(),
            'date_fin' => now()->addYear()->toDateString(),
            'statut' => 'actif',
        ])->assertRedirect(route('admin.member-subscriptions.index'));
        $this->assertDatabaseHas('member_subscriptions', ['member_id' => $this->member->id, 'subscription_id' => $annuel->id]);

        // Valeur limite : date_fin = date_debut acceptée, date_fin < date_debut refusée.
        $this->actingAs($admin)->from('/admin/member-subscriptions/create')->post('/admin/member-subscriptions', [
            'member_id' => $this->member->id,
            'subscription_id' => $annuel->id,
            'date_debut' => now()->toDateString(),
            'date_fin' => now()->subDay()->toDateString(),
            'statut' => 'actif',
        ])->assertSessionHasErrors('date_fin');
    }

    public function test_formule_refuse_un_prix_negatif_et_une_duree_nulle(): void
    {
        $admin = User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);

        $this->actingAs($admin)->from('/admin/subscriptions/create')->post('/admin/subscriptions', [
            'nom' => 'Invalide',
            'duree_mois' => 0,
            'prix' => -1,
        ])->assertSessionHasErrors(['duree_mois', 'prix']);

        $this->assertDatabaseMissing('subscriptions', ['nom' => 'Invalide']);
    }
}
