<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { 
    X, 
    UserPlus, 
    User,
    Mail,
    Phone,
    Shield,
    Search,
    ChevronLeft,
    ChevronRight,
    Building2
  } from 'lucide-svelte';
  import { usersAPI, type User as UserType } from '../lib/api/users';
  import { branchesAPI, type Branch } from '../lib/api/branches';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let branches: Branch[];

  const dispatch = createEventDispatcher();

  let users: UserType[] = [];
  let loading = false;
  let assigning = false;
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };
  let searchTerm = '';
  let roleFilter: 'admin' | 'manager' | 'sales' | '' = '';
  let selectedUser: UserType | null = null;
  let selectedBranch: Branch | null = null;

  $: activeBranches = branches.filter(branch => branch.is_active);

  onMount(async () => {
    await loadUsers();
  });

  async function loadUsers() {
    try {
      loading = true;
      const params = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        role: roleFilter || undefined,
        is_active: true, // Only show active users
      };
      
      const response = await usersAPI.getUsers(params);
      users = response.users;
      pagination = response.pagination;
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al cargar usuarios'
      });
    } finally {
      loading = false;
    }
  }

  async function handlePageChange(newPage: number) {
    if (newPage < 1 || newPage > pagination.total_pages) return;
    pagination.page = newPage;
    await loadUsers();
  }

  async function handleSearch() {
    pagination.page = 1;
    await loadUsers();
  }

  async function handleRoleFilterChange() {
    pagination.page = 1;
    await loadUsers();
  }

  async function handleAssignUser() {
    if (!selectedUser || !selectedBranch) {
      notifications.add({
        type: 'error',
        message: 'Debe seleccionar un usuario y una sucursal'
      });
      return;
    }

    try {
      assigning = true;
      
      const response = await branchesAPI.assignUserToBranch(selectedUser.id, selectedBranch.id);
      
      notifications.add({
        type: 'success',
        message: response.message
      });
      
      // Reset selection
      selectedUser = null;
      selectedBranch = null;
      
      dispatch('assigned');
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al asignar usuario'
      });
    } finally {
      assigning = false;
    }
  }

  function handleClose() {
    if (!loading && !assigning) {
      dispatch('close');
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && !loading && !assigning) {
      handleClose();
    }
  }

  function getRoleBadgeColor(role: string) {
    switch (role) {
      case 'admin': return 'bg-red-100 text-red-800 border-red-200';
      case 'manager': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'sales': return 'bg-green-100 text-green-800 border-green-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  }

  function getRoleLabel(role: string) {
    switch (role) {
      case 'admin': return 'Admin';
      case 'manager': return 'Gerente';
      case 'sales': return 'Ventas';
      default: return role;
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal Overlay -->
<div 
  class="fixed inset-0 bg-gray-600 bg-opacity-50 flex items-center justify-center p-4 z-50"
  on:click={handleClose}
>
  <!-- Modal Content -->
  <div 
    class="bg-white rounded-lg shadow-xl max-w-6xl w-full max-h-[90vh] overflow-hidden flex flex-col"
    on:click|stopPropagation
  >
    <!-- Modal Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center">
        <div class="flex-shrink-0 h-8 w-8 rounded-full bg-green-100 flex items-center justify-center mr-3">
          <UserPlus class="w-4 h-4 text-green-600" />
        </div>
        <h3 class="text-lg font-medium text-gray-900">Asignar Usuario a Sucursal</h3>
      </div>
      <button
        type="button"
        class="text-gray-400 hover:text-gray-600 focus:outline-none"
        on:click={handleClose}
        disabled={loading || assigning}
      >
        <X class="w-6 h-6" />
      </button>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-hidden flex">
      <!-- Users List -->
      <div class="w-3/5 border-r border-gray-200 flex flex-col">
        <div class="p-4 border-b border-gray-200">
          <h4 class="text-sm font-medium text-gray-900 mb-3">Seleccionar Usuario</h4>
          
          <!-- Search and Filters -->
          <div class="space-y-3">
            <div class="relative">
              <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
              <input
                type="text"
                placeholder="Buscar usuarios..."
                class="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
                bind:value={searchTerm}
                on:input={handleSearch}
              />
            </div>
            
            <select 
              bind:value={roleFilter}
              on:change={handleRoleFilterChange}
              class="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">Todos los roles</option>
              <option value="admin">Administrador</option>
              <option value="manager">Gerente</option>
              <option value="sales">Ventas</option>
            </select>
          </div>
        </div>

        <!-- Users List -->
        <div class="flex-1 overflow-y-auto">
          {#if loading}
            <div class="flex justify-center items-center py-12">
              <LoadingSpinner />
            </div>
          {:else if users.length === 0}
            <div class="text-center py-12">
              <User class="mx-auto h-12 w-12 text-gray-400" />
              <h3 class="mt-2 text-sm font-medium text-gray-900">No hay usuarios</h3>
              <p class="mt-1 text-sm text-gray-500">No se encontraron usuarios activos.</p>
            </div>
          {:else}
            <div class="divide-y divide-gray-200">
              {#each users as user (user.id)}
                <button
                  type="button"
                  class="w-full p-4 text-left hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-inset focus:ring-blue-500 {selectedUser?.id === user.id ? 'bg-blue-50 border-l-4 border-blue-400' : ''}"
                  on:click={() => selectedUser = user}
                  disabled={assigning}
                >
                  <div class="flex items-center space-x-3">
                    <div class="flex-shrink-0 h-8 w-8 rounded-full bg-gray-100 flex items-center justify-center">
                      <User class="w-4 h-4 text-gray-600" />
                    </div>
                    
                    <div class="flex-1 min-w-0">
                      <div class="flex items-center space-x-2">
                        <span class="text-sm font-medium text-gray-900 truncate">
                          {user.first_name} {user.last_name}
                        </span>
                        <span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border {getRoleBadgeColor(user.role)}">
                          {getRoleLabel(user.role)}
                        </span>
                      </div>
                      <div class="mt-1 flex items-center space-x-3 text-xs text-gray-500">
                        <span class="flex items-center">
                          <Mail class="w-3 h-3 mr-1" />
                          {user.email}
                        </span>
                        {#if user.phone}
                          <span class="flex items-center">
                            <Phone class="w-3 h-3 mr-1" />
                            {user.phone}
                          </span>
                        {/if}
                      </div>
                    </div>
                  </div>
                </button>
              {/each}
            </div>
          {/if}
        </div>

        <!-- Users Pagination -->
        {#if !loading && pagination.total_pages > 1}
          <div class="flex items-center justify-between p-3 border-t border-gray-200">
            <div class="text-xs text-gray-700">
              {((pagination.page - 1) * pagination.limit) + 1} - {Math.min(pagination.page * pagination.limit, pagination.total)} de {pagination.total}
            </div>
            
            <div class="flex items-center space-x-1">
              <button
                class="p-1 border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                disabled={!pagination.has_prev || assigning}
                on:click={() => handlePageChange(pagination.page - 1)}
              >
                <ChevronLeft class="w-4 h-4" />
              </button>
              
              <span class="px-2 py-1 text-xs font-medium text-gray-700">
                {pagination.page} / {pagination.total_pages}
              </span>
              
              <button
                class="p-1 border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                disabled={!pagination.has_next || assigning}
                on:click={() => handlePageChange(pagination.page + 1)}
              >
                <ChevronRight class="w-4 h-4" />
              </button>
            </div>
          </div>
        {/if}
      </div>

      <!-- Branch Selection and Assignment -->
      <div class="w-2/5 flex flex-col">
        <div class="p-4 border-b border-gray-200">
          <h4 class="text-sm font-medium text-gray-900 mb-3">Seleccionar Sucursal</h4>
        </div>

        <!-- Branches List -->
        <div class="flex-1 overflow-y-auto">
          {#if activeBranches.length === 0}
            <div class="text-center py-12">
              <Building2 class="mx-auto h-12 w-12 text-gray-400" />
              <h3 class="mt-2 text-sm font-medium text-gray-900">No hay sucursales activas</h3>
              <p class="mt-1 text-sm text-gray-500">Debe haber al menos una sucursal activa.</p>
            </div>
          {:else}
            <div class="p-4 space-y-3">
              {#each activeBranches as branch (branch.id)}
                <button
                  type="button"
                  class="w-full p-3 text-left border border-gray-200 rounded-lg hover:border-blue-300 hover:bg-blue-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent {selectedBranch?.id === branch.id ? 'border-blue-400 bg-blue-50' : ''}"
                  on:click={() => selectedBranch = branch}
                  disabled={assigning}
                >
                  <div class="flex items-center space-x-3">
                    <div class="flex-shrink-0 h-8 w-8 rounded-full bg-blue-100 flex items-center justify-center">
                      <Building2 class="w-4 h-4 text-blue-600" />
                    </div>
                    <div class="flex-1 min-w-0">
                      <div class="text-sm font-medium text-gray-900 truncate">
                        {branch.name}
                      </div>
                      <div class="text-xs text-gray-500 truncate">
                        {branch.address}
                      </div>
                      {#if branch.phone}
                        <div class="text-xs text-gray-500">
                          {branch.phone}
                        </div>
                      {/if}
                    </div>
                  </div>
                </button>
              {/each}
            </div>
          {/if}
        </div>

        <!-- Assignment Summary -->
        {#if selectedUser && selectedBranch}
          <div class="p-4 border-t border-gray-200 bg-gray-50">
            <h5 class="text-sm font-medium text-gray-900 mb-2">Resumen de Asignación</h5>
            <div class="space-y-2 text-sm text-gray-600">
              <div>
                <span class="font-medium">Usuario:</span> {selectedUser.first_name} {selectedUser.last_name}
              </div>
              <div>
                <span class="font-medium">Sucursal:</span> {selectedBranch.name}
              </div>
              {#if selectedUser.role === 'admin'}
                <div class="flex items-center text-yellow-700 bg-yellow-100 p-2 rounded">
                  <Shield class="w-4 h-4 mr-2" />
                  <span class="text-xs">Los usuarios ADMIN tienen acceso a todas las sucursales automáticamente</span>
                </div>
              {/if}
            </div>
          </div>
        {/if}
      </div>
    </div>

    <!-- Modal Footer -->
    <div class="flex items-center justify-end space-x-3 p-6 border-t border-gray-200">
      <button
        type="button"
        class="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        on:click={handleClose}
        disabled={assigning}
      >
        Cancelar
      </button>
      <button
        type="button"
        class="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
        disabled={!selectedUser || !selectedBranch || assigning}
        on:click={handleAssignUser}
      >
        {#if assigning}
          <LoadingSpinner size="sm" class="mr-2" />
          Asignando...
        {:else}
          <UserPlus class="w-4 h-4 mr-2" />
          Asignar Usuario
        {/if}
      </button>
    </div>
  </div>
</div>