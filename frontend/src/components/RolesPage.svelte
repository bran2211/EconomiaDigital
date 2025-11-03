<script lang="ts">
  import { onMount } from 'svelte';
  import { rolesAPI, type Role, type RoleCreate, type RoleUpdate } from '../lib/api/roles';

  let roles: Role[] = [];
  let loading = false;
  let error = '';
  let success = '';

  // Paginación
  let currentPage = 1;
  let totalRoles = 0;
  let limit = 10;
  let totalPages = 0;

  // Modal state
  let showModal = false;
  let modalMode: 'create' | 'edit' = 'create';
  let selectedRole: Role | null = null;

  // Form data
  let formData: RoleCreate = {
    name: '',
    display_name: '',
    description: '',
    is_active: true
  };

  // Delete confirmation
  let showDeleteConfirm = false;
  let roleToDelete: Role | null = null;

  onMount(() => {
    loadRoles();
  });

  async function loadRoles() {
    loading = true;
    error = '';
    try {
      const response = await rolesAPI.getRoles({ page: currentPage, limit });
      roles = response.roles;
      totalRoles = response.total;
      totalPages = Math.ceil(totalRoles / limit);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al cargar roles';
    } finally {
      loading = false;
    }
  }

  function openCreateModal() {
    modalMode = 'create';
    formData = {
      name: '',
      display_name: '',
      description: '',
      is_active: true
    };
    selectedRole = null;
    showModal = true;
  }

  function openEditModal(role: Role) {
    modalMode = 'edit';
    selectedRole = role;
    formData = {
      name: role.name,
      display_name: role.display_name,
      description: role.description,
      is_active: role.is_active
    };
    showModal = true;
  }

  function closeModal() {
    showModal = false;
    selectedRole = null;
    formData = {
      name: '',
      display_name: '',
      description: '',
      is_active: true
    };
  }

  async function handleSubmit() {
    error = '';
    success = '';
    loading = true;

    try {
      if (modalMode === 'create') {
        await rolesAPI.createRole(formData);
        success = 'Rol creado exitosamente';
      } else if (selectedRole) {
        const updateData: RoleUpdate = {
          display_name: formData.display_name,
          description: formData.description,
          is_active: formData.is_active
        };
        // Solo incluir name si cambió
        if (formData.name !== selectedRole.name) {
          updateData.name = formData.name;
        }
        await rolesAPI.updateRole(selectedRole.id, updateData);
        success = 'Rol actualizado exitosamente';
      }

      closeModal();
      await loadRoles();

      setTimeout(() => {
        success = '';
      }, 3000);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al guardar rol';
    } finally {
      loading = false;
    }
  }

  function openDeleteConfirm(role: Role) {
    roleToDelete = role;
    showDeleteConfirm = true;
  }

  function closeDeleteConfirm() {
    showDeleteConfirm = false;
    roleToDelete = null;
  }

  async function confirmDelete() {
    if (!roleToDelete) return;

    error = '';
    success = '';
    loading = true;

    try {
      await rolesAPI.deleteRole(roleToDelete.id);
      success = 'Rol eliminado exitosamente';
      closeDeleteConfirm();
      await loadRoles();

      setTimeout(() => {
        success = '';
      }, 3000);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al eliminar rol';
      closeDeleteConfirm();
    } finally {
      loading = false;
    }
  }

  function nextPage() {
    if (currentPage < totalPages) {
      currentPage++;
      loadRoles();
    }
  }

  function prevPage() {
    if (currentPage > 1) {
      currentPage--;
      loadRoles();
    }
  }
</script>

