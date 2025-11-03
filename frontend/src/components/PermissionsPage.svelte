<script lang="ts">
  import { onMount } from 'svelte';
  import { permissionsAPI, type Permission, type PermissionCreate, type PermissionUpdate } from '../lib/api/permissions';

  let permissions: Permission[] = [];
  let loading = false;
  let error = '';
  let success = '';

  // Paginación
  let currentPage = 1;
  let totalPermissions = 0;
  let limit = 20;
  let totalPages = 0;

  // Filtros
  let filterCategory = '';
  let filterResource = '';

  // Modal state
  let showModal = false;
  let modalMode: 'create' | 'edit' = 'create';
  let selectedPermission: Permission | null = null;

  // Form data
  let formData: PermissionCreate = {
    display_name: '',
    description: '',
    resource: '',
    action: '',
    is_active: true,
    category: ''
  };

  // Delete confirmation
  let showDeleteConfirm = false;
  let permissionToDelete: Permission | null = null;

  // Categorías disponibles
  const categories = [
    { value: '', label: 'Todas' },
    { value: 'administracion', label: 'Administración' },
    { value: 'ventas', label: 'Ventas' },
    { value: 'inventario', label: 'Inventario' },
    { value: 'compras', label: 'Compras' },
    { value: 'reportes', label: 'Reportes' }
  ];

  onMount(() => {
    loadPermissions();
  });

  async function loadPermissions() {
    loading = true;
    error = '';
    try {
      const response = await permissionsAPI.getPermissions({
        page: currentPage,
        limit,
        category: filterCategory || undefined,
        resource: filterResource || undefined
      });
      permissions = response.permissions;
      totalPermissions = response.total;
      totalPages = Math.ceil(totalPermissions / limit);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al cargar permisos';
    } finally {
      loading = false;
    }
  }

  function applyFilters() {
    currentPage = 1;
    loadPermissions();
  }

  function clearFilters() {
    filterCategory = '';
    filterResource = '';
    currentPage = 1;
    loadPermissions();
  }

  function openCreateModal() {
    modalMode = 'create';
    formData = {
      display_name: '',
      description: '',
      resource: '',
      action: '',
      is_active: true,
      category: ''
    };
    selectedPermission = null;
    showModal = true;
  }

  function openEditModal(permission: Permission) {
    modalMode = 'edit';
    selectedPermission = permission;
    formData = {
      display_name: permission.display_name,
      description: permission.description,
      resource: permission.resource,
      action: permission.action,
      is_active: permission.is_active,
      category: permission.category || ''
    };
    showModal = true;
  }

  function closeModal() {
    showModal = false;
    selectedPermission = null;
    formData = {
      display_name: '',
      description: '',
      resource: '',
      action: '',
      is_active: true,
      category: ''
    };
  }

  async function handleSubmit() {
    error = '';
    success = '';
    loading = true;

    try {
      if (modalMode === 'create') {
        await permissionsAPI.createPermission(formData);
        success = 'Permiso creado exitosamente';
      } else if (selectedPermission) {
        const updateData: PermissionUpdate = {
          display_name: formData.display_name,
          description: formData.description,
          is_active: formData.is_active,
          category: formData.category || undefined
        };
        // Solo incluir resource/action si cambiaron
        if (formData.resource !== selectedPermission.resource) {
          updateData.resource = formData.resource;
        }
        if (formData.action !== selectedPermission.action) {
          updateData.action = formData.action;
        }
        await permissionsAPI.updatePermission(selectedPermission.id, updateData);
        success = 'Permiso actualizado exitosamente';
      }

      closeModal();
      await loadPermissions();

      setTimeout(() => {
        success = '';
      }, 3000);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al guardar permiso';
    } finally {
      loading = false;
    }
  }

  function openDeleteConfirm(permission: Permission) {
    permissionToDelete = permission;
    showDeleteConfirm = true;
  }

  function closeDeleteConfirm() {
    showDeleteConfirm = false;
    permissionToDelete = null;
  }

  async function confirmDelete() {
    if (!permissionToDelete) return;

    error = '';
    success = '';
    loading = true;

    try {
      await permissionsAPI.deletePermission(permissionToDelete.id);
      success = 'Permiso eliminado exitosamente';
      closeDeleteConfirm();
      await loadPermissions();

      setTimeout(() => {
        success = '';
      }, 3000);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al eliminar permiso';
      closeDeleteConfirm();
    } finally {
      loading = false;
    }
  }

  function nextPage() {
    if (currentPage < totalPages) {
      currentPage++;
      loadPermissions();
    }
  }

  function prevPage() {
    if (currentPage > 1) {
      currentPage--;
      loadPermissions();
    }
  }
</script>

