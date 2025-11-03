<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo, type FiltrosCatalogo } from '../../lib/api/catalog';
  import { formatPriceQuetzales } from '../../lib/utils/formatters';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';
  import Badge from '../ui/Badge.svelte';
  import Button from '../ui/Button.svelte';
  import Pagination from '../ui/Pagination.svelte';
  import SkeletonCard from '../ui/SkeletonCard.svelte';

  export let titulo = 'Ofertas Especiales';
  export let subtitulo = 'Aprovecha nuestros descuentos exclusivos';
  export let soloVigentes = true;
  export let tipoId: number | null = null;
  export let claseId: number | null = null;
  export let precioMin: number | null = null;
  export let precioMax: number | null = null;
  export let limit = 24;

  let productos: ProductoCatalogo[] = [];
  let loading = true;
  let error: string | null = null;
  let totalProductos = 0;
  let paginaActual = 1;
  let totalPaginas = 0;
  let hasNext = false;
  let hasPrev = false;

  // Estado de vista
  let vistaGrid = true;

  async function cargarOfertas() {
    try {
      loading = true;
      error = null;

      const response = await catalogAPI.getProductosEnOferta({
        page: paginaActual,
        limit,
        solo_vigentes: soloVigentes,
        tipo_id: tipoId,
        clase_id: claseId,
        precio_min: precioMin,
        precio_max: precioMax
      });

      productos = response.productos || response.items || [];
      totalProductos = response.total;
      totalPaginas = response.pages || response.total_pages;
      hasNext = response.has_next;
      hasPrev = response.has_prev;

    } catch (err) {
      console.error('Error al cargar ofertas:', err);
      error = 'Error al cargar las ofertas. Por favor, intenta de nuevo.';
      productos = [];
    } finally {
      loading = false;
    }
  }

  function handlePageChange(page: number) {
    paginaActual = page;
    cargarOfertas();
  }

  function toggleVista() {
    vistaGrid = !vistaGrid;
  }

  function calcularDescuento(producto: ProductoCatalogo): number | null {
    if (producto.en_oferta && producto.precio_oferta && producto.precio_unitario) {
      const precioOriginal = parseFloat(producto.precio_unitario);
      const precioOferta = parseFloat(producto.precio_oferta);
      const descuento = ((precioOriginal - precioOferta) / precioOriginal) * 100;
      return Math.round(descuento);
    }
    return producto.descuento_porcentaje || null;
  }

  function formatearPrecio(precio: string | number): string {
    const precioNum = typeof precio === 'string' ? parseFloat(precio) : precio;
    return formatPriceQuetzales(precioNum);
  }

  // Cargar ofertas al montar el componente
  onMount(() => {
    cargarOfertas();
  });

  // Reactivo: recargar cuando cambien los filtros
  $: if (soloVigentes !== undefined || tipoId !== undefined || claseId !== undefined ||
         precioMin !== undefined || precioMax !== undefined) {
    paginaActual = 1;
    cargarOfertas();
  }
</script>

