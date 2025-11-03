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
    Building2,
    MapPin,
    Phone,
    Calendar,
    Users as UsersIcon,
    UserPlus,
    UserCheck,
    UserX,
    Settings,
    Eye,
    Star,
    Crown
  } from 'lucide-svelte';
  import { branchesAPI, type Branch, type BranchUsersPaginated } from '../lib/api/branches';
  import { usersAPI, type User, type UserPaginatedResponse } from '../lib/api/users';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import { createPermissionStore } from '../lib/stores/permissions';
  import CreateBranchModal from './CreateBranchModal.svelte';
  import EditBranchModal from './EditBranchModal.svelte';
  import BranchUsersModal from './BranchUsersModal.svelte';
  import AssignUserToBranchModal from './AssignUserToBranchModal.svelte';
  import ConfirmModal from './ConfirmModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  // Permission stores
  const canCreateBranch = createPermissionStore('sucursales.create');
  const canUpdateBranch = createPermissionStore('sucursales.update');
  const canDeleteBranch = createPermissionStore('sucursales.delete');

  let activeTab: 'branches' | 'assignments' = 'branches';
  
  // Branches data
  let branches: Branch[] = [];
  let branchesLoading = false;
  let branchSearchTerm = '';
  let statusFilter: boolean | '' = '';
  
  // Branch users counts (cache)
  let branchUserCounts: Record<number, number> = {};
  
  // Modals for branches
  let showCreateBranchModal = false;
  let showEditBranchModal = false;
  let editingBranch: Branch | null = null;
  let showConfirmDeleteBranch = false;
  let branchToDelete: Branch | null = null;
  let showBranchUsersModal = false;
  let selectedBranchForUsers: Branch | null = null;
  
  // Assignment management
  let showAssignUserModal = false;
  let availableUsers: User[] = [];
  let usersPagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };
  let usersLoading = false;
  let userSearchTerm = '';
  let userRoleFilter: 'admin' | 'manager' | 'sales' | '' = '';
  let selectedUserForAssignment: User | null = null;

  // Using permission stores instead of hardcoded role check
  $: isAdmin = $canCreateBranch || $canUpdateBranch || $canDeleteBranch;
  
  $: filteredBranches = branches.filter(branch => {
    const matchesSearch = branch.name.toLowerCase().includes(branchSearchTerm.toLowerCase()) ||
                         branch.address.toLowerCase().includes(branchSearchTerm.toLowerCase()) ||
                         (branch.phone && branch.phone.toLowerCase().includes(branchSearchTerm.toLowerCase()));
    
    if (statusFilter === '') return matchesSearch;
    return matchesSearch && branch.is_active === statusFilter;
  });

  onMount(async () => {
    await loadBranches();
  });

  async function loadBranches() {
    try {
      branchesLoading = true;
      branches = await branchesAPI.getBranches();
      
      // Load user counts for each branch
      await loadBranchUserCounts();
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al cargar sucursales'
      });
    } finally {
      branchesLoading = false;
    }
  }

  async function loadBranchUserCounts() {
    try {
      const countPromises = branches.map(async (branch) => {
        try {
          const result = await branchesAPI.getBranchUsers(branch.id, { page: 1, limit: 1 });
          return { branchId: branch.id, count: result.pagination.total };
        } catch (error) {
          return { branchId: branch.id, count: 0 };
        }
      });
      
      const counts = await Promise.all(countPromises);
      branchUserCounts = counts.reduce((acc, { branchId, count }) => {
        acc[branchId] = count;
        return acc;
      }, {} as Record<number, number>);
    } catch (error) {
      console.error('Error loading branch user counts:', error);
    }
  }

  async function loadUsers() {
    try {
      usersLoading = true;
      const params = {
        page: usersPagination.page,
        limit: usersPagination.limit,
        search: userSearchTerm || undefined,
        role: userRoleFilter || undefined,
        is_active: true, // Only show active users for assignment
      };
      
      const response = await usersAPI.getUsers(params);
      availableUsers = response.users;
      usersPagination = response.pagination;
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al cargar usuarios'
      });
    } finally {
      usersLoading = false;
    }
  }

  function handleCreateBranch() {
    if (!isAdmin) {
      notifications.add({
        type: 'error',
        message: 'Solo los administradores pueden crear sucursales'
      });
      return;
    }
    showCreateBranchModal = true;
  }

  function handleEditBranch(branch: Branch) {
    if (!isAdmin) {
      notifications.add({
        type: 'error',
        message: 'Solo los administradores pueden editar sucursales'
      });
      return;
    }
    editingBranch = branch;
    showEditBranchModal = true;
  }

  function handleDeleteBranch(branch: Branch) {
    if (!isAdmin) {
      notifications.add({
        type: 'error',
        message: 'Solo los administradores pueden eliminar sucursales'
      });
      return;
    }
    branchToDelete = branch;
    showConfirmDeleteBranch = true;
  }

  function handleViewBranchUsers(branch: Branch) {
    selectedBranchForUsers = branch;
    showBranchUsersModal = true;
  }

  async function handleConfirmDeleteBranch() {
    if (!branchToDelete || !isAdmin) return;
    
    try {
      await branchesAPI.deleteBranch(branchToDelete.id);
      notifications.add({
        type: 'success',
        message: `Sucursal "${branchToDelete.name}" eliminada exitosamente`
      });
      await loadBranches();
      showConfirmDeleteBranch = false;
      branchToDelete = null;
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al eliminar sucursal'
      });
    }
  }

  async function handleBranchCreated() {
    showCreateBranchModal = false;
    await loadBranches();
  }

  async function handleBranchUpdated() {
    showEditBranchModal = false;
    editingBranch = null;
    await loadBranches();
  }

  function handleAssignUser() {
    showAssignUserModal = true;
    loadUsers();
  }

  async function handleUserAssigned() {
    showAssignUserModal = false;
    selectedUserForAssignment = null;
    await loadBranchUserCounts();
  }

  function formatDate(dateString: string) {
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  }

  function getBadgeColor(isActive: boolean) {
    return isActive 
      ? 'bg-green-100 text-green-800 border-green-200' 
      : 'bg-red-100 text-red-800 border-red-200';
  }

  async function handleSetAsMainBranch(branch: Branch) {
    if (!isAdmin) {
      notifications.add({
        type: 'error',
        message: 'Solo los administradores pueden establecer sucursales como principales'
      });
      return;
    }
    
    if (!branch.is_active) {
      notifications.add({
        type: 'error',
        message: 'No se puede establecer como principal una sucursal inactiva'
      });
      return;
    }

    try {
      const result = await branchesAPI.setAsMainBranch(branch.id);
      notifications.add({
        type: 'success',
        message: result.message
      });
      await loadBranches();
    } catch (error) {
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al establecer sucursal como principal'
      });
    }
  }
