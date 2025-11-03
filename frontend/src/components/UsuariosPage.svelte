<script lang="ts">
  import { onMount } from 'svelte';
  import { 
    Plus, 
    Search, 
    Edit, 
    Trash2, 
    MoreVertical,
    ChevronLeft,
    ChevronRight,
    User,
    Mail,
    Phone,
    Calendar,
    Shield,
    UserCheck,
    UserX,
    AlertTriangle
  } from 'lucide-svelte';
  import { usersAPI, type User, type UserPaginatedResponse, type UserListParams } from '../lib/api/users';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import CreateUserModal from './CreateUserModal.svelte';
  import EditUserModal from './EditUserModal.svelte';
  import ConfirmModal from './ConfirmModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let users: User[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };
  
  let loading = false;
  let searchTerm = '';
  let roleFilter: 'admin' | 'manager' | 'sales' | '' = '';
  let statusFilter: boolean | '' = '';
  
  // Modals
  let showCreateModal = false;
  let showEditModal = false;
  let editingUser: User | null = null;
  let showConfirmDelete = false;
  let userToDelete: User | null = null;

  const roleLabels = {
    admin: 'Administrador',
    ADMIN: 'Administrador',
    manager: 'Gerente',
    MANAGER: 'Gerente',
    sales: 'Ventas',
    SALES: 'Ventas'
  };

  /**
   * Obtener el nombre del rol a mostrar
   * Prioriza el sistema nuevo de roles (role_name)
   */
  const getRoleDisplayName = (user: User): string => {
    // Si tiene role_name del nuevo sistema, usarlo
    if (user.role_name) {
      return user.role_name;
    }

    // Si no tiene role_id, mostrar "Sin Rol"
    if (!user.role_id) {
      return 'Sin Rol';
    }

    // Fallback al sistema antiguo
    return roleLabels[user.role] || user.role;
  };

  const getRoleBadgeClass = (user: User) => {
    // Si no tiene role_id, usar estilo de "Sin Rol"
    if (!user.role_id) {
      return 'bg-amber-50 text-amber-700 ring-amber-600/20';
    }

    const role = user.role;
    switch (role) {
      case 'admin':
      case 'ADMIN':
        return 'bg-red-50 text-red-700 ring-red-600/20';
      case 'manager':
      case 'MANAGER':
        return 'bg-blue-50 text-blue-700 ring-blue-600/20';
      case 'sales':
      case 'SALES':
        return 'bg-emerald-50 text-emerald-700 ring-emerald-600/20';
      default:
        return 'bg-slate-50 text-slate-700 ring-slate-600/20';
    }
  };

  const getStatusBadgeClass = (isActive: boolean) => {
    return isActive 
      ? 'bg-green-100 text-green-800' 
      : 'bg-red-100 text-red-800';
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  async function loadUsers() {
    if (loading) return;
    
    loading = true;
    try {
      const params: UserListParams = {
        page: pagination.page,
        limit: pagination.limit,
        search: searchTerm || undefined,
        role: roleFilter || undefined,
        is_active: statusFilter === '' ? undefined : statusFilter,
        order_by: 'created_at',
        order_direction: 'desc'
      };

      const response = await usersAPI.getUsers(params);
      users = response.users;
      pagination = response.pagination;
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar usuarios',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleSearch() {
    pagination.page = 1;
    loadUsers();
  }

  function handleFilterChange() {
    pagination.page = 1;
    loadUsers();
  }

  function goToPage(page: number) {
    pagination.page = page;
    loadUsers();
  }

  function openCreateModal() {
    showCreateModal = true;
  }

  function openEditModal(user: User) {
    editingUser = user;
    showEditModal = true;
  }

  function openDeleteConfirm(user: User) {
    userToDelete = user;
    showConfirmDelete = true;
  }

  async function handleDeleteUser() {
    if (!userToDelete || !$currentUser) return;

    try {
      await usersAPI.deleteUser(userToDelete.id, $currentUser.id);
      
      notifications.add({
        type: 'success',
        title: 'Usuario eliminado',
        message: `El usuario ${userToDelete.username} ha sido eliminado exitosamente`,
        duration: 3000
      });
      
      showConfirmDelete = false;
      userToDelete = null;
      loadUsers();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al eliminar usuario',
        duration: 5000
      });
    }
  }

  async function toggleUserStatus(user: User) {
    try {
      if (user.is_active) {
        await usersAPI.deactivateUser(user.id);
        notifications.add({
          type: 'success',
          title: 'Usuario desactivado',
          message: `El usuario ${user.username} ha sido desactivado`,
          duration: 3000
        });
      } else {
        await usersAPI.activateUser(user.id);
        notifications.add({
          type: 'success',
          title: 'Usuario activado',
          message: `El usuario ${user.username} ha sido activado`,
          duration: 3000
        });
      }
      
      loadUsers();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cambiar estado del usuario',
        duration: 5000
      });
    }
  }

  function handleUserCreated() {
    showCreateModal = false;
    loadUsers();
  }

  function handleUserUpdated() {
    showEditModal = false;
    editingUser = null;
    loadUsers();
  }

  onMount(() => {
    loadUsers();
  });
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="">
      <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div class="space-y-1">
          <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
            Gestión de Usuarios
          </h1>
          <p class="text-slate-600 text-sm">Administra los usuarios del sistema de manera eficiente</p>
        </div>
        <button
          on:click={openCreateModal}
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5"
        >
          <Plus class="h-4 w-4" />
          <span class="hidden sm:inline">Nuevo Usuario</span>
          <span class="sm:hidden">Nuevo</span>
        </button>
      </div>
    </div>
  </div>

  <!-- Main Content -->
  <div class="space-y-6">

    <!-- Modern Filters Card -->
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <div class="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
        <!-- Search with modern styling -->
        <div class="md:col-span-2">
          <label class="block text-sm font-medium text-slate-700 mb-2">Buscar usuarios</label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={searchTerm}
              on:keyup={(e) => e.key === 'Enter' && handleSearch()}
              type="text"
              placeholder="Nombre, email, username..."
              class="block w-full pl-10 pr-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
            />
          </div>
        </div>

        <!-- Role Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Rol</label>
          <select
            bind:value={roleFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            <option value="admin">Administrador</option>
            <option value="manager">Gerente</option>
            <option value="sales">Ventas</option>
          </select>
        </div>

        <!-- Status Filter -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2">Estado</label>
          <select
            bind:value={statusFilter}
            on:change={handleFilterChange}
            class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white/50"
          >
            <option value="">Todos</option>
            <option value={true}>Activos</option>
            <option value={false}>Inactivos</option>
          </select>
        </div>
      </div>
    </div>

  <!-- Loading -->
  {#if loading}
    <div class="flex justify-center items-center h-64">
      <LoadingSpinner />
    </div>
  {:else}
    <!-- Modern Users Table -->
    <div class="bg-white rounded-lg border border-gray-200 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="min-w-full">
          <thead class="bg-gradient-to-r from-slate-50 to-slate-100/80 border-b border-slate-200/60">
            <tr>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Usuario
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden sm:table-cell">
                Contacto
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Rol
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                Estado
              </th>
              <th class="px-6 py-4 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider hidden lg:table-cell">
                Creado
              </th>
              <th class="px-6 py-4 text-center text-xs font-semibold text-slate-600 uppercase tracking-wider">
                Acciones
              </th>
            </tr>
          </thead>
          <tbody class="bg-white/50 divide-y divide-slate-200/60">
            {#each users as user (user.id)}
              <tr class="hover:bg-slate-50/50 transition-colors duration-150">
                <!-- User Info -->
                <td class="px-6 py-4">
                  <div class="flex items-center">
                    <div class="flex-shrink-0">
                      <div class="h-11 w-11 rounded-full bg-gradient-to-br from-primary-500 to-primary-600 flex items-center justify-center ring-2 ring-white shadow-sm">
                        <User class="h-5 w-5 text-white" />
                      </div>
                    </div>
                    <div class="ml-4">
                      <div class="text-sm font-semibold text-slate-900">
                        {user.first_name} {user.last_name}
                      </div>
                      <div class="text-xs text-slate-500">@{user.username}</div>
                      <!-- Show email on mobile when contact column is hidden -->
                      <div class="text-xs text-slate-500 sm:hidden mt-1">
                        <Mail class="h-3 w-3 inline mr-1" />
                        {user.email}
                      </div>
                    </div>
                  </div>
                </td>
                
                <!-- Contact Info (hidden on mobile) -->
                <td class="px-6 py-4 hidden sm:table-cell">
                  <div class="space-y-1">
                    <div class="flex items-center text-sm text-slate-700">
                      <Mail class="h-3.5 w-3.5 text-slate-400 mr-2 flex-shrink-0" />
                      <span class="truncate">{user.email}</span>
                    </div>
                    {#if user.phone}
                      <div class="flex items-center text-sm text-slate-600">
                        <Phone class="h-3.5 w-3.5 text-slate-400 mr-2 flex-shrink-0" />
                        <span>{user.phone}</span>
                      </div>
                    {/if}
                  </div>
                </td>
                
                <!-- Role -->
                <td class="px-6 py-4">
                  <span class="inline-flex px-3 py-1 text-xs font-medium rounded-full ring-1 ring-inset {getRoleBadgeClass(user)}">
                    {getRoleDisplayName(user)}
                  </span>
                </td>
                
                <!-- Status (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="flex items-center">
                    <div class="h-2 w-2 rounded-full mr-2 {user.is_active ? 'bg-green-400' : 'bg-red-400'}"></div>
                    <span class="text-sm font-medium {user.is_active ? 'text-green-700' : 'text-red-700'}">
                      {user.is_active ? 'Activo' : 'Inactivo'}
                    </span>
                  </div>
                </td>
                
                <!-- Created Date (hidden on mobile) -->
                <td class="px-6 py-4 hidden lg:table-cell">
                  <div class="text-sm text-slate-500">
                    <Calendar class="h-3.5 w-3.5 inline mr-1" />
                    {formatDate(user.created_at)}
                  </div>
                </td>
                
                <!-- Modern Actions -->
                <td class="px-6 py-4 text-center">
                  <div class="flex items-center justify-center space-x-1">
                    <button
                      on:click={() => openEditModal(user)}
                      class="p-2 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-all duration-150 tooltip"
                      title="Editar usuario"
                    >
                      <Edit class="h-4 w-4" />
                    </button>
                    
                    <button
                      on:click={() => toggleUserStatus(user)}
                      class="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-all duration-150"
                      title={user.is_active ? 'Desactivar usuario' : 'Activar usuario'}
                    >
                      {#if user.is_active}
                        <UserX class="h-4 w-4" />
                      {:else}
                        <UserCheck class="h-4 w-4" />
                      {/if}
                    </button>
                    
                    <button
                      on:click={() => openDeleteConfirm(user)}
                      class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all duration-150"
                      title="Eliminar usuario"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                </td>
              </tr>
            {:else}
              <tr>
                <td colspan="6" class="px-6 py-16 text-center">
                  <div class="flex flex-col items-center">
                    <div class="h-16 w-16 rounded-full bg-slate-100 flex items-center justify-center mb-4">
                      <User class="h-8 w-8 text-slate-400" />
                    </div>
                    <h3 class="text-sm font-semibold text-slate-900 mb-1">No se encontraron usuarios</h3>
                    <p class="text-sm text-slate-500 mb-4">
                      {searchTerm || roleFilter || statusFilter !== '' ? 'Intenta cambiar los filtros o crear un nuevo usuario' : 'Comienza creando tu primer usuario'}
                    </p>
                    {#if !searchTerm && !roleFilter && statusFilter === ''}
                      <button
                        on:click={openCreateModal}
                        class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors"
                      >
                        <Plus class="h-4 w-4" />
                        Crear Usuario
                      </button>
                    {/if}
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Modern Pagination -->
      {#if pagination.total_pages > 1}
        <div class="bg-white/50 backdrop-blur-sm px-6 py-4 flex items-center justify-between border-t border-slate-200/60">
          <!-- Mobile pagination -->
          <div class="flex-1 flex justify-between sm:hidden">
            <button
              on:click={() => goToPage(pagination.page - 1)}
              disabled={!pagination.has_prev}
              class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium rounded-xl text-slate-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft class="h-4 w-4" />
              Anterior
            </button>
            <button
              on:click={() => goToPage(pagination.page + 1)}
              disabled={!pagination.has_next}
              class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium rounded-xl text-slate-700 bg-white/80 hover:bg-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Siguiente
              <ChevronRight class="h-4 w-4" />
            </button>
          </div>
          
          <!-- Desktop pagination -->
          <div class="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
            <div>
              <p class="text-sm text-slate-600">
                Mostrando
                <span class="font-semibold text-slate-900">{(pagination.page - 1) * pagination.limit + 1}</span>
                -
                <span class="font-semibold text-slate-900">{Math.min(pagination.page * pagination.limit, pagination.total)}</span>
                de
                <span class="font-semibold text-slate-900">{pagination.total}</span>
                usuarios
              </p>
            </div>
            
            <nav class="flex items-center space-x-1">
              <button
                on:click={() => goToPage(pagination.page - 1)}
                disabled={!pagination.has_prev}
                class="p-2 rounded-lg border border-slate-300 bg-white/80 hover:bg-white text-slate-500 hover:text-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <ChevronLeft class="h-4 w-4" />
              </button>
              
              {#each Array(Math.min(5, pagination.total_pages)).fill(0) as _, i}
                {@const page = i + Math.max(1, pagination.page - 2)}
                {#if page <= pagination.total_pages}
                  <button
                    on:click={() => goToPage(page)}
                    class="px-3 py-2 text-sm font-medium rounded-lg transition-all {page === pagination.page 
                      ? 'bg-primary-600 text-white shadow-sm' 
                      : 'bg-white/80 border border-slate-300 text-slate-700 hover:bg-white hover:text-slate-900'}"
                  >
                    {page}
                  </button>
                {/if}
              {/each}
              
              <button
                on:click={() => goToPage(pagination.page + 1)}
                disabled={!pagination.has_next}
                class="p-2 rounded-lg border border-slate-300 bg-white/80 hover:bg-white text-slate-500 hover:text-slate-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                <ChevronRight class="h-4 w-4" />
              </button>
            </nav>
          </div>
        </div>
      {/if}
    </div>
  {/if}
  </div>
</div>

<!-- Modals -->
{#if showCreateModal}
  <CreateUserModal 
    on:created={handleUserCreated}
    on:close={() => showCreateModal = false} 
  />
{/if}

{#if showEditModal && editingUser}
  <EditUserModal 
    user={editingUser}
    on:updated={handleUserUpdated}
    on:close={() => { showEditModal = false; editingUser = null; }} 
  />
{/if}

{#if showConfirmDelete && userToDelete}
  <ConfirmModal
    title="Confirmar eliminación"
    message="¿Estás seguro de que deseas eliminar al usuario {userToDelete.username}? Esta acción se puede deshacer más tarde."
    confirmText="Eliminar"
    confirmClass="bg-red-600 hover:bg-red-700"
    icon={AlertTriangle}
    iconClass="text-red-600"
    on:confirm={handleDeleteUser}
    on:cancel={() => { showConfirmDelete = false; userToDelete = null; }}
  />
{/if}