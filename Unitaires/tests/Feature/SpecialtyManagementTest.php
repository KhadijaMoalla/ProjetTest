<?php

namespace FitClubTests\Feature;

use App\Models\Specialty;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

/**
 * Niveau : Fonctionnel (Feature) — CRUD des spécialités (admin).
 * Techniques : partitions d'équivalence + valeurs limites sur le nom (1..255).
 */
class SpecialtyManagementTest extends TestCase
{
    use RefreshDatabase;

    private function admin(): User
    {
        return User::factory()->create(['role' => 'admin', 'password' => 'Admin12345*']);
    }

    public function test_admin_cree_une_specialite(): void
    {
        $this->actingAs($this->admin())->post('/admin/specialties', [
            'nom' => 'Pilates',
            'description' => 'Renforcement en douceur',
        ])->assertRedirect(route('admin.specialties.index'))
            ->assertSessionHas('status', 'Spécialité créée avec succès.');

        $this->assertDatabaseHas('specialties', ['nom' => 'Pilates', 'description' => 'Renforcement en douceur']);
        $this->get('/admin/specialties')->assertOk()->assertSee('Pilates');
    }

    public function test_nom_obligatoire(): void
    {
        $this->actingAs($this->admin())->from('/admin/specialties/create')
            ->post('/admin/specialties', ['nom' => '', 'description' => 'Sans nom'])
            ->assertRedirect('/admin/specialties/create')
            ->assertSessionHasErrors('nom');

        $this->assertDatabaseCount('specialties', 0);
    }

    public function test_nom_compose_uniquement_d_espaces_refuse(): void
    {
        $this->actingAs($this->admin())->from('/admin/specialties/create')
            ->post('/admin/specialties', ['nom' => '     '])
            ->assertSessionHasErrors('nom');
        $this->assertDatabaseCount('specialties', 0);
    }

    /**
     * Valeurs limites : 1 caractère accepté, 255 accepté, 256 refusé.
     */
    public function test_valeurs_limites_longueur_du_nom(): void
    {
        $admin = $this->admin();

        $this->actingAs($admin)->post('/admin/specialties', ['nom' => 'A'])->assertRedirect(route('admin.specialties.index'));
        $this->assertDatabaseHas('specialties', ['nom' => 'A']);

        $nom255 = str_repeat('a', 255);
        $this->actingAs($admin)->post('/admin/specialties', ['nom' => $nom255])->assertRedirect(route('admin.specialties.index'));
        $this->assertDatabaseHas('specialties', ['nom' => $nom255]);

        $nom256 = str_repeat('b', 256);
        $this->actingAs($admin)->from('/admin/specialties/create')
            ->post('/admin/specialties', ['nom' => $nom256])
            ->assertSessionHasErrors('nom');
        $this->assertDatabaseMissing('specialties', ['nom' => $nom256]);
    }

    public function test_description_est_optionnelle(): void
    {
        $this->actingAs($this->admin())->post('/admin/specialties', ['nom' => 'Sans description'])
            ->assertRedirect(route('admin.specialties.index'));
        $this->assertDatabaseHas('specialties', ['nom' => 'Sans description', 'description' => null]);
    }

    public function test_admin_modifie_une_specialite(): void
    {
        $specialty = Specialty::create(['nom' => 'Ancien nom', 'description' => 'Ancienne description']);

        $this->actingAs($this->admin())->put("/admin/specialties/{$specialty->id}", [
            'nom' => 'Nouveau nom',
            'description' => 'Nouvelle description',
        ])->assertRedirect(route('admin.specialties.index'))
            ->assertSessionHas('status', 'Spécialité mise à jour.');

        $this->assertDatabaseHas('specialties', ['id' => $specialty->id, 'nom' => 'Nouveau nom', 'description' => 'Nouvelle description']);
    }

    public function test_modification_exige_toujours_un_nom(): void
    {
        $specialty = Specialty::create(['nom' => 'Yoga']);

        $this->actingAs($this->admin())->from("/admin/specialties/{$specialty->id}/edit")
            ->put("/admin/specialties/{$specialty->id}", ['nom' => ''])
            ->assertSessionHasErrors('nom');

        $this->assertDatabaseHas('specialties', ['id' => $specialty->id, 'nom' => 'Yoga']);
    }

    public function test_admin_supprime_une_specialite(): void
    {
        $specialty = Specialty::create(['nom' => 'À supprimer']);

        $this->actingAs($this->admin())->delete("/admin/specialties/{$specialty->id}")
            ->assertRedirect(route('admin.specialties.index'))
            ->assertSessionHas('status', 'Spécialité supprimée.');

        $this->assertDatabaseMissing('specialties', ['id' => $specialty->id]);
    }
}