<div class="container mx-auto px-4 py-8">
  <div class="flex justify-between items-center mb-6">
    <h1 class="text-3xl font-bold text-gray-800">Gestión de Permisos</h1>
    <button
      on:click={openCreateModal}
      class="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-4 rounded-lg transition-colors"
    >
      + Crear Permiso
    </button>
  </div>

  <!-- Filtros -->
  <div class="bg-white rounded-lg shadow p-4 mb-6">
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div>
        <label for="filterCategory" class="block text-sm font-medium text-gray-700 mb-1">
          Categoría
        </label>
        <select
          id="filterCategory"
          bind:value={filterCategory}
          class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          {#each categories as cat}
            <option value={cat.value}>{cat.label}</option>
          {/each}
        </select>
      </div>

      <div>
        <label for="filterResource" class="block text-sm font-medium text-gray-700 mb-1">
          Recurso
        </label>
        <input
          type="text"
          id="filterResource"
          bind:value={filterResource}
          placeholder="users, products, sales..."
          class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div class="flex items-end space-x-2">
        <button
          on:click={applyFilters}
          class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
        >
          Filtrar
        </button>
        <button
          on:click={clearFilters}
          class="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
        >
          Limpiar
        </button>
      </div>
    </div>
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

  <!-- Tabla de permisos -->
  <div class="bg-white rounded-lg shadow overflow-x-auto">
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
            Recurso
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Acción
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Categoría
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Estado
          </th>
          <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
            Acciones
          </th>
        </tr>
      </thead>
      <tbody class="bg-white divide-y divide-gray-200">
        {#if loading && permissions.length === 0}
          <tr>
            <td colspan="8" class="px-6 py-4 text-center text-gray-500">
              Cargando permisos...
            </td>
          </tr>
        {:else if permissions.length === 0}
          <tr>
            <td colspan="8" class="px-6 py-4 text-center text-gray-500">
              No hay permisos disponibles
            </td>
          </tr>
        {:else}
          {#each permissions as permission (permission.id)}
            <tr class="hover:bg-gray-50">
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                {permission.id}
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                {permission.name}
              </td>
              <td class="px-6 py-4 text-sm text-gray-900">
                {permission.display_name}
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                <span class="px-2 py-1 bg-gray-100 rounded-full text-xs">{permission.resource}</span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                <span class="px-2 py-1 bg-blue-100 text-blue-800 rounded-full text-xs">{permission.action}</span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                {#if permission.category}
                  <span class="px-2 py-1 bg-purple-100 text-purple-800 rounded-full text-xs capitalize">
                    {permission.category}
                  </span>
                {:else}
                  <span class="text-gray-400 text-xs">Sin categoría</span>
                {/if}
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <span class="px-2 py-1 text-xs font-semibold rounded-full {permission.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}">
                  {permission.is_active ? 'Activo' : 'Inactivo'}
                </span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm font-medium space-x-2">
                <button
                  on:click={() => openEditModal(permission)}
                  class="text-blue-600 hover:text-blue-900"
                >
                  Editar
                </button>
                <button
                  on:click={() => openDeleteConfirm(permission)}
                  class="text-red-600 hover:text-red-900"
                >
                  Eliminar
                </button>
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
        Mostrando página {currentPage} de {totalPages} ({totalPermissions} permisos totales)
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
          {modalMode === 'create' ? 'Crear Nuevo Permiso' : 'Editar Permiso'}
        </h3>

        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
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
              placeholder="Ver Usuarios, Crear Productos..."
            />
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div>
              <label for="resource" class="block text-sm font-medium text-gray-700 mb-1">
                Recurso *
              </label>
              <input
                type="text"
                id="resource"
                bind:value={formData.resource}
                required
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="users, products..."
              />
              <p class="mt-1 text-xs text-gray-500">Minúsculas, sin espacios</p>
            </div>

            <div>
              <label for="action" class="block text-sm font-medium text-gray-700 mb-1">
                Acción *
              </label>
              <input
                type="text"
                id="action"
                bind:value={formData.action}
                required
                class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="create, read, delete..."
              />
              <p class="mt-1 text-xs text-gray-500">Minúsculas, sin espacios</p>
            </div>
          </div>

          {#if modalMode === 'create' || (modalMode === 'edit' && selectedPermission)}
            <div class="bg-gray-50 p-2 rounded text-sm text-gray-600">
              <strong>Nombre técnico:</strong> {formData.resource || '(recurso)'}.{formData.action || '(acción)'}
            </div>
          {/if}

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
              placeholder="Descripción del permiso"
            ></textarea>
          </div>

          <div>
            <label for="category" class="block text-sm font-medium text-gray-700 mb-1">
              Categoría
            </label>
            <select
              id="category"
              bind:value={formData.category}
              class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Sin categoría</option>
              <option value="administracion">Administración</option>
              <option value="ventas">Ventas</option>
              <option value="inventario">Inventario</option>
              <option value="compras">Compras</option>
              <option value="reportes">Reportes</option>
            </select>
          </div>

          <div class="flex items-center">
            <input
              type="checkbox"
              id="is_active"
              bind:checked={formData.is_active}
              class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label for="is_active" class="ml-2 block text-sm text-gray-900">
              Permiso activo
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
{#if showDeleteConfirm && permissionToDelete}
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
          ¿Estás seguro de que deseas eliminar el permiso "<strong>{permissionToDelete.display_name}</strong>" ({permissionToDelete.name})?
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
