<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Save, AlertTriangle, Clock, CheckCircle, XCircle, FileText } from 'lucide-svelte';
  import {
    type Transaccion,
    type TransaccionUpdate,
    transaccionesAPI,
    canEdit,
    formatTransaccionNumber,
    getEstadoBadgeColor,
    getEditLimitations,
    isTransactionTooOld,
    getTransactionAge
  } from '../../lib/api/transacciones';
  import { notifications } from '../../lib/stores/notifications';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  export let show: boolean = false;
  export let transaccionId: number | null = null;

  const dispatch = createEventDispatcher<{
    close: void;
    updated: { transaccion: Transaccion };
  }>();

  let loading = false;
  let saving = false;
  let transaccion: Transaccion | null = null;
  let originalData: Transaccion | null = null;

  // Form data - only editable fields
  let formData: TransaccionUpdate = {};
  let errors: Record<string, string> = {};
  let hasChanges = false;

  onMount(() => {
    if (show && transaccionId) {
      loadTransaccion();
    }
  });

  $: if (show && transaccionId && !transaccion) {
    loadTransaccion();
  }

  // Watch for changes
  $: if (originalData) {
    hasChanges = checkForChanges();
  }

  async function loadTransaccion() {
    if (!transaccionId) return;

    loading = true;
    try {
      transaccion = await transaccionesAPI.getById(transaccionId);
      originalData = { ...transaccion };

      // Initialize form with editable fields only
      formData = {
        subtipo: transaccion.subtipo || '',
        descripcion: transaccion.descripcion || '',
        comprobante_url: transaccion.comprobante_url || '',
        metadata: transaccion.metadata || {}
      };

      errors = {};
    } catch (error: any) {
      console.error('Error loading transaction:', error);
      notifications.add({
        type: 'error',
        message: error.message || 'Error al cargar la transacción'
      });
      handleClose();
    } finally {
      loading = false;
    }
  }

  function checkForChanges(): boolean {
    if (!originalData) return false;

    return (
      formData.subtipo !== (originalData.subtipo || '') ||
      formData.descripcion !== (originalData.descripcion || '') ||
      formData.comprobante_url !== (originalData.comprobante_url || '') ||
      JSON.stringify(formData.metadata || {}) !== JSON.stringify(originalData.metadata || {})
    );
  }

  function handleClose() {
    if (saving) return;

    if (hasChanges) {
      const confirmed = confirm('¿Desea salir sin guardar los cambios?');
      if (!confirmed) return;
    }

    dispatch('close');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && !saving) {
      handleClose();
    }
    if (event.ctrlKey && event.key === 's') {
      event.preventDefault();
      handleSave();
    }
  }

  async function handleSave() {
    if (!transaccion || !hasChanges || saving) return;

    // Validate editable fields
    errors = {};

    if (formData.comprobante_url && !isValidUrl(formData.comprobante_url)) {
      errors.comprobante_url = 'URL de comprobante inválida';
    }

    if (formData.metadata && typeof formData.metadata === 'string') {
      try {
        JSON.parse(formData.metadata as string);
      } catch {
        errors.metadata = 'Formato JSON inválido';
      }
    }

    if (Object.keys(errors).length > 0) {
      notifications.add({ type: 'error', message: 'Corrija los errores en el formulario' });
      return;
    }

    saving = true;
    try {
      // Prepare update data - only send changed fields
      const updateData: TransaccionUpdate = {};

      if (formData.subtipo !== (originalData?.subtipo || '')) {
        updateData.subtipo = formData.subtipo || undefined;
      }

      if (formData.descripcion !== (originalData?.descripcion || '')) {
        updateData.descripcion = formData.descripcion || undefined;
      }

      if (formData.comprobante_url !== (originalData?.comprobante_url || '')) {
        updateData.comprobante_url = formData.comprobante_url || undefined;
      }

      if (JSON.stringify(formData.metadata || {}) !== JSON.stringify(originalData?.metadata || {})) {
        updateData.metadata = formData.metadata;
      }

      const updatedTransaccion = await transaccionesAPI.update(transaccion.id, updateData);

      notifications.add({
        type: 'success',
        message: `Transacción ${updatedTransaccion.numero_transaccion} actualizada correctamente`
      });

      dispatch('updated', { transaccion: updatedTransaccion });
      handleClose();
    } catch (error: any) {
      console.error('Error updating transaction:', error);

      if (error.fieldErrors) {
        errors = Object.fromEntries(
          Object.entries(error.fieldErrors).map(([key, messages]: [string, any]) => [
            key,
            Array.isArray(messages) ? messages[0] : messages
          ])
        );
      }

      notifications.add({
        type: 'error',
        message: error.message || 'Error al actualizar la transacción'
      });
    } finally {
      saving = false;
    }
  }

  function isValidUrl(string: string): boolean {
    try {
      new URL(string);
      return true;
    } catch {
      return false;
    }
  }

  function formatDate(dateStr: string): string {
    return new Date(dateStr).toLocaleString('es-GT', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function formatJSON(obj: any): string {
    try {
      return JSON.stringify(obj, null, 2);
    } catch {
      return '';
    }
  }

  function handleMetadataChange(event: Event) {
    const target = event.target as HTMLTextAreaElement;
    const value = target.value.trim();

    if (!value) {
      formData.metadata = {};
      return;
    }

    try {
      formData.metadata = JSON.parse(value);
      // Clear any previous JSON error
      if (errors.metadata === 'Formato JSON inválido') {
        delete errors.metadata;
        errors = errors;
      }
    } catch {
      // Don't update formData.metadata if JSON is invalid
      // Error will be shown on save attempt
    }
  }
</script>

<!-- Modal -->
{#if show}
  <div
    class="fixed inset-0 z-50 overflow-y-auto"
    on:keydown={handleKeydown}
    role="dialog"
    aria-modal="true"
    aria-labelledby="modal-title"
  >
    <!-- Backdrop -->
    <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
      <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

      <!-- Modal Content -->
      <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-2xl sm:w-full">
        <!-- Header -->
        <div class="bg-white px-6 py-4 border-b border-gray-200">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-3">
              <h3 id="modal-title" class="text-lg font-semibold text-gray-900">
                {#if loading}
                  Cargando transacción...
                {:else if transaccion}
                  Editar {formatTransaccionNumber(transaccion.numero_transaccion)}
                {:else}
                  Editar Transacción
                {/if}
              </h3>
              {#if transaccion}
                <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium {getEstadoBadgeColor(transaccion.estado)}">
                  {#if transaccion.estado === 'registrado'}
                    <Clock class="h-3 w-3 mr-1" />
                  {:else if transaccion.estado === 'confirmado'}
                    <CheckCircle class="h-3 w-3 mr-1" />
                  {:else if transaccion.estado === 'anulado'}
                    <XCircle class="h-3 w-3 mr-1" />
                  {/if}
                  {transaccion.estado}
                </span>
              {/if}
            </div>
            <button
              type="button"
              on:click={handleClose}
              disabled={saving}
              class="rounded-md text-gray-400 hover:text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <X class="h-6 w-6" />
            </button>
          </div>

          <!-- Edit Limitations Warning -->
          {#if transaccion}
            {#if !canEdit(transaccion)}
              <div class="mt-4 bg-red-50 border-l-4 border-red-400 p-4">
                <div class="flex">
                  <div class="flex-shrink-0">
                    <AlertTriangle class="h-5 w-5 text-red-400" />
                  </div>
                  <div class="ml-3">
                    <h3 class="text-sm font-medium text-red-800">No se puede editar</h3>
                    <div class="mt-2 text-sm text-red-700">
                      <ul class="list-disc pl-5 space-y-1">
                        {#each getEditLimitations(transaccion) as limitation}
                          <li>{limitation}</li>
                        {/each}
                      </ul>
                    </div>
                  </div>
                </div>
              </div>
            {:else if isTransactionTooOld(transaccion)}
              <div class="mt-4 bg-yellow-50 border-l-4 border-yellow-400 p-4">
                <div class="flex">
                  <div class="flex-shrink-0">
                    <AlertTriangle class="h-5 w-5 text-yellow-400" />
                  </div>
                  <div class="ml-3">
                    <h3 class="text-sm font-medium text-yellow-800">Advertencia</h3>
                    <p class="mt-1 text-sm text-yellow-700">
                      Esta transacción tiene {getTransactionAge(transaccion)} días. Las transacciones de más de 7 días pueden tener restricciones adicionales.
                    </p>
                  </div>
                </div>
              </div>
            {/if}
          {/if}
        </div>

        <!-- Content -->
        <div class="bg-white px-6 py-4 max-h-96 overflow-y-auto">
          {#if loading}
            <div class="flex justify-center py-8">
              <LoadingSpinner />
            </div>
          {:else if transaccion}
            <div class="space-y-6">
              <!-- Read-only Transaction Info -->
              <div class="bg-gray-50 rounded-lg p-4">
                <h4 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                  <FileText class="h-4 w-4 mr-2" />
                  Información de la Transacción (Solo lectura)
                </h4>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Tipo:</span>
                    <span class="ml-2 font-medium">{transaccion.tipo}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Monto:</span>
                    <span class="ml-2 font-medium">{transaccion.monto_total} {transaccion.moneda}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Sucursal:</span>
                    <span class="ml-2 font-medium">Sucursal {transaccion.sucursal_id}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Fecha:</span>
                    <span class="ml-2 font-medium">{formatDate(transaccion.fecha)}</span>
                  </div>
                </div>
              </div>

              <!-- Editable Fields -->
              <div class="space-y-4">
                <h4 class="text-sm font-medium text-gray-900">Campos Editables</h4>

                <!-- Subtipo -->
                <div>
                  <label for="subtipo" class="block text-sm font-medium text-gray-700 mb-2">
                    Subtipo
                  </label>
                  <input
                    id="subtipo"
                    type="text"
                    bind:value={formData.subtipo}
                    disabled={!canEdit(transaccion)}
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
                    class:border-red-300={errors.subtipo}
                    placeholder="Subtipo de la transacción (opcional)"
                    maxlength="50"
                  />
                  {#if errors.subtipo}
                    <p class="mt-1 text-sm text-red-600">{errors.subtipo}</p>
                  {/if}
                </div>

                <!-- Descripción -->
                <div>
                  <label for="descripcion" class="block text-sm font-medium text-gray-700 mb-2">
                    Descripción
                  </label>
                  <textarea
                    id="descripcion"
                    bind:value={formData.descripcion}
                    disabled={!canEdit(transaccion)}
                    rows="3"
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
                    class:border-red-300={errors.descripcion}
                    placeholder="Descripción de la transacción..."
                    maxlength="500"
                  ></textarea>
                  {#if errors.descripcion}
                    <p class="mt-1 text-sm text-red-600">{errors.descripcion}</p>
                  {/if}
                </div>

                <!-- URL del Comprobante -->
                <div>
                  <label for="comprobante-url" class="block text-sm font-medium text-gray-700 mb-2">
                    URL del Comprobante
                  </label>
                  <input
                    id="comprobante-url"
                    type="url"
                    bind:value={formData.comprobante_url}
                    disabled={!canEdit(transaccion)}
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500"
                    class:border-red-300={errors.comprobante_url}
                    placeholder="https://ejemplo.com/comprobante.pdf"
                  />
                  {#if errors.comprobante_url}
                    <p class="mt-1 text-sm text-red-600">{errors.comprobante_url}</p>
                  {/if}
                  {#if formData.comprobante_url && isValidUrl(formData.comprobante_url)}
                    <p class="mt-1 text-sm text-green-600">
                      <a
                        href={formData.comprobante_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        class="hover:underline"
                      >
                        Ver comprobante actual
                      </a>
                    </p>
                  {/if}
                </div>

                <!-- Metadatos -->
                <div>
                  <label for="metadata" class="block text-sm font-medium text-gray-700 mb-2">
                    Metadatos (JSON)
                  </label>
                  <textarea
                    id="metadata"
                    value={formatJSON(formData.metadata)}
                    on:input={handleMetadataChange}
                    disabled={!canEdit(transaccion)}
                    rows="4"
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-50 disabled:text-gray-500 font-mono text-sm"
                    class:border-red-300={errors.metadata}
                    placeholder="Metadatos en formato JSON"
                  ></textarea>
                  {#if errors.metadata}
                    <p class="mt-1 text-sm text-red-600">{errors.metadata}</p>
                  {:else}
                    <p class="mt-1 text-xs text-gray-500">
                      Metadatos adicionales en formato JSON. Puede estar vacío.
                    </p>
                  {/if}
                </div>
              </div>

              <!-- Audit Information -->
              <div class="bg-gray-50 rounded-lg p-4">
                <h4 class="text-sm font-medium text-gray-900 mb-3 flex items-center">
                  <Clock class="h-4 w-4 mr-2" />
                  Información de Auditoría
                </h4>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Creado:</span>
                    <span class="ml-2 font-medium">{formatDate(transaccion.created_at)}</span>
                  </div>
                  {#if transaccion.updated_at}
                    <div>
                      <span class="text-gray-500">Última Actualización:</span>
                      <span class="ml-2 font-medium">{formatDate(transaccion.updated_at)}</span>
                    </div>
                  {/if}
                  <div>
                    <span class="text-gray-500">Versión:</span>
                    <span class="ml-2 font-medium">{transaccion.version}</span>
                  </div>
                  {#if transaccion.created_by}
                    <div>
                      <span class="text-gray-500">Creado por:</span>
                      <span class="ml-2 font-medium">Usuario {transaccion.created_by}</span>
                    </div>
                  {/if}
                </div>
              </div>

              <!-- Change Summary -->
              {#if hasChanges}
                <div class="bg-blue-50 border-l-4 border-blue-400 p-4">
                  <div class="flex">
                    <div class="flex-shrink-0">
                      <AlertTriangle class="h-5 w-5 text-blue-400" />
                    </div>
                    <div class="ml-3">
                      <h3 class="text-sm font-medium text-blue-800">Cambios Detectados</h3>
                      <p class="mt-1 text-sm text-blue-700">
                        Se han detectado cambios sin guardar. Use Ctrl+S para guardar rápidamente.
                      </p>
                    </div>
                  </div>
                </div>
              {/if}
            </div>
          {:else}
            <div class="text-center py-8">
              <p class="text-gray-500">No se pudo cargar la información de la transacción.</p>
            </div>
          {/if}
        </div>

        <!-- Footer -->
        {#if transaccion}
          <div class="bg-gray-50 px-6 py-4 flex justify-between items-center">
            <div class="text-sm text-gray-600">
              {#if !canEdit(transaccion)}
                Solo lectura - Estado: {transaccion.estado}
              {:else if hasChanges}
                <span class="text-blue-600 font-medium">Cambios sin guardar</span>
              {:else}
                Sin cambios
              {/if}
            </div>

            <div class="flex gap-2">
              <button
                type="button"
                on:click={handleClose}
                disabled={saving}
                class="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {hasChanges ? 'Cancelar' : 'Cerrar'}
              </button>

              {#if canEdit(transaccion) && hasChanges}
                <button
                  type="button"
                  on:click={handleSave}
                  disabled={saving || Object.keys(errors).length > 0}
                  class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {#if saving}
                    <LoadingSpinner />
                  {:else}
                    <Save class="h-4 w-4 mr-2" />
                  {/if}
                  Guardar Cambios
                </button>
              {/if}
            </div>
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}

<style>
  /* Custom scrollbar for modal content */
  .overflow-y-auto::-webkit-scrollbar {
    width: 4px;
  }

  .overflow-y-auto::-webkit-scrollbar-track {
    background: #f1f5f9;
  }

  .overflow-y-auto::-webkit-scrollbar-thumb {
    background: #cbd5e1;
    border-radius: 2px;
  }

  .overflow-y-auto::-webkit-scrollbar-thumb:hover {
    background: #94a3b8;
  }

  /* JSON textarea styling */
  textarea[id="metadata"] {
    font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
  }

  /* Smooth transitions */
  .transition-all {
    transition: all 0.3s ease-in-out;
  }
</style>