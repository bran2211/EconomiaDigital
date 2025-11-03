<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Package, Hash, Tag, Layers, Power, PowerOff, Image as ImageIcon } from 'lucide-svelte';
  import { productosAPI, type Producto, type ProductoUpdate, type TipoCategoria, type ClaseCategoria } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import ProductoStatusBadge from './ProductoStatusBadge.svelte';
  import ProductoGallery from './ProductoGallery.svelte';

  const dispatch = createEventDispatcher<{
    updated: Producto;
    close: void;
  }>();

  export let productoId: number;

  let loading = false;
  let loadingProduct = false;
  let loadingTipos = false;
  let loadingClases = false;
  let activeTab: 'details' | 'images' | 'offers' = 'details';

  // Original product data
  let originalProduct: Producto | null = null;
  
  // Catalogs
  let tipos: TipoCategoria[] = [];
  let clases: ClaseCategoria[] = [];
  let clasesFiltered: ClaseCategoria[] = [];

  // Form data
  let formData: ProductoUpdate & { precio_display: string; precio_oferta_display: string } = {
    codigo: '',
    nombre: '',
    marca: '',
    modelo: '',
    precio_unitario: '',
    precio_display: '',
    saldo: 0,
    tipo_id: 0,
    clase_id: 0,
    is_status: true,
    // Campos de ofertas
    en_oferta: false,
    precio_oferta: '',
    precio_oferta_display: '',
    descuento_porcentaje: 0,
    fecha_inicio_oferta: '',
    fecha_fin_oferta: ''
  };

  // Validation errors
  let errors: Record<string, string> = {};

  onMount(async () => {
    await Promise.all([loadProduct(), loadTipos()]);
    
    // Focus first input
    setTimeout(() => {
      const firstInput = document.querySelector('#edit-producto-modal input');
      if (firstInput instanceof HTMLElement) {
        firstInput.focus();
      }
    }, 100);
  });

  async function loadProduct() {
    loadingProduct = true;
    try {
      originalProduct = await productosAPI.getById(productoId);
      
      // Populate form with product data
      formData = {
        codigo: originalProduct.codigo,
        nombre: originalProduct.nombre,
        marca: originalProduct.marca || '',
        modelo: originalProduct.modelo || '',
        precio_unitario: originalProduct.precio_unitario,
        precio_display: formatPrecio(originalProduct.precio_unitario),
        saldo: originalProduct.saldo,
        tipo_id: originalProduct.tipo_id,
        clase_id: originalProduct.clase_id,
        is_status: originalProduct.is_status,
        // Campos de ofertas
        en_oferta: originalProduct.en_oferta || false,
        precio_oferta: originalProduct.precio_oferta || '',
        precio_oferta_display: originalProduct.precio_oferta ? formatPrecio(originalProduct.precio_oferta) : '',
        descuento_porcentaje: originalProduct.descuento_porcentaje || 0,
        fecha_inicio_oferta: originalProduct.fecha_inicio_oferta ? originalProduct.fecha_inicio_oferta.split('T')[0] : '',
        fecha_fin_oferta: originalProduct.fecha_fin_oferta ? originalProduct.fecha_fin_oferta.split('T')[0] : ''
      };
      
      // Load clases for the selected tipo
      if (originalProduct.tipo_id) {
        await loadClases(originalProduct.tipo_id);
      }
      
    } catch (error) {
      console.error('Error loading product:', error);
      notifications.error('Error al cargar producto');
      handleClose();
    } finally {
      loadingProduct = false;
    }
  }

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
      return;
    }

    loadingClases = true;
    try {
      clases = await productosAPI.getClases(tipoId);
      clasesFiltered = clases;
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
    if (!formData.codigo?.trim()) {
      errors.codigo = 'El código es obligatorio';
    } else if (!/^[A-Za-z0-9\-]+$/.test(formData.codigo.trim())) {
      errors.codigo = 'El código solo puede contener letras, números y guiones';
    }

    // Nombre validation
    if (!formData.nombre?.trim()) {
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
    if (formData.saldo !== undefined && formData.saldo < 0) {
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

    // Validación de ofertas
    if (formData.en_oferta) {
      if (!formData.precio_oferta || parseFloat(formData.precio_oferta) <= 0) {
        errors.precio_oferta = 'El precio de oferta es obligatorio cuando está en oferta';
      } else if (parseFloat(formData.precio_oferta) >= parseFloat(formData.precio_unitario || '0')) {
        errors.precio_oferta = 'El precio de oferta debe ser menor al precio normal';
      }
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

  async function handleTipoChange() {
    if (formData.tipo_id) {
      await loadClases(formData.tipo_id);
      // Reset clase if it doesn't belong to the new tipo
      if (formData.clase_id && !clasesFiltered.some(c => c.id_clase === formData.clase_id)) {
        formData.clase_id = 0;
      }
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

  function handlePrecioOfertaChange(event: Event) {
    const target = event.target as HTMLInputElement;
    const value = target.value;

    // Update display value
    formData.precio_oferta_display = value;

    // Update actual value for API
    formData.precio_oferta = value.replace(/[^\d.]/g, '');

    // Calculate discount percentage if precio_unitario exists
    if (formData.precio_unitario && formData.precio_oferta) {
      const precioOriginal = parseFloat(formData.precio_unitario);
      const precioOferta = parseFloat(formData.precio_oferta);

      if (precioOriginal > 0 && precioOferta < precioOriginal) {
        const descuento = Math.round(((precioOriginal - precioOferta) / precioOriginal) * 100);
        formData.descuento_porcentaje = descuento;
      }
    }

    // Clear errors
    if (errors.precio_oferta) {
      delete errors.precio_oferta;
      errors = { ...errors };
    }
  }

  function handleDescuentoChange(event: Event) {
    const target = event.target as HTMLInputElement;
    const descuento = parseInt(target.value) || 0;

    formData.descuento_porcentaje = Math.min(100, Math.max(0, descuento));

    // Calculate offer price if precio_unitario exists
    if (formData.precio_unitario && formData.descuento_porcentaje > 0) {
      const precioOriginal = parseFloat(formData.precio_unitario);
      const precioOferta = precioOriginal * (1 - formData.descuento_porcentaje / 100);

      formData.precio_oferta = precioOferta.toFixed(2);
      formData.precio_oferta_display = formatPrecio(formData.precio_oferta);
    }
  }

  function getChangedFields(): ProductoUpdate {
    if (!originalProduct) return {};
    
    const changes: ProductoUpdate = {};
    
    if (formData.codigo !== originalProduct.codigo) changes.codigo = formData.codigo?.trim();
    if (formData.nombre !== originalProduct.nombre) changes.nombre = formData.nombre?.trim();
    if (formData.marca !== (originalProduct.marca || '')) changes.marca = formData.marca?.trim() || null;
    if (formData.modelo !== (originalProduct.modelo || '')) changes.modelo = formData.modelo?.trim() || null;
    
    const newPrecio = parsePrecio(formData.precio_display);
    const originalPrecio = typeof originalProduct.precio_unitario === 'string' 
      ? parseFloat(originalProduct.precio_unitario) 
      : originalProduct.precio_unitario;
    if (newPrecio !== null && newPrecio !== originalPrecio) {
      changes.precio_unitario = newPrecio.toString();
    }
    
    if (formData.saldo !== originalProduct.saldo) changes.saldo = formData.saldo;
    if (formData.tipo_id !== originalProduct.tipo_id) changes.tipo_id = formData.tipo_id;
    if (formData.clase_id !== originalProduct.clase_id) changes.clase_id = formData.clase_id;

    // Campos de ofertas
    if (formData.en_oferta !== (originalProduct.en_oferta || false)) {
      changes.en_oferta = formData.en_oferta;
    }

    if (formData.precio_oferta !== (originalProduct.precio_oferta || '')) {
      changes.precio_oferta = formData.precio_oferta || null;
    }

    if (formData.descuento_porcentaje !== (originalProduct.descuento_porcentaje || 0)) {
      changes.descuento_porcentaje = formData.descuento_porcentaje || null;
    }

    if (formData.fecha_inicio_oferta !== (originalProduct.fecha_inicio_oferta?.split('T')[0] || '')) {
      changes.fecha_inicio_oferta = formData.fecha_inicio_oferta || null;
    }

    if (formData.fecha_fin_oferta !== (originalProduct.fecha_fin_oferta?.split('T')[0] || '')) {
      changes.fecha_fin_oferta = formData.fecha_fin_oferta || null;
    }

    return changes;
  }

  async function handleSubmit() {
    if (!validateForm() || loading || !originalProduct) return;

    const changes = getChangedFields();

    // Debug: mostrar cambios
    console.log('🔍 Campos cambiados:', changes);
    console.log('🔍 FormData ofertas:', {
      en_oferta: formData.en_oferta,
      precio_oferta: formData.precio_oferta,
      descuento_porcentaje: formData.descuento_porcentaje
    });

    // If no changes, just close
    if (Object.keys(changes).length === 0) {
      notifications.info('No hay cambios que guardar');
      return;
    }

    loading = true;
    try {
      const updatedProduct = await productosAPI.update(productoId, changes);
      
      notifications.success('Producto actualizado exitosamente');
      dispatch('updated', updatedProduct);
      
    } catch (error) {
      console.error('Error updating producto:', error);
      
      // Handle validation errors from backend
      if (error instanceof Error && error.message.includes('código')) {
        errors.codigo = 'Ya existe otro producto con este código';
        errors = { ...errors };
      } else {
        notifications.error('Error al actualizar producto: ' + (error instanceof Error ? error.message : 'Error desconocido'));
      }
    } finally {
      loading = false;
    }
  }

  async function handleToggleStatus() {
    if (!originalProduct || loading) return;
    
    const newStatus = !formData.is_status;
    const action = newStatus ? 'activar' : 'desactivar';
    
    if (!confirm(`¿Estás seguro de que quieres ${action} este producto?`)) return;

    loading = true;
    try {
      const updatedProduct = newStatus 
        ? await productosAPI.activate(productoId)
        : await productosAPI.deactivate(productoId);
      
      formData.is_status = updatedProduct.is_status;
      notifications.success(`Producto ${newStatus ? 'activado' : 'desactivado'} exitosamente`);
      dispatch('updated', updatedProduct);
      
    } catch (error) {
      console.error('Error toggling status:', error);
      notifications.error(`Error al ${action} producto`);
    } finally {
      loading = false;
    }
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

  // Gallery event handlers
  function handleImageUploaded() {
    // Reload product to get updated images
    loadProduct();
  }

  function handleImageDeleted() {
    // Reload product to get updated images
    loadProduct();
  }

  function handlePrincipalChanged() {
    // Reload product to get updated images
    loadProduct();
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
        class="relative transform overflow-hidden rounded-lg bg-white text-left shadow-xl transition-all sm:my-8 sm:w-full sm:max-w-4xl"
        id="edit-producto-modal"
      >
        {#if loadingProduct}
          <!-- Loading state -->
          <div class="bg-white px-6 py-12 text-center">
            <LoadingSpinner />
            <p class="mt-2 text-sm text-gray-500">Cargando producto...</p>
          </div>
        {:else if originalProduct}
          <!-- Header -->
          <div class="bg-white px-6 pt-6 pb-4 border-b border-gray-200">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-3">
                <div class="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-100">
                  <Package class="h-5 w-5 text-blue-600" />
                </div>
                <div>
                  <h3 class="text-lg font-semibold text-gray-900">
                    Editar producto
                  </h3>
                  <div class="flex items-center gap-2 mt-1">
                    <span class="text-sm text-gray-500 font-mono">{originalProduct.codigo}</span>
                    <ProductoStatusBadge is_status={originalProduct.is_status} size="sm" />
                  </div>
                </div>
              </div>
              <div class="flex items-center gap-2">
                <!-- Status toggle -->
                <button
                  type="button"
                  on:click={handleToggleStatus}
                  disabled={loading}
                  class="inline-flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed {formData.is_status 
                    ? 'text-red-700 bg-red-50 hover:bg-red-100 border border-red-200' 
                    : 'text-green-700 bg-green-50 hover:bg-green-100 border border-green-200'}"
                >
                  {#if formData.is_status}
                    <PowerOff class="h-4 w-4" />
                    Desactivar
                  {:else}
                    <Power class="h-4 w-4" />
                    Activar
                  {/if}
                </button>
                
                <button
                  type="button"
                  on:click={handleClose}
                  class="rounded-md p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 transition-colors"
                >
                  <X class="h-5 w-5" />
                </button>
              </div>
            </div>

            <!-- Tabs -->
            <div class="flex mt-4">
              <button
                type="button"
                on:click={() => activeTab = 'details'}
                class="px-4 py-2 text-sm font-medium border-b-2 transition-colors {activeTab === 'details'
                  ? 'text-blue-600 border-blue-600'
                  : 'text-gray-500 border-transparent hover:text-gray-700 hover:border-gray-300'}"
              >
                <Package class="inline h-4 w-4 mr-2" />
                Detalles
              </button>
              <button
                type="button"
                on:click={() => activeTab = 'offers'}
                class="px-4 py-2 text-sm font-medium border-b-2 transition-colors {activeTab === 'offers'
                  ? 'text-blue-600 border-blue-600'
                  : 'text-gray-500 border-transparent hover:text-gray-700 hover:border-gray-300'}"
              >
                <Tag class="inline h-4 w-4 mr-2" />
                Ofertas {formData.en_oferta ? '🔥' : ''}
              </button>
              <button
                type="button"
                on:click={() => activeTab = 'images'}
                class="px-4 py-2 text-sm font-medium border-b-2 transition-colors {activeTab === 'images'
                  ? 'text-blue-600 border-blue-600'
                  : 'text-gray-500 border-transparent hover:text-gray-700 hover:border-gray-300'}"
              >
                <ImageIcon class="inline h-4 w-4 mr-2" />
                Imágenes ({originalProduct.imagenes?.length || 0})
              </button>
            </div>
          </div>

          <!-- Content -->
          <div class="bg-white">
            {#if activeTab === 'details'}
              <!-- Product Details Form -->
              <form on:submit|preventDefault={handleSubmit}>
                <div class="px-6 pb-6 pt-4 space-y-4 max-h-96 overflow-y-auto">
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
                        class="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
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
                        Saldo actual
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

                </div>

                <!-- Form Footer -->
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
                      Guardando...
                    {:else}
                      <Package class="h-4 w-4" />
                      Guardar cambios
                    {/if}
                  </button>
                </div>
              </form>
            {:else if activeTab === 'offers'}
              <!-- Offers Form -->
              <form on:submit|preventDefault={handleSubmit}>
                <div class="px-6 pb-6 pt-4 space-y-6 max-h-96 overflow-y-auto">

                  <!-- Activar oferta -->
                  <div class="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                    <div>
                      <label for="en_oferta" class="text-sm font-medium text-gray-700">
                        Activar oferta especial
                      </label>
                      <p class="text-xs text-gray-500">El producto aparecerá en la sección de ofertas</p>
                    </div>
                    <label class="relative inline-flex items-center cursor-pointer">
                      <input
                        type="checkbox"
                        bind:checked={formData.en_oferta}
                        class="sr-only peer"
                      />
                      <div class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                    </label>
                  </div>

                  {#if formData.en_oferta}
                    <!-- Precio de oferta -->
                    <div class="grid grid-cols-2 gap-4">
                      <div>
                        <label for="precio_oferta" class="block text-sm font-medium text-gray-700 mb-1">
                          Precio de oferta <span class="text-red-500">*</span>
                        </label>
                        <div class="relative">
                          <span class="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500 text-sm">Q</span>
                          <input
                            type="text"
                            id="precio_oferta"
                            bind:value={formData.precio_oferta_display}
                            on:input={handlePrecioOfertaChange}
                            placeholder="0.00"
                            class="w-full pl-8 pr-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 {errors.precio_oferta ? 'border-red-300' : ''}"
                          />
                        </div>
                        {#if errors.precio_oferta}
                          <p class="text-red-500 text-xs mt-1">{errors.precio_oferta}</p>
                        {/if}
                      </div>

                      <div>
                        <label for="descuento_porcentaje" class="block text-sm font-medium text-gray-700 mb-1">
                          Descuento %
                        </label>
                        <div class="relative">
                          <input
                            type="number"
                            id="descuento_porcentaje"
                            bind:value={formData.descuento_porcentaje}
                            on:input={handleDescuentoChange}
                            min="0"
                            max="100"
                            placeholder="0"
                            class="w-full pr-8 pl-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                          />
                          <span class="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-500 text-sm">%</span>
                        </div>
                      </div>
                    </div>

                    <!-- Mostrar ahorro calculado -->
                    {#if formData.precio_unitario && formData.precio_oferta}
                      {@const precioOriginal = parseFloat(formData.precio_unitario)}
                      {@const precioOferta = parseFloat(formData.precio_oferta)}
                      {@const ahorro = precioOriginal - precioOferta}
                      {#if ahorro > 0}
                        <div class="p-3 bg-green-50 border border-green-200 rounded-lg">
                          <div class="flex items-center text-green-800">
                            <svg class="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
                              <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/>
                            </svg>
                            <span class="font-medium">El cliente ahorra Q{ahorro.toFixed(2)}</span>
                          </div>
                        </div>
                      {/if}
                    {/if}

                    <!-- Fechas de oferta (opcional) -->
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-3">
                        Vigencia de la oferta (opcional)
                      </label>
                      <div class="grid grid-cols-2 gap-4">
                        <div>
                          <label for="fecha_inicio_oferta" class="block text-xs text-gray-600 mb-1">
                            Fecha de inicio
                          </label>
                          <input
                            type="date"
                            id="fecha_inicio_oferta"
                            bind:value={formData.fecha_inicio_oferta}
                            class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                          />
                        </div>
                        <div>
                          <label for="fecha_fin_oferta" class="block text-xs text-gray-600 mb-1">
                            Fecha de fin
                          </label>
                          <input
                            type="date"
                            id="fecha_fin_oferta"
                            bind:value={formData.fecha_fin_oferta}
                            class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                          />
                        </div>
                      </div>
                      <p class="text-xs text-gray-500 mt-2">
                        Si no especificas fechas, la oferta será permanente hasta que la desactives
                      </p>
                    </div>
                  {:else}
                    <div class="text-center py-8 text-gray-500">
                      <Tag class="mx-auto h-12 w-12 mb-3 text-gray-400" />
                      <p>Activa la oferta para configurar precio especial y descuentos</p>
                    </div>
                  {/if}
                </div>

                <!-- Form Actions for Offers -->
                <div class="px-6 py-4 bg-gray-50 border-t border-gray-200 flex justify-end space-x-2">
                  <button
                    type="button"
                    on:click={handleClose}
                    class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors"
                    disabled={loading}
                  >
                    Cancelar
                  </button>
                  <button
                    type="submit"
                    class="px-4 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    disabled={loading}
                  >
                    {#if loading}
                      <LoadingSpinner size="sm" color="white" />
                      Guardando...
                    {:else}
                      Guardar cambios
                    {/if}
                  </button>
                </div>
              </form>
            {:else if activeTab === 'images'}
              <!-- Product Images -->
              <div class="px-6 pb-6 pt-4 max-h-96 overflow-y-auto">
                <ProductoGallery
                  productoId={originalProduct.id}
                  imagenes={originalProduct.imagenes || []}
                  on:imageUploaded={handleImageUploaded}
                  on:imageDeleted={handleImageDeleted}
                  on:principalChanged={handlePrincipalChanged}
                />
              </div>

              <!-- Images Footer -->
              <div class="bg-gray-50 px-6 py-4 flex justify-end">
                <button
                  type="button"
                  on:click={handleClose}
                  class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
                >
                  Cerrar
                </button>
              </div>
            {/if}
          </div>
        {/if}
      </div>
    </div>
  </div>
</div>