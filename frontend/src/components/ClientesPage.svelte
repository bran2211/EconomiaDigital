<script lang="ts">
  import { onMount } from 'svelte';
  import { Plus, Search, User, Edit, Trash2, AlertTriangle } from 'lucide-svelte';
  import { clientesAPI, type Cliente, type ClienteListItem } from '../lib/api/clientes';
  import { notifications } from '../lib/stores/notifications';
  import CreateClienteModal from './CreateClienteModal.svelte';
  import EditClienteModal from './EditClienteModal.svelte';
  import ConfirmModal from './ConfirmModal.svelte';

  let clientes: ClienteListItem[] = [];
  let filteredClientes: ClienteListItem[] = [];
  let loading = false;
  let searchTerm = '';
  let showCreateModal = false;
  let showEditModal = false;
  let selectedCliente: Cliente | null = null;
  let showConfirmDelete = false;
  let clienteToDelete: ClienteListItem | null = null;

  $: {
    if (searchTerm.trim() === '') {
      filteredClientes = clientes;
    } else {
      const term = searchTerm.toLowerCase();
      filteredClientes = clientes.filter(cliente => 
        cliente.nombre_completo.toLowerCase().includes(term) ||
        cliente.email?.toLowerCase().includes(term) ||
        cliente.telefono.includes(term)
      );
    }
  }

  onMount(() => {
    loadClientes();
  });

  async function loadClientes() {
    loading = true;
    try {
      const response = await clientesAPI.getAll();
      clientes = response.items || [];
    } catch (error) {
      console.error('Error loading clientes:', error);
      clientes = [];
      notifications.add({
        type: 'error',
        message: 'Error al cargar los clientes'
      });
    } finally {
      loading = false;
    }
  }

  function handleSearchInput(event: Event) {
    const target = event.target as HTMLInputElement;
    searchTerm = target.value;
  }

  function openCreateModal() {
    console.log('openCreateModal called');
    showCreateModal = true;
  }

  function closeCreateModal() {
    console.log('closeCreateModal called');
    showCreateModal = false;
  }

  async function openEditModal(clienteListItem: ClienteListItem) {
    try {
      selectedCliente = await clientesAPI.getById(clienteListItem.id);
      showEditModal = true;
    } catch (error) {
      console.error('Error loading cliente for edit:', error);
      notifications.add({
        type: 'error',
        message: 'Error al cargar los datos del cliente'
      });
    }
  }

  function closeEditModal() {
    showEditModal = false;
    selectedCliente = null;
  }

  async function handleClienteCreated(event: CustomEvent<Cliente>) {
    const newCliente = event.detail;
    console.log('handleClienteCreated called with:', newCliente);
    
    // Optimistic update: Add new cliente to current list
    if (clientes && Array.isArray(clientes.items)) {
      clientes.items.unshift({
        id: newCliente.id,
        codigo: newCliente.codigo,
        nombre_completo: newCliente.nombre_completo,
        email: newCliente.email,
        telefono: newCliente.telefono,
        tiene_credito: newCliente.tiene_credito,
        limite_credito: newCliente.limite_credito,
        score_riesgo: newCliente.score_riesgo,
        lista_negra: newCliente.lista_negra,
        is_status: newCliente.is_status,
        sucursal_id: newCliente.sucursal_id,
        created_at: newCliente.created_at
      });
      
      // Update pagination
      clientes.total += 1;
      clientes = { ...clientes }; // Trigger reactivity
    }
    
    // Success notification is already shown by CreateClienteModal
    showCreateModal = false;
  }

  async function handleClienteUpdated(event: CustomEvent<Cliente>) {
    console.log('handleClienteUpdated called with:', event.detail);
    // Recargar la lista de clientes después de actualizar
    await loadClientes();
    notifications.add({
      type: 'success',
      message: 'Cliente actualizado exitosamente'
    });
  }

  function openDeleteConfirm(cliente: ClienteListItem) {
    clienteToDelete = cliente;
    showConfirmDelete = true;
  }

  async function handleDeleteCliente() {
    if (!clienteToDelete) return;

    try {
      await clientesAPI.delete(clienteToDelete.id);
      clientes = clientes.filter(c => c.id !== clienteToDelete.id);
      
      notifications.add({
        type: 'success',
        message: 'Cliente eliminado exitosamente'
      });
      
      showConfirmDelete = false;
      clienteToDelete = null;
    } catch (error) {
      console.error('Error deleting cliente:', error);
      notifications.add({
        type: 'error',
        message: 'Error al eliminar el cliente'
      });
    }
  }