</script>

<div class="min-h-screen bg-gray-50 p-4 md:p-6 lg:p-8">
  <div class="max-w-7xl mx-auto">
    <!-- Header -->
    <div class="mb-8">
      <h1 class="text-3xl font-bold text-gray-900 mb-2">Gestión de Sucursales</h1>
      <p class="text-gray-600">Administra las sucursales y asignaciones de usuarios</p>
    </div>

    <!-- Tabs -->
    <div class="mb-6">
      <div class="border-b border-gray-200">
        <nav class="-mb-px flex space-x-8">
          <button
            class="py-2 px-1 border-b-2 font-medium text-sm {activeTab === 'branches' 
              ? 'border-blue-500 text-blue-600' 
              : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'}"
            on:click={() => activeTab = 'branches'}
          >
            <Building2 class="w-4 h-4 inline mr-2" />
            Sucursales
          </button>
          <button
            class="py-2 px-1 border-b-2 font-medium text-sm {activeTab === 'assignments' 
              ? 'border-blue-500 text-blue-600' 
              : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'}"
            on:click={() => activeTab = 'assignments'}
          >
            <UserPlus class="w-4 h-4 inline mr-2" />
            Asignaciones
          </button>
        </nav>
      </div>
    </div>

    <!-- Branches Tab -->
    {#if activeTab === 'branches'}
      <div class="bg-white rounded-lg shadow-sm border border-gray-200">
        <!-- Branches Header -->
        <div class="p-6 border-b border-gray-200">
          <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div class="flex-1">
              <div class="relative max-w-md">
                <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <input
                  type="text"
                  placeholder="Buscar sucursales..."
                  class="pl-10 pr-4 py-2 w-full border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  bind:value={branchSearchTerm}
                />
              </div>
            </div>
            
            <div class="flex items-center gap-3">
              <!-- Status Filter -->
              <select 
                bind:value={statusFilter}
                class="px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="">Todos los estados</option>
                <option value={true}>Activos</option>
                <option value={false}>Inactivos</option>
              </select>

              {#if $canCreateBranch}
                <button
                  on:click={handleCreateBranch}
                  class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  <Plus class="w-4 h-4 mr-2" />
                  Nueva Sucursal
                </button>
              {/if}
            </div>
          </div>
        </div>

        <!-- Branches Table -->
        <div class="overflow-hidden">
          {#if branchesLoading}
            <div class="flex justify-center items-center py-12">
              <LoadingSpinner />
            </div>
          {:else if filteredBranches.length === 0}
            <div class="text-center py-12">
              <Building2 class="mx-auto h-12 w-12 text-gray-400" />
              <h3 class="mt-2 text-sm font-medium text-gray-900">No hay sucursales</h3>
              <p class="mt-1 text-sm text-gray-500">
                {branchSearchTerm ? 'No se encontraron sucursales que coincidan con tu búsqueda.' : 'Comienza creando tu primera sucursal.'}
              </p>
            </div>
          {:else}
            <div class="overflow-x-auto">
              <table class="min-w-full divide-y divide-gray-200">
                <thead class="bg-gray-50">
                  <tr>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Sucursal
                    </th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Dirección
                    </th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Teléfono
                    </th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Usuarios
                    </th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Estado
                    </th>
                    <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Creada
                    </th>
                    <th class="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Acciones
                    </th>
                  </tr>
                </thead>
                <tbody class="bg-white divide-y divide-gray-200">
                  {#each filteredBranches as branch (branch.id)}
                    <tr class="hover:bg-gray-50">
                      <td class="px-6 py-4 whitespace-nowrap">
                        <div class="flex items-center">
                          <div class="flex-shrink-0 h-8 w-8">
                            <div class="h-8 w-8 rounded-full bg-blue-100 flex items-center justify-center">
                              <Building2 class="w-4 h-4 text-blue-600" />
                            </div>
                          </div>
                          <div class="ml-4">
                            <div class="flex items-center gap-2">
                              <div class="text-sm font-medium text-gray-900">{branch.name}</div>
                              {#if branch.is_main}
                                <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-yellow-100 text-yellow-800 border border-yellow-200">
                                  <Crown class="w-3 h-3 mr-1" />
                                  Principal
                                </span>
                              {/if}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td class="px-6 py-4">
                        <div class="flex items-center text-sm text-gray-600">
                          <MapPin class="w-4 h-4 mr-1 text-gray-400 flex-shrink-0" />
                          <span class="truncate max-w-xs" title={branch.address}>{branch.address}</span>
                        </div>
                      </td>
                      <td class="px-6 py-4 whitespace-nowrap">
                        <div class="flex items-center text-sm text-gray-600">
                          <Phone class="w-4 h-4 mr-1 text-gray-400" />
                          {branch.phone || 'No especificado'}
                        </div>
                      </td>
                      <td class="px-6 py-4 whitespace-nowrap">
                        <button
                          on:click={() => handleViewBranchUsers(branch)}
                          class="inline-flex items-center text-sm text-blue-600 hover:text-blue-800 cursor-pointer"
                        >
                          <UsersIcon class="w-4 h-4 mr-1" />
                          {branchUserCounts[branch.id] || 0} usuarios
                        </button>
                      </td>
                      <td class="px-6 py-4 whitespace-nowrap">
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border {getBadgeColor(branch.is_active)}">
                          {branch.is_active ? 'Activa' : 'Inactiva'}
                        </span>
                      </td>
                      <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        <div class="flex items-center">
                          <Calendar class="w-4 h-4 mr-1 text-gray-400" />
                          {formatDate(branch.created_at)}
                        </div>
                      </td>
                      <td class="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                        <div class="flex items-center justify-end space-x-2">
                          <button
                            on:click={() => handleViewBranchUsers(branch)}
                            class="text-blue-600 hover:text-blue-900 p-1 rounded"
                            title="Ver usuarios"
                          >
                            <Eye class="w-4 h-4" />
                          </button>
                          {#if $canUpdateBranch && !branch.is_main && branch.is_active}
                            <button
                              on:click={() => handleSetAsMainBranch(branch)}
                              class="text-yellow-600 hover:text-yellow-900 p-1 rounded"
                              title="Establecer como principal"
                            >
                              <Crown class="w-4 h-4" />
                            </button>
                          {/if}
                          {#if $canUpdateBranch}
                            <button
                              on:click={() => handleEditBranch(branch)}
                              class="text-indigo-600 hover:text-indigo-900 p-1 rounded"
                              title="Editar"
                            >
                              <Edit class="w-4 h-4" />
                            </button>
                          {/if}
                          {#if $canDeleteBranch}
                            <button
                              on:click={() => handleDeleteBranch(branch)}
                              class="text-red-600 hover:text-red-900 p-1 rounded"
                              title="Eliminar"
                            >
                              <Trash2 class="w-4 h-4" />
                            </button>
                          {/if}
                        </div>
                      </td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
          {/if}
        </div>
      </div>
    {/if}

    <!-- Assignments Tab -->
    {#if activeTab === 'assignments'}
      <div class="bg-white rounded-lg shadow-sm border border-gray-200">
        <!-- Assignment Header -->
        <div class="p-6 border-b border-gray-200">
          <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h2 class="text-lg font-medium text-gray-900">Gestión de Asignaciones</h2>
              <p class="text-sm text-gray-500 mt-1">Asigna usuarios a sucursales específicas</p>
            </div>
            
            {#if $canUpdateBranch}
              <button
                on:click={handleAssignUser}
                class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500"
              >
                <UserPlus class="w-4 h-4 mr-2" />
                Asignar Usuario
              </button>
            {/if}
          </div>
        </div>

        <!-- Assignment Content -->
        <div class="p-6">
          <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {#each branches as branch (branch.id)}
              <div class="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                <div class="flex items-center justify-between mb-3">
                  <div class="flex items-center gap-2">
                    <h3 class="text-lg font-medium text-gray-900">{branch.name}</h3>
                    {#if branch.is_main}
                      <span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-yellow-100 text-yellow-800 border border-yellow-200">
                        <Crown class="w-3 h-3 mr-1" />
                        Principal
                      </span>
                    {/if}
                  </div>
                  <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getBadgeColor(branch.is_active)}">
                    {branch.is_active ? 'Activa' : 'Inactiva'}
                  </span>
                </div>
                <p class="text-sm text-gray-500 mb-2 flex items-center">
                  <MapPin class="w-4 h-4 mr-1" />
                  {branch.address}
                </p>
                {#if branch.phone}
                  <p class="text-sm text-gray-500 mb-3 flex items-center">
                    <Phone class="w-4 h-4 mr-1" />
                    {branch.phone}
                  </p>
                {/if}
                <button
                  on:click={() => handleViewBranchUsers(branch)}
                  class="w-full inline-flex items-center justify-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  <UsersIcon class="w-4 h-4 mr-2" />
                  {branchUserCounts[branch.id] || 0} usuarios asignados
                </button>
              </div>
            {/each}
          </div>
        </div>
      </div>
    {/if}
  </div>
</div>

<!-- Modals -->
{#if showCreateBranchModal}
  <CreateBranchModal 
    on:close={() => showCreateBranchModal = false}
    on:created={handleBranchCreated}
  />
{/if}

{#if showEditBranchModal && editingBranch}
  <EditBranchModal 
    branch={editingBranch}
    on:close={() => { showEditBranchModal = false; editingBranch = null; }}
    on:updated={handleBranchUpdated}
  />
{/if}

{#if showBranchUsersModal && selectedBranchForUsers}
  <BranchUsersModal
    branch={selectedBranchForUsers}
    on:close={() => { showBranchUsersModal = false; selectedBranchForUsers = null; }}
    on:user-assigned={() => loadBranchUserCounts()}
  />
{/if}

{#if showAssignUserModal}
  <AssignUserToBranchModal
    {branches}
    on:close={() => showAssignUserModal = false}
    on:assigned={handleUserAssigned}
  />
{/if}

{#if showConfirmDeleteBranch && branchToDelete}
  <ConfirmModal
    title="Eliminar Sucursal"
    message="¿Estás seguro de que deseas eliminar la sucursal '{branchToDelete.name}'? Esta acción no se puede deshacer."
    confirmText="Eliminar"
    confirmClass="bg-red-600 hover:bg-red-700 focus:ring-red-500"
    on:close={() => { showConfirmDeleteBranch = false; branchToDelete = null; }}
    on:confirm={handleConfirmDeleteBranch}
  />
{/if}