<div class="container mx-auto px-4 py-8">
  <div class="flex justify-between items-center mb-6">
    <h1 class="text-3xl font-bold text-gray-800">Gestión de Roles</h1>
    <button
      on:click={openCreateModal}
      class="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-4 rounded-lg transition-colors"
    >
      + Crear Rol
    </button>
  </div>

  <!-- Alerts -->
  {#if error}
    <div class="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded mb-4">
      {error}
    </div>
  {/if}

  {#if success}
    <div class="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded mb-4">
      {success}
    </div>
  {/if}

  <!-- Tabla de roles -->
  <div class="bg-white rounded-lg shadow overflow-hidden">
    <table class="min-w-full divide-y divide-gray-200">
      <thead class="bg-gray-50">
        <tr>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            ID
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Nombre Técnico
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Nombre para Mostrar
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Descripción
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Estado
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Tipo
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Acciones
          </th>
        </tr>
      </thead>
      <tbody class="bg-white divide-y divide-gray-200">
        {#if loading && roles.length === 0}
          <tr>
            <td colspan="7" class="px-6 py-4 text-center text-gray-500">
              Cargando roles...
            </td>
          </tr>
        {:else if roles.length === 0}
          <tr>
            <td colspan="7" class="px-6 py-4 text-center text-gray-500">
              No hay roles disponibles
            </td>
          </tr>
        {:else}
          {#each roles as role (role.id)}
            <tr class="hover:bg-gray-50">
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                {role.id}
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                {role.name}
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                {role.display_name}
              </td>
              <td class="px-6 py-4 text-sm text-gray-600">
                {role.description}
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <span class="px-2 py-1 text-xs font-semibold rounded-full {role.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}">
                  {role.is_active ? 'Activo' : 'Inactivo'}
                </span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <span class="px-2 py-1 text-xs font-semibold rounded-full {role.is_system ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'}">
                  {role.is_system ? 'Sistema' : 'Personalizado'}
                </span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm font-medium space-x-2">
                <a
                  href={`/panel/roles/${role.id}/permisos`}
                  class="text-green-600 hover:text-green-900"
                >
                  Permisos
                </a>
                <button
                  on:click={() => openEditModal(role)}
                  class="text-blue-600 hover:text-blue-900"
                >
                  Editar
                </button>
                {#if !role.is_system}
                  <button
                    on:click={() => openDeleteConfirm(role)}
                    class="text-red-600 hover:text-red-900"
                  >
                    Eliminar
                  </button>
                {/if}
              </td>
            </tr>
          {/each}
        {/if}
      </tbody>
    </table>
  </div>

  <!-- Paginación -->
  {#if totalPages > 1}
    <div class="mt-6 flex justify-between items-center">
      <div class="text-sm text-gray-600">
        Mostrando página {currentPage} de {totalPages} ({totalRoles} roles totales)
      </div>
      <div class="space-x-2">
        <button
          on:click={prevPage}
          disabled={currentPage === 1}
          class="px-4 py-2 bg-gray-200 text-gray-700 rounded hover:bg-gray-300 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Anterior
        </button>
        <button
          on:click={nextPage}
          disabled={currentPage === totalPages}
          class="px-4 py-2 bg-gray-200 text-gray-700 rounded hover:bg-gray-300 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Siguiente
        </button>
      </div>
    </div>
  {/if}
</div>

<!-- Modal de Crear/Editar -->
{#if showModal}
  <div class="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" on:click={closeModal}>
    <div class="relative top-20 mx-auto p-5 border w-full max-w-md shadow-lg rounded-md bg-white" on:click|stopPropagation>
      <div class="mt-3">
        <h3 class="text-lg font-medium leading-6 text-gray-900 mb-4">
          {modalMode === 'create' ? 'Crear Nuevo Rol' : 'Editar Rol'}
        </h3>

        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <div>
            <label for="name" class="block text-sm font-medium text-gray-700 mb-1">
              Nombre Técnico *
            </label>
            <input
              type="text"
              id="name"
              bind:value={formData.name}
              required
              disabled={modalMode === 'edit' && selectedRole?.is_system}
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
              placeholder="admin, manager, sales"
            />
            <p class="mt-1 text-xs text-gray-500">Sin espacios, minúsculas, guiones bajos permitidos</p>
          </div>

          <div>
            <label for="display_name" class="block text-sm font-medium text-gray-700 mb-1">
              Nombre para Mostrar *
            </label>
            <input
              type="text"
              id="display_name"
              bind:value={formData.display_name}
              required
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Administrador, Gerente, Vendedor"
            />
          </div>

          <div>
            <label for="description" class="block text-sm font-medium text-gray-700 mb-1">
              Descripción *
            </label>
            <textarea
              id="description"
              bind:value={formData.description}
              required
              rows="3"
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Descripción del rol y sus responsabilidades"
            ></textarea>
          </div>

          <div class="flex items-center">
            <input
              type="checkbox"
              id="is_active"
              bind:checked={formData.is_active}
              class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label for="is_active" class="ml-2 block text-sm text-gray-900">
              Rol activo
            </label>
          </div>

          <div class="flex justify-end space-x-3 pt-4">
            <button
              type="button"
              on:click={closeModal}
              class="px-4 py-2 bg-gray-200 text-gray-800 rounded-md hover:bg-gray-300"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
            >
              {loading ? 'Guardando...' : modalMode === 'create' ? 'Crear' : 'Actualizar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
{/if}

<!-- Modal de Confirmación de Eliminación -->
{#if showDeleteConfirm && roleToDelete}
  <div class="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50" on:click={closeDeleteConfirm}>
    <div class="relative top-20 mx-auto p-5 border w-full max-w-md shadow-lg rounded-md bg-white" on:click|stopPropagation>
      <div class="mt-3 text-center">
        <div class="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-red-100 mb-4">
          <svg class="h-6 w-6 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <h3 class="text-lg font-medium leading-6 text-gray-900 mb-2">
          Confirmar Eliminación
        </h3>
        <p class="text-sm text-gray-500 mb-4">
          ¿Estás seguro de que deseas eliminar el rol "<strong>{roleToDelete.display_name}</strong>"?
          Esta acción no se puede deshacer.
        </p>
        <div class="flex justify-center space-x-3">
          <button
            on:click={closeDeleteConfirm}
            class="px-4 py-2 bg-gray-200 text-gray-800 rounded-md hover:bg-gray-300"
          >
            Cancelar
          </button>
          <button
            on:click={confirmDelete}
            disabled={loading}
            class="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:opacity-50"
          >
            {loading ? 'Eliminando...' : 'Eliminar'}
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}
