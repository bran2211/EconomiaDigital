<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { 
    X, 
    Users as UsersIcon, 
    User,
    Mail,
    Phone,
    Shield,
    Search,
    ChevronLeft,
    ChevronRight,
    UserMinus,
    RefreshCw
  } from 'lucide-svelte';
  import { branchesAPI, type Branch, type UserResponse } from '../lib/api/branches';
  import { currentUser } from '../lib/stores/auth';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import ConfirmModal from './ConfirmModal.svelte';

  export let branch: Branch;

  const dispatch = createEventDispatcher();

  let users: UserResponse[] = [];
  let loading = false;
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };
  let searchTerm = '';
  let showConfirmRemove = false;
  let userToRemove: UserResponse | null = null;

  $: isAdmin = $currentUser?.role === 'admin';
  
  $: filteredUsers = users.filter(user => {
    if (!searchTerm) return true;
    const search = searchTerm.toLowerCase();
    return (
      user.first_name.toLowerCase().includes(search) ||
      user.last_name.toLowerCase().includes(search) ||
      user.email.toLowerCase().includes(search) ||
      user.username.toLowerCase().includes(search)
    );
  });

  onMount(async () => {
    await loadUsers();
  });

  async function loadUsers() {
    try {
      loading = true;
      const response = await branchesAPI.getBranchUsers(branch.id, {
        page: pagination.page,
        limit: pagination.limit
      });
      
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

  function handleRemoveUser(user: UserResponse) {
    if (!isAdmin) {
      notifications.add({
        type: 'error',
        message: 'Solo los administradores pueden remover usuarios'
      });
      return;
    }
    
    if (user.role === 'admin') {
      notifications.add({
        type: 'info',
        message: 'Los usuarios ADMIN tienen acceso a todas las sucursales automáticamente'
      });
      return;
    }
    
    userToRemove = user;
    showConfirmRemove = true;
  }

  async function handleConfirmRemoveUser() {
    if (!userToRemove || !isAdmin) return;

    try {
      await branchesAPI.removeUserFromBranch(userToRemove.id, branch.id);
      
      notifications.add({
        type: 'success',
        message: `Usuario ${userToRemove.first_name} ${userToRemove.last_name} removido de la sucursal`
      });
      
      await loadUsers();
      dispatch('user-assigned'); // Refresh parent data
      showConfirmRemove = false;
      userToRemove = null;
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al remover usuario'
      });
    }
  }

  function handleClose() {
    if (!loading) {
      dispatch('close');
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && !loading) {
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
    class="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col"
    on:click|stopPropagation
  >
    <!-- Modal Header -->
    <div class="flex items-center justify-between p-6 border-b border-gray-200">
      <div class="flex items-center">
        <div class="flex-shrink-0 h-8 w-8 rounded-full bg-blue-100 flex items-center justify-center mr-3">
          <UsersIcon class="w-4 h-4 text-blue-600" />
        </div>
        <div>
          <h3 class="text-lg font-medium text-gray-900">Usuarios de {branch.name}</h3>
          <p class="text-sm text-gray-500">{pagination.total} usuarios asignados</p>
        </div>
      </div>
      <div class="flex items-center space-x-2">
        <button
          type="button"
          class="text-gray-400 hover:text-gray-600 p-1 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          on:click={loadUsers}
          disabled={loading}
          title="Actualizar"
        >
          <RefreshCw class="w-5 h-5" />
        </button>
        <button
          type="button"
          class="text-gray-400 hover:text-gray-600 focus:outline-none"
          on:click={handleClose}
          disabled={loading}
        >
          <X class="w-6 h-6" />
        </button>
      </div>
    </div>

    <!-- Search -->
    <div class="p-4 border-b border-gray-200">
      <div class="relative max-w-md">
        <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
        <input
          type="text"
          placeholder="Buscar usuarios..."
          class="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          bind:value={searchTerm}
        />
      </div>
    </div>

    <!-- Modal Body -->
    <div class="flex-1 overflow-y-auto">
      {#if loading}
        <div class="flex justify-center items-center py-12">
          <LoadingSpinner />
        </div>
      {:else if filteredUsers.length === 0}
        <div class="text-center py-12">
          <UsersIcon class="mx-auto h-12 w-12 text-gray-400" />
          <h3 class="mt-2 text-sm font-medium text-gray-900">
            {searchTerm ? 'No se encontraron usuarios' : 'No hay usuarios asignados'}
          </h3>
          <p class="mt-1 text-sm text-gray-500">
            {searchTerm 
              ? 'No hay usuarios que coincidan con tu búsqueda.' 
              : 'Esta sucursal no tiene usuarios asignados actualmente.'}
          </p>
        </div>
      {:else}
        <div class="divide-y divide-gray-200">
          {#each filteredUsers as user (user.id)}
            <div class="p-4 hover:bg-gray-50">
              <div class="flex items-center justify-between">
                <div class="flex items-center space-x-4">
                  <!-- Avatar -->
                  <div class="flex-shrink-0 h-10 w-10 rounded-full bg-gray-100 flex items-center justify-center">
                    <User class="w-5 h-5 text-gray-600" />
                  </div>
                  
                  <!-- User Info -->
                  <div class="flex-1 min-w-0">
                    <div class="flex items-center space-x-2">
                      <h4 class="text-sm font-medium text-gray-900 truncate">
                        {user.first_name} {user.last_name}
                      </h4>
                      <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border {getRoleBadgeColor(user.role)}">
                        {getRoleLabel(user.role)}
                      </span>
                      {#if user.role === 'admin'}
                        <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800 border border-yellow-200">
                          <Shield class="w-3 h-3 mr-1" />
                          Acceso Total
                        </span>
                      {/if}
                    </div>
                    <div class="mt-1 flex items-center space-x-4 text-sm text-gray-500">
                      <div class="flex items-center">
                        <Mail class="w-4 h-4 mr-1" />
                        {user.email}
                      </div>
                      {#if user.phone}
                        <div class="flex items-center">
                          <Phone class="w-4 h-4 mr-1" />
                          {user.phone}
                        </div>
                      {/if}
                    </div>
                  </div>
                </div>
                
                <!-- Actions -->
                <div class="flex items-center space-x-2">
                  {#if isAdmin && user.role !== 'admin'}
                    <button
                      type="button"
                      class="text-red-600 hover:text-red-800 p-1 rounded focus:outline-none focus:ring-2 focus:ring-red-500"
                      on:click={() => handleRemoveUser(user)}
                      title="Remover de sucursal"
                    >
                      <UserMinus class="w-4 h-4" />
                    </button>
                  {/if}
                </div>
              </div>
            </div>
          {/each}
        </div>
      {/if}
    </div>

    <!-- Pagination -->
    {#if !loading && pagination.total_pages > 1}
      <div class="flex items-center justify-between p-4 border-t border-gray-200">
        <div class="text-sm text-gray-700">
          Mostrando {((pagination.page - 1) * pagination.limit) + 1} - {Math.min(pagination.page * pagination.limit, pagination.total)} de {pagination.total} usuarios
        </div>
        
        <div class="flex items-center space-x-2">
          <button
            class="p-2 border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            disabled={!pagination.has_prev}
            on:click={() => handlePageChange(pagination.page - 1)}
          >
            <ChevronLeft class="w-4 h-4" />
          </button>
          
          <span class="px-3 py-1 text-sm font-medium text-gray-700">
            {pagination.page} / {pagination.total_pages}
          </span>
          
          <button
            class="p-2 border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            disabled={!pagination.has_next}
            on:click={() => handlePageChange(pagination.page + 1)}
          >
            <ChevronRight class="w-4 h-4" />
          </button>
        </div>
      </div>
    {/if}
  </div>
</div>

<!-- Confirm Remove Modal -->
{#if showConfirmRemove && userToRemove}
  <ConfirmModal
    title="Remover Usuario"
    message="¿Estás seguro de que deseas remover a {userToRemove.first_name} {userToRemove.last_name} de la sucursal {branch.name}?"
    confirmText="Remover"
    confirmClass="bg-red-600 hover:bg-red-700 focus:ring-red-500"
    on:close={() => { showConfirmRemove = false; userToRemove = null; }}
    on:confirm={handleConfirmRemoveUser}
  />
{/if}