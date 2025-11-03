<script lang="ts">
  import { onMount } from 'svelte';
  import { ArrowLeft, CheckCircle, XCircle, Eye, Edit } from 'lucide-svelte';
  import { comprasAPI, type Compra } from '../lib/api/compras';
  import { notifications } from '../lib/stores/notifications';
  import ViewCompraModal from './ViewCompraModal.svelte';
  import ConfirmCompraStatusChangeModal from './ConfirmCompraStatusChangeModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  let compras: Compra[] = [];
  let pagination = {
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
    has_next: false,
    has_prev: false
  };

  let loading = false;
  let showViewModal = false;
  let viewingCompra: Compra | null = null;
  let showConfirmStatusChange = false;
  let statusChangeData: { compra: Compra; action: string; newStatus: string } | null = null;

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ'
    }).format(amount);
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

  async function loadCompras() {
    loading = true;
    try {
      const response = await comprasAPI.getPendientesValidacion({
        page: pagination.page,
        limit: pagination.limit
      });

      compras = response.compras || [];
      pagination = response.pagination;
    } catch (error) {
      notifications.error('Error al cargar compras pendientes');
      console.error('Error loading compras:', error);
    } finally {
      loading = false;
    }
  }

  function openView(compra: Compra) {
    viewingCompra = compra;
    showViewModal = true;
  }

  function openStatusChange(compra: Compra, action: string, newStatus: string) {
    statusChangeData = { compra, action, newStatus };
    showConfirmStatusChange = true;
  }

  async function handleStatusChange() {
    if (!statusChangeData) return;

    try {
      const { compra, action } = statusChangeData;

      switch (action) {
        case 'validar':
          await comprasAPI.validarCompra(compra.id!);
          break;
        case 'anular':
          await comprasAPI.anularCompra(compra.id!);
          break;
      }

      notifications.success(`Compra ${compra.numero_compra} ${action === 'anular' ? 'anulada' : 'validada'} exitosamente`);
      showConfirmStatusChange = false;
      statusChangeData = null;
      await loadCompras();
    } catch (error: any) {
      notifications.error(error.message || 'Error al cambiar estado de compra');
    }
  }

  onMount(() => {
    loadCompras();
  });
</script>

<div class="space-y-6">
  <!-- Header -->
  <div class="flex items-center justify-between">
    <div class="flex items-center gap-4">
      <a
        href="/panel/compras"
        class="p-2 hover:bg-slate-100 rounded-lg transition-colors"
      >
        <ArrowLeft class="h-5 w-5 text-slate-600" />
      </a>
      <div>
        <h1 class="text-2xl font-bold text-slate-900">Compras Pendientes de Validación</h1>
        <p class="text-sm text-slate-600 mt-1">Compras en estado CREADO que requieren validación</p>
      </div>
    </div>
  </div>

  <!-- Compras List -->
  {#if loading}
    <div class="flex justify-center items-center py-12">
      <LoadingSpinner />
    </div>
  {:else if compras.length === 0}
    <div class="text-center py-12">
      <p class="text-slate-600">No hay compras pendientes de validación</p>
    </div>
  {:else}
    <div class="bg-white rounded-lg shadow">
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-slate-200">
          <thead class="bg-slate-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Número</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Proveedor</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Fecha</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Total</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Acciones</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-slate-200">
            {#each compras as compra}
              <tr class="hover:bg-slate-50">
                <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-slate-900">
                  {compra.numero_compra || 'N/A'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-slate-600">
                  {compra.proveedor_nombre || 'N/A'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm text-slate-600">
                  {compra.fecha_compra ? formatDate(compra.fecha_compra) : 'N/A'}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm font-semibold text-slate-900">
                  {formatCurrency(compra.total || 0)}
                </td>
                <td class="px-6 py-4 whitespace-nowrap text-sm">
                  <div class="flex items-center gap-2">
                    <button
                      on:click={() => openView(compra)}
                      class="p-2 text-slate-600 hover:bg-slate-100 rounded-lg"
                      title="Ver detalles"
                    >
                      <Eye class="h-4 w-4" />
                    </button>
                    <a
                      href={`/panel/compras/editar/${compra.id}`}
                      class="p-2 text-blue-600 hover:bg-blue-50 rounded-lg"
                      title="Editar"
                    >
                      <Edit class="h-4 w-4" />
                    </a>
                    <button
                      on:click={() => openStatusChange(compra, 'validar', 'VALIDADO')}
                      class="p-2 text-green-600 hover:bg-green-50 rounded-lg"
                      title="Validar"
                    >
                      <CheckCircle class="h-4 w-4" />
                    </button>
                    <button
                      on:click={() => openStatusChange(compra, 'anular', 'ANULADO')}
                      class="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                      title="Anular"
                    >
                      <XCircle class="h-4 w-4" />
                    </button>
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      {#if pagination.total_pages > 1}
        <div class="px-6 py-4 flex items-center justify-between border-t border-slate-200">
          <div class="text-sm text-slate-600">
            Mostrando {compras.length} de {pagination.total} compras
          </div>
          <div class="flex gap-2">
            <button
              on:click={() => { pagination.page--; loadCompras(); }}
              disabled={!pagination.has_prev}
              class="px-3 py-1 text-sm border rounded disabled:opacity-50"
            >
              Anterior
            </button>
            <button
              on:click={() => { pagination.page++; loadCompras(); }}
              disabled={!pagination.has_next}
              class="px-3 py-1 text-sm border rounded disabled:opacity-50"
            >
              Siguiente
            </button>
          </div>
        </div>
      {/if}
    </div>
  {/if}
</div>

{#if showViewModal && viewingCompra}
  <ViewCompraModal
    compra={viewingCompra}
    on:close={() => { showViewModal = false; viewingCompra = null; }}
  />
{/if}

{#if showConfirmStatusChange && statusChangeData}
  <ConfirmCompraStatusChangeModal
    compra={statusChangeData.compra}
    action={statusChangeData.action}
    newStatus={statusChangeData.newStatus}
    on:confirm={handleStatusChange}
    on:cancel={() => { showConfirmStatusChange = false; statusChangeData = null; }}
  />
{/if}
