<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Folder, Hash, Type, FileText, ArrowUpDown, ToggleRight } from 'lucide-svelte';
  import { tiposAPI, type TipoCreate } from '../../lib/api/tipos';
  import { notifications } from '../../lib/stores/notifications';
  import { slugify, trimAndCollapseSpaces, validationRules } from '../../lib/utils/validators';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  const dispatch = createEventDispatcher();

  let loading = false;
  let showModal = true;

  // Form data
  let formData: TipoCreate = {
    id_tipo: 0,
    nombre: '',
    slug: '',
    descripcion: '',
    orden: 0,
    is_active: true
  };

  // Validation errors
  let errors: Record<string, string> = {};

  function validateForm() {
    errors = {};

    // Validate id_tipo
    if (!formData.id_tipo || formData.id_tipo <= 0) {
      errors.id_tipo = 'El ID tipo debe ser un número positivo';
    }

    // Validate nombre
    const nombreError = validationRules.nombre.validator(formData.nombre);
    if (nombreError) {
      errors.nombre = nombreError;
    } else {
      formData.nombre = trimAndCollapseSpaces(formData.nombre);
    }

    // Validate slug
    if (formData.slug) {
      const slugError = validationRules.slug.validator(formData.slug);
      if (slugError) {
        errors.slug = slugError;
      }
    } else if (formData.nombre) {
      // Auto-generate slug if empty
      formData.slug = slugify(formData.nombre);
    }

    // Validate orden
    if (formData.orden < 0) {
      errors.orden = 'El orden no puede ser negativo';
    }

    return Object.keys(errors).length === 0;
  }

  // Auto-generate slug when nombre changes
  $: if (formData.nombre && !formData.slug) {
    formData.slug = slugify(formData.nombre);
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      // Clean up form data
      const submitData = {
        ...formData,
        descripcion: formData.descripcion?.trim() || null,
      };
      
      await tiposAPI.create(submitData);
      
      notifications.add({
        type: 'success',
        title: 'Tipo creado',
        message: `El tipo "${formData.nombre}" se ha creado correctamente.`
      });
      
      dispatch('created');
      closeModal();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al crear tipo',
        message: error instanceof Error ? error.message : 'Ocurrió un error inesperado'
      });
    } finally {
      loading = false;
    }
  }

  function closeModal() {
    showModal = false;
    setTimeout(() => {
      dispatch('close');
    }, 150);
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
      class="bg-white rounded-2xl shadow-2xl w-full max-w-lg mx-auto transform transition-all duration-200"
      class:scale-100={showModal}
      class:scale-95={!showModal}
    >
      <!-- Header -->
      <div class="flex items-center justify-between p-6 border-b border-gray-100">
        <div class="flex items-center space-x-3">
          <div class="p-2 bg-blue-50 rounded-lg">
            <Folder class="h-5 w-5 text-blue-600" />
          </div>
          <h2 id="modal-title" class="text-xl font-semibold text-gray-900">
            Crear Nuevo Tipo de Categoría
          </h2>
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

      <!-- Form -->
      <form on:submit|preventDefault={handleSubmit} class="p-6 space-y-6">
        <!-- ID Tipo -->
        <div>
          <label for="id_tipo" class="block text-sm font-medium text-gray-700 mb-2">
            <Hash class="h-4 w-4 inline mr-1" />
            ID Tipo *
          </label>
          <input
            id="id_tipo"
            type="number"
            bind:value={formData.id_tipo}
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            class:border-red-300={errors.id_tipo}
            class:ring-red-200={errors.id_tipo}
            disabled={loading}
            min="1"
            step="1"
            required
          />
          {#if errors.id_tipo}
            <p class="mt-1 text-sm text-red-600">{errors.id_tipo}</p>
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
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            class:border-red-300={errors.nombre}
            class:ring-red-200={errors.nombre}
            disabled={loading}
            placeholder="Ej: Electrónicos"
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
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            class:border-red-300={errors.slug}
            class:ring-red-200={errors.slug}
            disabled={loading}
            placeholder="Se genera automáticamente"
            pattern="[a-z0-9]+(?:-[a-z0-9]+)*"
          />
          {#if errors.slug}
            <p class="mt-1 text-sm text-red-600">{errors.slug}</p>
          {:else}
            <p class="mt-1 text-sm text-gray-500">
              Se genera automáticamente del nombre si se deja vacío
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
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none"
            disabled={loading}
            placeholder="Descripción del tipo de categoría..."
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
            class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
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
              class="sr-only"
              disabled={loading}
            />
            <div
              class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"
              class:bg-blue-600={formData.is_active}
            ></div>
          </label>
        </div>

        <!-- Actions -->
        <div class="flex justify-end space-x-3 pt-4 border-t border-gray-100">
          <button
            type="button"
            on:click={closeModal}
            class="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-blue-500 transition-colors"
            disabled={loading}
          >
            Cancelar
          </button>
          <button
            type="submit"
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 transition-colors flex items-center space-x-2"
            disabled={loading}
          >
            {#if loading}
              <LoadingSpinner size="sm" />
            {/if}
            <span>Crear Tipo</span>
          </button>
        </div>
      </form>
    </div>
  </div>
{/if}