<div class="ofertas-container">
  <!-- Header con título y controles -->
  <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between mb-8">
    <div class="mb-4 lg:mb-0">
      <h2 class="text-3xl font-bold text-gray-900 mb-2">{titulo}</h2>
      {#if subtitulo}
        <p class="text-gray-600 text-lg">{subtitulo}</p>
      {/if}

      {#if totalProductos > 0}
        <div class="flex items-center gap-2 mt-2">
          <Badge variant="success" size="sm">
            {totalProductos} {totalProductos === 1 ? 'oferta disponible' : 'ofertas disponibles'}
          </Badge>
          {#if soloVigentes}
            <Badge variant="primary" size="sm">
              Solo ofertas vigentes
            </Badge>
          {/if}
        </div>
      {/if}
    </div>

    <!-- Controles de vista -->
    <div class="flex items-center gap-3">
      <div class="bg-gray-100 rounded-lg p-1 flex">
        <button
          class="p-2 rounded-md transition-colors {vistaGrid ? 'bg-white shadow-sm text-blue-600' : 'text-gray-600 hover:text-gray-900'}"
          on:click={toggleVista}
          aria-label="Vista en cuadrícula"
        >
          <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path d="M5 3a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2V5a2 2 0 00-2-2H5zM5 11a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2v-2a2 2 0 00-2-2H5zM11 5a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V5zM11 13a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"/>
          </svg>
        </button>
        <button
          class="p-2 rounded-md transition-colors {!vistaGrid ? 'bg-white shadow-sm text-blue-600' : 'text-gray-600 hover:text-gray-900'}"
          on:click={toggleVista}
          aria-label="Vista en lista"
        >
          <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M3 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clip-rule="evenodd"/>
          </svg>
        </button>
      </div>
    </div>
  </div>

  <!-- Loading State -->
  {#if loading}
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
      {#each Array(8) as _}
        <SkeletonCard />
      {/each}
    </div>

  <!-- Error State -->
  {:else if error}
    <div class="text-center py-12">
      <div class="text-red-500 mb-4">
        <svg class="w-16 h-16 mx-auto" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
        </svg>
      </div>
      <h3 class="text-lg font-semibold text-gray-900 mb-2">Error al cargar ofertas</h3>
      <p class="text-gray-600 mb-4">{error}</p>
      <Button variant="primary" on:click={cargarOfertas}>
        Intentar de nuevo
      </Button>
    </div>

  <!-- Empty State -->
  {:else if productos.length === 0}
    <div class="text-center py-12">
      <div class="text-gray-400 mb-4">
        <svg class="w-16 h-16 mx-auto" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M10 2L3 7v11a1 1 0 001 1h12a1 1 0 001-1V7l-7-5zM8.5 13a1.5 1.5 0 113 0 1.5 1.5 0 01-3 0z" clip-rule="evenodd"/>
        </svg>
      </div>
      <h3 class="text-lg font-semibold text-gray-900 mb-2">No hay ofertas disponibles</h3>
      <p class="text-gray-600 mb-4">
        {#if soloVigentes}
          No hay ofertas vigentes en este momento.
        {:else}
          No se encontraron ofertas que coincidan con los filtros aplicados.
        {/if}
      </p>
      <Button variant="outline" href="/tienda">
        Ver todos los productos
      </Button>
    </div>

  <!-- Products Grid -->
  {:else}
    <!-- Vista en cuadrícula -->
    {#if vistaGrid}
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {#each productos as producto}
          <div class="relative">
            <!-- Badge de descuento -->
            {#if producto.en_oferta}
              {@const descuento = calcularDescuento(producto)}
              {#if descuento}
                <div class="absolute top-2 left-2 z-10">
                  <Badge variant="danger" size="sm" class="font-bold">
                    -{descuento}%
                  </Badge>
                </div>
              {/if}
            {/if}

            <!-- Card del producto -->
            <ProductCard
              id={producto.id.toString()}
              name={producto.nombre}
              description=""
              price={Math.round((producto.en_oferta && producto.precio_oferta
                ? parseFloat(producto.precio_oferta)
                : parseFloat(producto.precio_unitario)) * 100)}
              originalPrice={producto.en_oferta && producto.precio_oferta
                ? Math.round(parseFloat(producto.precio_unitario) * 100)
                : null}
              image={producto.imagen_principal?.url || ''}
              rating={4.0}
              reviewCount={0}
              inStock={producto.en_stock}
              stockCount={parseInt(producto.stock_disponible || producto.saldo || '0')}
              isNew={false}
              isFeatured={false}
              slug={producto.slug || `producto-${producto.id}`}
              brand={producto.marca || ''}
              category={producto.clase_id?.toString() || ''}
              codigo={producto.codigo}
              imagenes={producto.imagenes || []}
              class="h-full hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1"
            />

            <!-- Información adicional de oferta -->
            {#if producto.en_oferta && producto.precio_oferta}
              <div class="mt-2 text-center">
                <div class="flex items-center justify-center gap-2">
                  <span class="text-lg font-bold text-green-600">
                    {formatearPrecio(producto.precio_oferta)}
                  </span>
                  <span class="text-sm text-gray-500 line-through">
                    {formatearPrecio(producto.precio_unitario)}
                  </span>
                </div>
                {#if parseFloat(producto.precio_unitario) - parseFloat(producto.precio_oferta) > 0}
                  <div class="text-sm text-green-600 font-medium">
                    Ahorras {formatearPrecio(parseFloat(producto.precio_unitario) - parseFloat(producto.precio_oferta))}
                  </div>
                {/if}
              </div>
            {/if}
          </div>
        {/each}
      </div>

    <!-- Vista en lista -->
    {:else}
      <div class="space-y-4">
        {#each productos as producto}
          <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
            <div class="flex flex-col lg:flex-row lg:items-center gap-4">
              <!-- Imagen del producto -->
              <div class="flex-shrink-0">
                <img
                  src={producto.imagen_principal?.url || '/placeholder-product.jpg'}
                  alt={producto.nombre}
                  class="w-24 h-24 object-cover rounded-lg"
                  loading="lazy"
                />
              </div>

              <!-- Información del producto -->
              <div class="flex-grow">
                <div class="flex items-start justify-between">
                  <div>
                    <h3 class="text-lg font-semibold text-gray-900 mb-1">{producto.nombre}</h3>
                    {#if producto.marca}
                      <p class="text-sm text-gray-600 mb-2">Marca: {producto.marca}</p>
                    {/if}

                    <!-- Precios -->
                    <div class="flex items-center gap-3">
                      {#if producto.en_oferta && producto.precio_oferta}
                        <span class="text-xl font-bold text-green-600">
                          {formatearPrecio(producto.precio_oferta)}
                        </span>
                        <span class="text-lg text-gray-500 line-through">
                          {formatearPrecio(producto.precio_unitario)}
                        </span>
                        {@const descuento = calcularDescuento(producto)}
                        {#if descuento}
                          <Badge variant="danger" size="sm">-{descuento}%</Badge>
                        {/if}
                      {:else}
                        <span class="text-xl font-bold text-gray-900">
                          {formatearPrecio(producto.precio_unitario)}
                        </span>
                      {/if}
                    </div>
                  </div>

                  <!-- Botón de acción -->
                  <div class="flex-shrink-0">
                    <Button
                      variant="primary"
                      size="sm"
                      href="/producto/{producto.codigo}"
                    >
                      Ver detalles
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        {/each}
      </div>
    {/if}

    <!-- Paginación -->
    {#if totalPaginas > 1}
      <div class="mt-12">
        <Pagination
          currentPage={paginaActual}
          totalPages={totalPaginas}
          {hasNext}
          {hasPrev}
          onPageChange={handlePageChange}
        />
      </div>
    {/if}
  {/if}
</div>

<style>
  .ofertas-container {
    @apply w-full;
  }

  /* Animaciones para las cards */
  :global(.ofertas-container .product-card) {
    transition: all 0.3s ease;
  }

  :global(.ofertas-container .product-card:hover) {
    transform: translateY(-4px);
    box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
  }
</style>