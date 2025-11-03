<script lang="ts">
  import { onMount } from 'svelte';
  import { rolePermissionsAPI } from '../lib/api/rolePermissions';
  import { permissionsAPI, type Permission } from '../lib/api/permissions';
  import { rolesAPI, type Role } from '../lib/api/roles';

  export let roleId: number;

  let role: Role | null = null;
  let allPermissions: Permission[] = [];
  let assignedPermissionIds: Set<number> = new Set();
  let selectedPermissionIds: Set<number> = new Set();

  let loading = false;
  let error = '';
  let success = '';
  let saving = false;

  // Agrupar permisos por categoría
  let permissionsByCategory: Record<string, Permission[]> = {};

  onMount(() => {
    loadData();
  });

  async function loadData() {
    loading = true;
    error = '';
    try {
      // Cargar rol
      role = await rolesAPI.getRole(roleId);

      // Cargar todos los permisos (sin paginación, necesitamos todos)
      const allPermsResponse = await permissionsAPI.getPermissions({ limit: 200 });
      allPermissions = allPermsResponse.permissions;

      // Cargar permisos asignados al rol
      const rolePermsResponse = await rolePermissionsAPI.getRolePermissions(roleId);
      assignedPermissionIds = new Set(rolePermsResponse.permissions.map(p => p.id));

      // Inicializar selección con los permisos ya asignados
      selectedPermissionIds = new Set(assignedPermissionIds);

      // Agrupar por categoría
      groupPermissionsByCategory();

    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al cargar datos';
    } finally {
      loading = false;
    }
  }

  function groupPermissionsByCategory() {
    permissionsByCategory = {};

    allPermissions.forEach(perm => {
      const category = perm.category || 'Sin categoría';
      if (!permissionsByCategory[category]) {
        permissionsByCategory[category] = [];
      }
      permissionsByCategory[category].push(perm);
    });
  }

  function togglePermission(permissionId: number) {
    const newSet = new Set(selectedPermissionIds);
    if (newSet.has(permissionId)) {
      newSet.delete(permissionId);
    } else {
      newSet.add(permissionId);
    }
    selectedPermissionIds = newSet;
  }

  function toggleCategory(category: string) {
    const categoryPerms = permissionsByCategory[category];
    const allSelected = categoryPerms.every(p => selectedPermissionIds.has(p.id));

    const newSet = new Set(selectedPermissionIds);

    if (allSelected) {
      // Deseleccionar todos de esta categoría
      categoryPerms.forEach(p => newSet.delete(p.id));
    } else {
      // Seleccionar todos de esta categoría
      categoryPerms.forEach(p => newSet.add(p.id));
    }

    selectedPermissionIds = newSet;
  }

  function isCategoryFullySelected(category: string): boolean {
    const categoryPerms = permissionsByCategory[category];
    return categoryPerms.every(p => selectedPermissionIds.has(p.id));
  }

  function isCategoryPartiallySelected(category: string): boolean {
    const categoryPerms = permissionsByCategory[category];
    const selectedCount = categoryPerms.filter(p => selectedPermissionIds.has(p.id)).length;
    return selectedCount > 0 && selectedCount < categoryPerms.length;
  }

  async function handleSave() {
    if (!role) return;

    error = '';
    success = '';
    saving = true;

    try {
      // Usar sync para reemplazar todos los permisos
      await rolePermissionsAPI.syncPermissions(roleId, Array.from(selectedPermissionIds));

      assignedPermissionIds = new Set(selectedPermissionIds);
      success = `Permisos del rol "${role.display_name}" actualizados exitosamente`;

      setTimeout(() => {
        success = '';
      }, 3000);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al guardar permisos';
    } finally {
      saving = false;
    }
  }

  function handleCancel() {
    // Restaurar selección a los permisos asignados
    selectedPermissionIds = new Set(assignedPermissionIds);
  }

  $: hasChanges = JSON.stringify(Array.from(selectedPermissionIds).sort()) !==
                  JSON.stringify(Array.from(assignedPermissionIds).sort());

  $: selectedCount = selectedPermissionIds.size;
</script>

