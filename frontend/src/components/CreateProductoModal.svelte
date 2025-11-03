<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Package, Hash, Tag, Layers } from 'lucide-svelte';
  import { productosAPI, type ProductoCreate, type TipoCategoria, type ClaseCategoria } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import ProductoGallery from './ProductoGallery.svelte';

  const dispatch = createEventDispatcher<{
    created: void;
    close: void;
  }>();

  let loading = false;
  let loadingTipos = false;
  let loadingClases = false;

  // Images functionality
  let createdProductId: number | null = null;
  let showImagesStep = false;
  let pendingImages: File[] = [];

  // Catalogs
  let tipos: TipoCategoria[] = [];
  let clases: ClaseCategoria[] = [];
  let clasesFiltered: ClaseCategoria[] = [];

  // Form data
  let formData: ProductoCreate & { precio_display: string } = {
    codigo: '',
    nombre: '',
    marca: '',
    modelo: '',
    precio_unitario: '',
    precio_display: '',
    saldo: 0,
    tipo_id: 0,
    clase_id: 0,
    is_status: true
  };

  // Validation errors
  let errors: Record<string, string> = {};

  onMount(async () => {
    await loadTipos();
    // Focus first input
    setTimeout(() => {
      const firstInput = document.querySelector('#create-producto-modal input');
      if (firstInput instanceof HTMLElement) {
        firstInput.focus();
      }
    }, 100);
  });

  async function loadTipos() {
    loadingTipos = true;
    try {
      tipos = await productosAPI.getTipos();
    } catch (error) {
      console.error('Error loading tipos:', error);
      notifications.error('Error al cargar tipos de producto');
    } finally {
      loadingTipos = false;
    }
  }

  async function loadClases(tipoId: number) {
    if (!tipoId) {
      clases = [];
      clasesFiltered = [];
      formData.clase_id = 0;
      return;
    }

    loadingClases = true;
    try {
      clases = await productosAPI.getClases(tipoId);
      clasesFiltered = clases;
      formData.clase_id = 0; // Reset clase selection
    } catch (error) {
      console.error('Error loading clases:', error);
      notifications.error('Error al cargar clases de producto');
    } finally {
      loadingClases = false;
    }
  }

  function validateForm() {
    errors = {};

    // Codigo validation
    if (!formData.codigo.trim()) {
      errors.codigo = 'El código es obligatorio';
    } else if (!/^[A-Za-z0-9\-]+$/.test(formData.codigo.trim())) {
      errors.codigo = 'El código solo puede contener letras, números y guiones';
    }

    // Nombre validation
    if (!formData.nombre.trim()) {
      errors.nombre = 'El nombre es obligatorio';
    } else if (formData.nombre.trim().length < 3) {
      errors.nombre = 'El nombre debe tener al menos 3 caracteres';
    }

    // Precio validation
    const precioValue = parsePrecio(formData.precio_display);
    if (precioValue === null) {
      errors.precio_unitario = 'El precio es obligatorio';
    } else if (precioValue <= 0) {
      errors.precio_unitario = 'El precio debe ser mayor a 0';
    } else if (precioValue > 999999.99) {
      errors.precio_unitario = 'El precio no puede superar Q999,999.99';
    } else if (precioValue.toString().includes('.') && precioValue.toString().split('.')[1].length > 2) {
      errors.precio_unitario = 'El precio no puede tener más de 2 decimales';
    }

    // Saldo validation
    if (formData.saldo < 0) {
      errors.saldo = 'El saldo no puede ser negativo';
    }

    // Tipo validation
    if (!formData.tipo_id) {
      errors.tipo_id = 'Debe seleccionar un tipo';
    }

    // Clase validation
    if (!formData.clase_id) {
      errors.clase_id = 'Debe seleccionar una clase';
    }

    return Object.keys(errors).length === 0;
  }

  function formatPrecio(value: number | string): string {
    if (!value) return '';
    
    const numValue = typeof value === 'string' ? parsePrecio(value) || 0 : value;
    
    return numValue.toLocaleString('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    });
  }

  function parsePrecio(value: string): number | null {
    if (!value || value.trim() === '') return null;
    
    // Remove currency symbols (Q, $, etc.) but keep digits, dots, and commas
    let cleaned = value.replace(/[^\d.,]/g, '');
    
    // Handle different formats:
    // 2,500.00 (American: comma as thousand, dot as decimal)
    // 2.500,00 (European: dot as thousand, comma as decimal)
    // 2500.00 (Simple decimal)
    // 2500,00 (Simple decimal with comma)
    
    if (cleaned.includes('.') && cleaned.includes(',')) {
      // Both dot and comma present - determine which is decimal separator
      const lastDotPos = cleaned.lastIndexOf('.');
      const lastCommaPos = cleaned.lastIndexOf(',');
      
      if (lastCommaPos > lastDotPos) {
        // European format: 2.500,00
        const parts = cleaned.split(',');
        const integerPart = parts[0].replace(/\./g, ''); // Remove thousand separators (dots)
        const decimalPart = parts[1] || '00';
        cleaned = `${integerPart}.${decimalPart}`;
      } else {
        // American format: 2,500.00
        cleaned = cleaned.replace(/,/g, ''); // Remove thousand separators (commas)
      }
    } else if (cleaned.includes(',')) {
      // Only comma - could be thousand separator or decimal separator
      const commaPos = cleaned.indexOf(',');
      const afterComma = cleaned.substring(commaPos + 1);
      
      if (afterComma.length <= 2) {
        // Likely decimal separator: 2500,00 or 2500,5
        cleaned = cleaned.replace(',', '.');
      } else {
        // Likely thousand separator: 2,500 or 10,000
        cleaned = cleaned.replace(/,/g, '');
      }
    }
    // If only dots, assume it's decimal format (2500.00)
    
    const parsed = parseFloat(cleaned);
    return isNaN(parsed) ? null : parsed;
  }

  function handlePrecioInput(event: Event) {
    const target = event.target as HTMLInputElement;
    const value = target.value;
    
    // Allow typing but don't format until blur
    formData.precio_display = value;
    
    // Clear price error while typing
    if (errors.precio_unitario) {
      delete errors.precio_unitario;
      errors = { ...errors };
    }
  }

  function handlePrecioBlur() {
    const precioValue = parsePrecio(formData.precio_display);
    if (precioValue !== null && precioValue > 0) {
      formData.precio_display = formatPrecio(precioValue);
    }
  }

  function handleTipoChange() {
    if (formData.tipo_id) {
      loadClases(formData.tipo_id);
    } else {
      clases = [];
      clasesFiltered = [];
      formData.clase_id = 0;
    }

    // Clear tipo error
    if (errors.tipo_id) {
      delete errors.tipo_id;
      errors = { ...errors };
    }
  }

  function handleClaseChange() {
    // Clear clase error
    if (errors.clase_id) {
      delete errors.clase_id;
      errors = { ...errors };
    }
  }

  async function handleSubmit() {
    if (!validateForm() || loading) return;

    loading = true;
    try {
      // Prepare data for submission
      const submitData: ProductoCreate = {
        ...formData,
        codigo: formData.codigo.trim(),
        nombre: formData.nombre.trim(),
        marca: formData.marca?.trim() || null,
        modelo: formData.modelo?.trim() || null,
        precio_unitario: parsePrecio(formData.precio_display)?.toString() || '0'
      };

      const createdProduct = await productosAPI.create(submitData);
      
      // Store the created product ID for image upload
      createdProductId = createdProduct.id;
      
      // Always show images step after creating product
      showImagesStep = true;
      
    } catch (error) {
      console.error('Error creating producto:', error);
      
      // Handle validation errors from backend
      if (error instanceof Error && error.message.includes('código')) {
        errors.codigo = 'Ya existe un producto con este código';
        errors = { ...errors };
      } else {
        notifications.error('Error al crear producto: ' + (error instanceof Error ? error.message : 'Error desconocido'));
      }
    } finally {
      loading = false;
    }
  }

  function handleImageUpload(event: CustomEvent<File[]>) {
    pendingImages = event.detail;
  }

  function handleImagesUploaded() {
    // Images have been uploaded successfully
    dispatch('created');
    resetForm();
  }

  function skipImages() {
    // User chose to skip image upload
    dispatch('created');
    resetForm();
  }

  function resetForm() {
    formData = {
      codigo: '',
      nombre: '',
      marca: '',
      modelo: '',
      precio_unitario: '',
      precio_display: '',
      saldo: 0,
      tipo_id: 0,
      clase_id: 0,
      is_status: true
    };
    errors = {};
    clases = [];
    clasesFiltered = [];
    
    // Reset images state
    createdProductId = null;
    showImagesStep = false;
    pendingImages = [];
  }

  function handleClose() {
    dispatch('close');
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleClose();
    }
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleClose();
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Modal Backdrop -->
<div 
  class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity z-50" 
  on:click={handleBackdropClick}
  aria-hidden="true"
>
  <!-- Modal -->
  <div class="fixed inset-0 z-50 overflow-y-auto">
    <div class="flex min-h-full items-end justify-center p-4 text-center sm:items-center sm:p-0">
      <div 
        class="relative transform overflow-hidden rounded-lg bg-white text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-lg"
        id="create-producto-modal"
      >
        <!-- Header -->
        <div class="bg-white px-6 pt-6 pb-4">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-3">
              <div class="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-100">
                <Package class="h-5 w-5 text-blue-600" />
              </div>
              <div>
                <h3 class="text-lg font-semibold text-gray-900">
                  {showImagesStep ? 'Agregar Imágenes' : 'Crear nuevo producto'}
                </h3>
                <p class="text-sm text-gray-500">
                  {showImagesStep ? 'Sube imágenes para tu producto recién creado' : 'Complete la información del producto'}
                </p>
              </div>
            </div>
            <button
              type="button"
              on:click={handleClose}
              class="rounded-md p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
            >
              <X class="h-5 w-5" />
            </button>
          </div>
        </div>

        <!-- Form or Images Step -->
        {#if showImagesStep}
          <!-- Images Upload Step -->
          <div class="px-6 py-4">
            <div class="mb-4 p-4 bg-green-50 border border-green-200 rounded-lg">
              <div class="flex items-center gap-2">
                <div class="flex h-8 w-8 items-center justify-center rounded-full bg-green-100">
                  <Package class="h-4 w-4 text-green-600" />
                </div>
                <div>
                  <p class="text-sm font-medium text-green-800">¡Producto creado exitosamente!</p>
                  <p class="text-xs text-green-600">Ahora puedes agregar imágenes a tu producto</p>
                </div>
              </div>
            </div>

            <!-- Product Gallery for uploading images -->
            <ProductoGallery 
              productoId={createdProductId} 
              imagenes={[]}
              on:imageUploaded={handleImagesUploaded}
              on:imagesChanged={() => {}}
            />

            <!-- Actions for images step -->
            <div class="flex justify-end gap-3 mt-6 pt-4 border-t">
              <button
                type="button"
                on:click={skipImages}
                class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
              >
                Omitir imágenes
              </button>
              <button
                type="button"
                on:click={handleImagesUploaded}
                class="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-green-600 border border-transparent rounded-md hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2"
              >
                Finalizar
              </button>
            </div>
          </div>
        {:else}
          <!-- Product Creation Form -->
          <form on:submit|preventDefault={handleSubmit}>
          <div class="bg-white px-6 pb-6 space-y-4">
            <!-- Codigo -->
            <div>
              <label for="codigo" class="block text-sm font-medium text-gray-700 mb-1">
                Código <span class="text-red-500">*</span>
              </label>
              <div class="relative">
                <Hash class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                <input
                  id="codigo"
                  type="text"
                  bind:value={formData.codigo}
                  placeholder="Ej: PROD001"
                  class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent {errors.codigo ? 'border-red-300' : ''}"
                  class:border-red-300={errors.codigo}
                />
              </div>
              {#if errors.codigo}
                <p class="mt-1 text-sm text-red-600">{errors.codigo}</p>
              {/if}
            </div>

            <!-- Nombre -->
            <div>
              <label for="nombre" class="block text-sm font-medium text-gray-700 mb-1">
                Nombre <span class="text-red-500">*</span>
              </label>
              <div class="relative">
                <Package class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                <input
                  id="nombre"
                  type="text"
                  bind:value={formData.nombre}
                  placeholder="Nombre del producto"
                  class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  class:border-red-300={errors.nombre}
                />
              </div>
              {#if errors.nombre}
                <p class="mt-1 text-sm text-red-600">{errors.nombre}</p>
              {/if}
            </div>

            <!-- Marca y Modelo -->
            <div class="grid grid-cols-2 gap-4">
              <div>
                <label for="marca" class="block text-sm font-medium text-gray-700 mb-1">
                  Marca
                </label>
                <div class="relative">
                  <Tag class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <input
                    id="marca"
                    type="text"
                    bind:value={formData.marca}
                    placeholder="Marca"
                    class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>
              <div>
                <label for="modelo" class="block text-sm font-medium text-gray-700 mb-1">
                  Modelo
                </label>
                <input
                  id="modelo"
                  type="text"
                  bind:value={formData.modelo}
                  placeholder="Modelo"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>

            <!-- Precio y Saldo -->
            <div class="grid grid-cols-2 gap-4">
              <div>
                <label for="precio" class="block text-sm font-medium text-gray-700 mb-1">
                  Precio unitario <span class="text-red-500">*</span>
                </label>
                <div class="relative">
                  <span class="absolute left-3 top-1/2 transform -translate-y-1/2 text-sm font-medium text-gray-400">Q</span>
                  <input
                    id="precio"
                    type="text"
                    bind:value={formData.precio_display}
                    on:input={handlePrecioInput}
                    on:blur={handlePrecioBlur}
                    placeholder="Q 0.00"
                    class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    class:border-red-300={errors.precio_unitario}
                  />
                </div>
                {#if errors.precio_unitario}
                  <p class="mt-1 text-sm text-red-600">{errors.precio_unitario}</p>
                {/if}
              </div>
              <div>
                <label for="saldo" class="block text-sm font-medium text-gray-700 mb-1">
                  Saldo inicial
                </label>
                <input
                  id="saldo"
                  type="number"
                  min="0"
                  bind:value={formData.saldo}
                  placeholder="0"
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  class:border-red-300={errors.saldo}
                />
                {#if errors.saldo}
                  <p class="mt-1 text-sm text-red-600">{errors.saldo}</p>
                {/if}
              </div>
            </div>

            <!-- Tipo y Clase -->
            <div class="grid grid-cols-2 gap-4">
              <div>
                <label for="tipo" class="block text-sm font-medium text-gray-700 mb-1">
                  Tipo <span class="text-red-500">*</span>
                </label>
                <div class="relative">
                  <Layers class="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <select
                    id="tipo"
                    bind:value={formData.tipo_id}
                    on:change={handleTipoChange}
                    disabled={loadingTipos}
                    class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-50"
                    class:border-red-300={errors.tipo_id}
                  >
                    <option value={0}>Seleccionar tipo</option>
                    {#each tipos as tipo}
                      <option value={tipo.id_tipo}>{tipo.nombre}</option>
                    {/each}
                  </select>
                </div>
                {#if errors.tipo_id}
                  <p class="mt-1 text-sm text-red-600">{errors.tipo_id}</p>
                {/if}
              </div>
              <div>
                <label for="clase" class="block text-sm font-medium text-gray-700 mb-1">
                  Clase <span class="text-red-500">*</span>
                </label>
                <select
                  id="clase"
                  bind:value={formData.clase_id}
                  on:change={handleClaseChange}
                  disabled={loadingClases || !formData.tipo_id}
                  class="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-50"
                  class:border-red-300={errors.clase_id}
                >
                  <option value={0}>Seleccionar clase</option>
                  {#each clasesFiltered as clase}
                    <option value={clase.id_clase}>{clase.nombre}</option>
                  {/each}
                </select>
                {#if errors.clase_id}
                  <p class="mt-1 text-sm text-red-600">{errors.clase_id}</p>
                {/if}
              </div>
            </div>

            <!-- Estado -->
            <div>
              <label class="flex items-center">
                <input
                  type="checkbox"
                  bind:checked={formData.is_status}
                  class="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span class="ml-2 text-sm text-gray-700">
                  Producto activo
                </span>
              </label>
              <p class="mt-1 text-xs text-gray-500">
                Los productos inactivos no aparecerán en el catálogo
              </p>
            </div>
          </div>

          <!-- Footer -->
          <div class="bg-gray-50 px-6 py-4 flex justify-end gap-3">
            <button
              type="button"
              on:click={handleClose}
              disabled={loading}
              class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={loading}
              class="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {#if loading}
                <LoadingSpinner size="sm" />
                Creando...
              {:else}
                <Package class="h-4 w-4" />
                Crear producto
              {/if}
            </button>
          </div>
          </form>
        {/if}
      </div>
    </div>
  </div>
</div>