</script>

<div class="p-6">
  <!-- Header -->
  <div class="flex justify-between items-center mb-6">
    <div>
      <h1 class="text-2xl font-bold text-gray-900">Gestión de Clientes</h1>
      <p class="text-gray-600 mt-1">Administra la información de tus clientes</p>
    </div>
    
    <button
      on:click={openCreateModal}
      class="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
    >
      <Plus class="w-4 h-4" />
      Nuevo Cliente
    </button>
  </div>

  <!-- Search -->
  <div class="bg-white rounded-lg shadow-sm border border-gray-200 mb-6">
    <div class="p-4">
      <div class="relative">
        <Search class="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
        <input
          type="text"
          placeholder="Buscar clientes..."
          value={searchTerm}
          on:input={handleSearchInput}
          class="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        />
      </div>
    </div>
  </div>

  <!-- Content -->
  <div class="bg-white rounded-lg shadow-sm border border-gray-200">
    {#if loading}
      <div class="flex items-center justify-center p-12">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        <span class="ml-3 text-gray-600">Cargando clientes...</span>
      </div>
    {:else if filteredClientes.length === 0}
      <div class="text-center p-12">
        <User class="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 class="text-lg font-medium text-gray-900 mb-2">
          {searchTerm ? 'No se encontraron clientes' : 'No hay clientes'}
        </h3>
        <p class="text-gray-600">
          {searchTerm ? 'Intenta con otro término de búsqueda.' : 'Comienza agregando tu primer cliente.'}
        </p>
      </div>
    {:else}
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Cliente
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Email
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Teléfono
              </th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Crédito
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
            {#each filteredClientes as cliente}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="flex items-center">
                    <div class="flex-shrink-0 h-10 w-10">
                      <div class="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
                        <User class="h-5 w-5 text-blue-600" />
                      </div>
                    </div>
                    <div class="ml-4">
                      <div class="text-sm font-medium text-gray-900">
                        {cliente.nombre_completo}
                      </div>
                      <div class="text-sm text-gray-500">Código: {cliente.codigo}</div>
                    </div>
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm text-gray-900">{cliente.email || 'N/A'}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="text-sm text-gray-900">{cliente.telefono}</div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  {#if cliente.tiene_credito}
                    <div class="text-sm text-gray-900">
                      GTQ {cliente.limite_credito.toLocaleString()}
                    </div>
                    <div class="text-xs text-gray-500">
                      Score: {cliente.score_riesgo}
                    </div>
                  {:else}
                    <div class="text-sm text-gray-500">Sin crédito</div>
                  {/if}
                </td>
                <td class="px-6 py-4 whitespace-nowrap">
                  <div class="flex items-center gap-2">
                    <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full {cliente.is_status ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}">
                      {cliente.is_status ? 'Activo' : 'Inactivo'}
                    </span>
                    {#if cliente.lista_negra}
                      <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-red-100 text-red-800">
                        Lista Negra
                      </span>
                    {/if}
                    {#if cliente.tiene_credito}
                      <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-blue-100 text-blue-800">
                        Con Crédito
                      </span>
                    {/if}
                  </div>
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                  <div class="flex items-center space-x-3">
                    <button
                      on:click={() => openEditModal(cliente)}
                      class="text-blue-600 hover:text-blue-900 transition-colors"
                      title="Editar cliente"
                    >
                      <Edit class="h-4 w-4" />
                    </button>
                    <button
                      on:click={() => openDeleteConfirm(cliente)}
                      class="text-red-600 hover:text-red-900 transition-colors"
                      title="Eliminar cliente"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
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

<!-- Modals -->
{#if showCreateModal}
  <CreateClienteModal
    on:close={closeCreateModal}
    on:created={handleClienteCreated}
  />
{/if}

{#if showEditModal && selectedCliente}
  <EditClienteModal
    cliente={selectedCliente}
    on:close={closeEditModal}
    on:updated={handleClienteUpdated}
  />
{/if}

{#if showConfirmDelete && clienteToDelete}
  <ConfirmModal
    title="Confirmar eliminación"
    message="¿Estás seguro de que deseas eliminar el cliente {clienteToDelete.nombre_completo}? Esta acción se puede deshacer más tarde."
    confirmText="Eliminar"
    confirmClass="bg-red-600 hover:bg-red-700"
    icon={AlertTriangle}
    iconClass="text-red-600"
    on:confirm={handleDeleteCliente}
    on:cancel={() => { showConfirmDelete = false; clienteToDelete = null; }}
  />
{/if}