<div class="container mx-auto px-4 py-8">
  {#if loading}
    <div class="text-center py-8">
      <p class="text-gray-600">Cargando...</p>
    </div>
  {:else if role}
    <div class="mb-6">
      <div class="flex items-center justify-between">
        <div>
          <h1 class="text-3xl font-bold text-gray-800">Permisos del Rol</h1>
          <p class="text-gray-600 mt-2">
            Rol: <strong class="text-gray-800">{role.display_name}</strong>
          </p>
        </div>
        <a
          href="/panel/roles"
          class="text-blue-600 hover:text-blue-800 font-medium"
        >
          ← Volver a Roles
        </a>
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

    <!-- Contador de permisos seleccionados -->
    <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
      <div class="flex justify-between items-center">
        <div>
          <p class="text-sm text-blue-800">
            <strong>{selectedCount}</strong> de <strong>{allPermissions.length}</strong> permisos seleccionados
          </p>
          {#if hasChanges}
            <p class="text-xs text-blue-600 mt-1">Tienes cambios sin guardar</p>
          {/if}
        </div>
        <div class="space-x-2">
          {#if hasChanges}
            <button
              on:click={handleCancel}
              class="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 text-sm"
            >
              Cancelar
            </button>
            <button
              on:click={handleSave}
              disabled={saving}
              class="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 text-sm font-medium"
            >
              {saving ? 'Guardando...' : 'Guardar Cambios'}
            </button>
          {/if}
        </div>
      </div>
    </div>

    <!-- Permisos organizados por categoría -->
    <div class="space-y-6">
      {#each Object.entries(permissionsByCategory).sort(([a], [b]) => a.localeCompare(b)) as [category, permissions]}
        <div class="bg-white rounded-lg shadow overflow-hidden">
          <!-- Header de categoría -->
          <div class="bg-gray-50 px-6 py-4 border-b border-gray-200">
            <div class="flex items-center justify-between">
              <div class="flex items-center space-x-3">
                <input
                  type="checkbox"
                  checked={isCategoryFullySelected(category)}
                  indeterminate={isCategoryPartiallySelected(category)}
                  on:change={() => toggleCategory(category)}
                  class="h-5 w-5 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                />
                <h2 class="text-lg font-semibold text-gray-800 capitalize">
                  {category}
                </h2>
                <span class="text-sm text-gray-500">
                  ({permissions.length} permisos)
                </span>
              </div>
              <span class="text-sm text-gray-600">
                {permissions.filter(p => selectedPermissionIds.has(p.id)).length} seleccionados
              </span>
            </div>
          </div>

          <!-- Lista de permisos -->
          <div class="divide-y divide-gray-200">
            {#each permissions as permission}
              <div class="px-6 py-4 hover:bg-gray-50">
                <label class="flex items-start cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedPermissionIds.has(permission.id)}
                    on:change={() => togglePermission(permission.id)}
                    class="mt-1 h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  />
                  <div class="ml-3 flex-1">
                    <div class="flex items-center gap-2">
                      <span class="font-medium text-gray-900">
                        {permission.display_name}
                      </span>
                      <span class="text-xs text-gray-500 font-mono">
                        ({permission.name})
                      </span>
                    </div>
                    <p class="text-sm text-gray-600 mt-1">
                      {permission.description}
                    </p>
                    <div class="flex gap-2 mt-2">
                      <span class="px-2 py-1 bg-gray-100 text-gray-700 rounded text-xs">
                        {permission.resource}
                      </span>
                      <span class="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs">
                        {permission.action}
                      </span>
                    </div>
                  </div>
                </label>
              </div>
            {/each}
          </div>
        </div>
      {/each}
    </div>

    <!-- Botones al final -->
    {#if hasChanges}
      <div class="mt-6 flex justify-end space-x-3 sticky bottom-4 bg-white p-4 rounded-lg shadow-lg border border-gray-200">
        <button
          on:click={handleCancel}
          class="px-6 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
        >
          Cancelar
        </button>
        <button
          on:click={handleSave}
          disabled={saving}
          class="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 font-medium"
        >
          {saving ? 'Guardando...' : 'Guardar Cambios'}
        </button>
      </div>
    {/if}
  {:else}
    <div class="text-center py-8">
      <p class="text-red-600">Rol no encontrado</p>
    </div>
  {/if}
</div>
