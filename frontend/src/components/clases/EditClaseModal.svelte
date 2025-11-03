<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Package, Hash, Type, FileText, ArrowUpDown, ToggleRight, Calendar, Folder } from 'lucide-svelte';
  import { clasesAPI, type ClaseCategoria, type ClaseUpdate } from '../../lib/api/clases';
  import { tiposAPI, type TipoCategoria } from '../../lib/api/tipos';
  import { notifications } from '../../lib/stores/notifications';
  import { slugify, trimAndCollapseSpaces, validationRules } from '../../lib/utils/validators';
  import LoadingSpinner from '../LoadingSpinner.svelte';
  import ConfirmUnsavedChangesModal from '../ConfirmUnsavedChangesModal.svelte';

  export let clase: ClaseCategoria;

  const dispatch = createEventDispatcher();

  let loading = false;
  let loadingTipos = false;
  let showModal = true;
  let hasChanges = false;
  let showUnsavedChangesModal = false;

  // Available tipos for select
  let availableTipos: TipoCategoria[] = [];

  // Form data - initialize with current clase data
  let formData: ClaseUpdate = {
    tipo_id: clase.tipo_id,
    nombre: clase.nombre,
    slug: clase.slug,
    descripcion: clase.descripcion,
    orden: clase.orden,
    is_active: clase.is_active
  };

  // Original data for comparison
  let originalData = { ...formData };

  // Validation errors
  let errors: Record<string, string> = {};

  // Track changes
  $: {
    hasChanges = JSON.stringify(formData) !== JSON.stringify(originalData);
  }

  async function loadTipos() {
    loadingTipos = true;
    try {
      const response = await tiposAPI.getAll({ 
        is_active: true, 
        sort_by: 'nombre', 
        order: 'asc',
        limit: 100 // Get all active tipos
      });
      availableTipos = response.tipos;
      
      // Also include the current tipo if it's not active (for editing purposes)
      const currentTipo = availableTipos.find(t => t.id_tipo === clase.tipo_id);
      if (!currentTipo) {
        try {
          const currentTipoData = await tiposAPI.getById(clase.tipo_id);
          availableTipos = [currentTipoData, ...availableTipos];
        } catch (error) {
          // Current tipo might be deleted, that's ok
        }
      }
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al cargar tipos',
        message: 'No se pudieron cargar los tipos de categoría disponibles'
      });
    } finally {
      loadingTipos = false;
    }
  }

  function validateForm() {
    errors = {};

    // Validate tipo_id
    if (!formData.tipo_id || formData.tipo_id <= 0) {
      errors.tipo_id = 'Debe seleccionar un tipo de categoría';
    }

    // Validate nombre
    if (formData.nombre !== undefined) {
      const nombreError = validationRules.nombre.validator(formData.nombre);
      if (nombreError) {
        errors.nombre = nombreError;
      } else {
        formData.nombre = trimAndCollapseSpaces(formData.nombre);
      }
    }

    // Validate slug
    if (formData.slug) {
      const slugError = validationRules.slug.validator(formData.slug);
      if (slugError) {
        errors.slug = slugError;
      }
    }

    // Validate orden
    if (formData.orden !== undefined && formData.orden < 0) {
      errors.orden = 'El orden no puede ser negativo';
    }

    return Object.keys(errors).length === 0;
  }

  // Auto-generate slug when nombre changes (only if slug is empty or was auto-generated)
  $: if (formData.nombre && (!formData.slug || formData.slug === slugify(originalData.nombre || ''))) {
    formData.slug = slugify(formData.nombre);
  }

  async function handleSubmit() {
    if (!hasChanges) {
      notifications.add({
        type: 'info',
        title: 'Sin cambios',
        message: 'No se han detectado cambios para guardar.'
      });
      return;
    }

    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      // Only send changed fields
      const updateData: ClaseUpdate = {};
      
      if (formData.tipo_id !== originalData.tipo_id) {
        updateData.tipo_id = formData.tipo_id;
      }
      if (formData.nombre !== originalData.nombre) {
        updateData.nombre = formData.nombre;
      }
      if (formData.slug !== originalData.slug) {
        updateData.slug = formData.slug;
      }
      if (formData.descripcion !== originalData.descripcion) {
        updateData.descripcion = formData.descripcion?.trim() || null;
      }
      if (formData.orden !== originalData.orden) {
        updateData.orden = formData.orden;
      }
      if (formData.is_active !== originalData.is_active) {
        updateData.is_active = formData.is_active;
      }

      await clasesAPI.update(clase.id_clase, updateData);
      
      notifications.add({
        type: 'success',
        title: 'Clase actualizada',
        message: `La clase "${formData.nombre || clase.nombre}" se ha actualizado correctamente.`
      });
      
      dispatch('updated');
      doCloseModal();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al actualizar clase',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    } finally {
      loading = false;
    }
  }

  function closeModal() {
    if (hasChanges && !loading) {
      showUnsavedChangesModal = true;
      return;
    }
    
    doCloseModal();
  }

  function doCloseModal() {
    showModal = false;
    setTimeout(() => {
      dispatch('close');
    }, 150);
  }

  function handleSaveAndClose() {
    showUnsavedChangesModal = false;
    handleSubmit().then(() => {
      // El modal se cerrará automáticamente después de guardar exitosamente
    });
  }

  function handleDiscardAndClose() {
    showUnsavedChangesModal = false;
    doCloseModal();
  }

  function handleContinueEditing() {
    showUnsavedChangesModal = false;
  }

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      closeModal();
    }
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      closeModal();
    }
  }

  function formatDate(dateString: string | undefined) {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  function getTipoName(tipo_id: number): string {
    const tipo = availableTipos.find(t => t.id_tipo === tipo_id);
    return tipo ? tipo.nombre : `Tipo ${tipo_id}`;
  }

  onMount(() => {
    loadTipos();
  });
</script>

<svelte:window on:keydown={handleKeyDown} />

{#if showModal}
  <!-- Modal backdrop -->
  <div
    class="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
    on:click={handleBackdropClick}
    role="dialog"
    aria-modal="true"
    aria-labelledby="modal-title"
  >
    <!-- Modal content -->
    <div
      class="bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-auto transform transition-all duration-200 max-h-[90vh] overflow-y-auto"
      class:scale-100={showModal}
      class:scale-95={!showModal}
    >
      <!-- Header -->
      <div class="flex items-center justify-between p-6 border-b border-gray-100">
        <div class="flex items-center space-x-3">
          <div class="p-2 bg-green-50 rounded-lg">
            <Package class="h-5 w-5 text-green-600" />
          </div>
          <div>
            <h2 id="modal-title" class="text-xl font-semibold text-gray-900">
              Editar Clase de Categoría
            </h2>
            <p class="text-sm text-gray-500 mt-1">
              ID: {clase.id_clase} • Tipo: {getTipoName(clase.tipo_id)}
            </p>
          </div>
        </div>
        <button
          type="button"
          on:click={closeModal}
          class="p-2 hover:bg-gray-100 rounded-lg transition-colors"
          disabled={loading}
        >
          <X class="h-5 w-5 text-gray-400" />
        </button>
      </div>

      <!-- Metadata -->
      <div class="px-6 py-4 bg-gray-50 border-b border-gray-100">
        <div class="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span class="text-gray-500 flex items-center">
              <Calendar class="h-3 w-3 mr-1" />
              Creado:
            </span>
            <span class="font-medium text-gray-900">{formatDate(clase.created_at)}</span>
          </div>
          <div>
            <span class="text-gray-500 flex items-center">
              <Calendar class="h-3 w-3 mr-1" />
              Modificado:
            </span>
            <span class="font-medium text-gray-900">{formatDate(clase.updated_at)}</span>
          </div>
          {#if clase.deleted_at}
            <div class="col-span-2">
              <span class="text-red-500 flex items-center">
                <Calendar class="h-3 w-3 mr-1" />
                Eliminado:
              </span>
              <span class="font-medium text-red-700">{formatDate(clase.deleted_at)}</span>
            </div>
          {/if}
        </div>
      </div>

      <!-- Form -->
      <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-6">
        <!-- Tipo de Categoría -->
        <div>
          <label for="tipo_id" class="block text-sm font-medium text-gray-700 mb-2">
            <Folder class="h-4 w-4 inline mr-1" />
            Tipo de Categoría *
          </label>
          {#if loadingTipos}
            <div class="w-full px-3 py-2 border border-gray-300 rounded-lg bg-gray-50 flex items-center">
              <LoadingSpinner size="sm" />
              <span class="ml-2 text-sm text-gray-500">Cargando tipos...</span>
            </div>
          {:else}
            <select
              id="tipo_id"
              bind:value={formData.tipo_id}
              class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 appearance-none"
              class:border-red-300={errors.tipo_id}
              class:ring-red-200={errors.tipo_id}
              class:border-yellow-300={hasChanges && formData.tipo_id !== originalData.tipo_id}
              disabled={loading}
              required
            >
              <option value={0}>Seleccionar tipo...</option>
              {#each availableTipos as tipo}
                <option value={tipo.id_tipo}>
                  {tipo.id_tipo} - {tipo.nombre}
                  {#if !tipo.is_active || tipo.deleted_at}
                    (Inactivo/Eliminado)
                  {/if}
                </option>
              {/each}
            </select>
          {/if}
          {#if errors.tipo_id}
            <p class="mt-1 text-sm text-red-600">{errors.tipo_id}</p>
          {/if}
        </div>

        <!-- Nombre -->
        <div>
          <label for="nombre" class="block text-sm font-medium text-gray-700 mb-2">
            <Type class="h-4 w-4 inline mr-1" />
            Nombre *
          </label>
          <input
            id="nombre"
            type="text"
            bind:value={formData.nombre}
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
            class:border-red-300={errors.nombre}
            class:ring-red-200={errors.nombre}
            class:border-yellow-300={hasChanges && formData.nombre !== originalData.nombre}
            disabled={loading}
            placeholder="Ej: Smartphones"
            minlength="3"
            required
          />
          {#if errors.nombre}
            <p class="mt-1 text-sm text-red-600">{errors.nombre}</p>
          {/if}
        </div>

        <!-- Slug -->
        <div>
          <label for="slug" class="block text-sm font-medium text-gray-700 mb-2">
            <Hash class="h-4 w-4 inline mr-1" />
            Slug (URL amigable)
          </label>
          <input
            id="slug"
            type="text"
            bind:value={formData.slug}
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
            class:border-red-300={errors.slug}
            class:ring-red-200={errors.slug}
            class:border-yellow-300={hasChanges && formData.slug !== originalData.slug}
            disabled={loading}
            placeholder="Se genera automáticamente"
            pattern="[a-z0-9]+(?:-[a-z0-9]+)*"
          />
          {#if errors.slug}
            <p class="mt-1 text-sm text-red-600">{errors.slug}</p>
          {:else}
            <p class="mt-1 text-sm text-gray-500">
              Se actualiza automáticamente al cambiar el nombre
            </p>
          {/if}
        </div>

        <!-- Descripción -->
        <div>
          <label for="descripcion" class="block text-sm font-medium text-gray-700 mb-2">
            <FileText class="h-4 w-4 inline mr-1" />
            Descripción (opcional)
          </label>
          <textarea
            id="descripcion"
            bind:value={formData.descripcion}
            rows="3"
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500 resize-none"
            class:border-yellow-300={hasChanges && formData.descripcion !== originalData.descripcion}
            disabled={loading}
            placeholder="Descripción de la clase de categoría..."
          ></textarea>
        </div>

        <!-- Orden -->
        <div>
          <label for="orden" class="block text-sm font-medium text-gray-700 mb-2">
            <ArrowUpDown class="h-4 w-4 inline mr-1" />
            Orden de visualización
          </label>
          <input
            id="orden"
            type="number"
            bind:value={formData.orden}
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
            class:border-yellow-300={hasChanges && formData.orden !== originalData.orden}
            disabled={loading}
            min="0"
            step="1"
          />
          <p class="mt-1 text-sm text-gray-500">
            Orden de visualización (0 = primero)
          </p>
        </div>

        <!-- Estado Activo -->
        <div class="flex items-center justify-between">
          <label for="is_active" class="flex items-center text-sm font-medium text-gray-700">
            <ToggleRight class="h-4 w-4 mr-2" />
            Activo
          </label>
          <label class="relative inline-flex items-center cursor-pointer">
            <input
              id="is_active"
              type="checkbox"
              bind:checked={formData.is_active}
              class="sr-only peer"
              disabled={loading}
            />
            <div
              class="relative w-11 h-6 rounded-full peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-green-300 transition-colors duration-200 ease-in-out"
              class:bg-gray-200={!formData.is_active}
              class:bg-green-600={formData.is_active}
              class:ring-2={hasChanges && formData.is_active !== originalData.is_active}
              class:ring-yellow-300={hasChanges && formData.is_active !== originalData.is_active}
            >
              <div
                class="absolute top-[2px] left-[2px] bg-white rounded-full h-5 w-5 transition-transform duration-200 ease-in-out"
                class:translate-x-0={!formData.is_active}
                class:translate-x-5={formData.is_active}
              ></div>
            </div>
          </label>
        </div>

        <!-- Changes indicator -->
        {#if hasChanges}
          <div class="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
            <p class="text-sm text-yellow-800">
              <span class="font-medium">Cambios pendientes:</span>
              Hay modificaciones sin guardar
            </p>
          </div>
        {/if}

        <!-- Actions -->
        <div class="flex justify-end space-x-3 pt-4 border-t border-gray-100">
          <button
            type="button"
            on:click={closeModal}
            class="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-green-500 transition-colors"
            disabled={loading}
          >
            Cancelar
          </button>
          <button
            type="submit"
            class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 focus:ring-2 focus:ring-green-500 focus:ring-offset-2 transition-colors flex items-center space-x-2"
            class:opacity-50={!hasChanges}
            disabled={loading || !hasChanges}
          >
            {#if loading}
              <LoadingSpinner size="sm" />
            {/if}
            <span>Guardar Cambios</span>
          </button>
        </div>
      </form>
    </div>
  </div>
{/if}

<!-- Unsaved Changes Modal -->
{#if showUnsavedChangesModal}
  <ConfirmUnsavedChangesModal
    title="Cambios sin guardar"
    hasChanges={hasChanges}
    on:save={handleSaveAndClose}
    on:discard={handleDiscardAndClose}
    on:cancel={handleContinueEditing}
  />
{/if}