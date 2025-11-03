<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo, type FiltrosCatalogo, type CategoriaCatalogo } from '../../lib/api/catalog';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';
  import Badge from '../ui/Badge.svelte';
  import Button from '../ui/Button.svelte';
  import Pagination from '../ui/Pagination.svelte';

  export let categoriaId: number;
  export let categoriaSlug: string = '';

  let productos: ProductoCatalogo[] = [];
  let categoria: CategoriaCatalogo | null = null;
  let loading = true;
  let error: string | null = null;
  let totalProductos = 0;
  let paginaActual = 1;
  let productosPorPagina = 24;
  let totalPaginas = 0;
  let hasNext = false;
  let hasPrev = false;

  // Filtros activos
  let filtros: FiltrosCatalogo = {
    page: 1,
    limit: productosPorPagina,
    clase_id: categoriaId,
    solo_disponibles: false,
    orden: 'nombre',
    direccion: 'asc'
  };

  // Estado de vista
  let vistaGrid = true;
  let ordenActual = 'nombre';
  let direccionActual = 'asc';

  async function cargarDatosCategoria() {
    try {
      loading = true;
      error = null;

      // Cargar información de la categoría y productos en paralelo
      const [categoriasResponse, productosResponse] = await Promise.all([
        catalogAPI.getCategorias(true),
        catalogAPI.getProductosPorCategoria(categoriaId, filtros)
      ]);

      // Encontrar la categoría específica
      categoria = categoriasResponse.categorias.find(cat => cat.id === categoriaId) || null;

      // Actualizar productos
      productos = productosResponse.productos;
      totalProductos = productosResponse.total;
      paginaActual = productosResponse.page;
      productosPorPagina = productosResponse.limit;
      totalPaginas = productosResponse.total_pages;
      hasNext = productosResponse.has_next;
      hasPrev = productosResponse.has_prev;

    } catch (err) {
      console.error('Error al cargar datos de categoría:', err);
      error = err instanceof Error ? err.message : 'Error al cargar datos de categoría';
    } finally {
      loading = false;
    }
  }

  function aplicarFiltros(nuevosFiltros: Partial<FiltrosCatalogo>) {
    filtros = {
      ...filtros,
      ...nuevosFiltros,
      clase_id: categoriaId, // Mantener siempre el filtro de categoría
      page: 1 // Reset page cuando se aplican filtros
    };
    cargarDatosCategoria();
  }

  function cambiarPagina(nuevaPagina: number) {
    filtros = { ...filtros, page: nuevaPagina };
    cargarDatosCategoria();
  }

  function cambiarOrden(event: Event) {
    const target = event.target as HTMLSelectElement;
    const [orden, direccion] = target.value.split('|');

    ordenActual = orden;
    direccionActual = direccion;

    aplicarFiltros({ orden, direccion });
  }

  function cambiarProductosPorPagina(event: Event) {
    const target = event.target as HTMLSelectElement;
    const nuevaLimit = parseInt(target.value);
    filtros = { ...filtros, limit: nuevaLimit, page: 1 };
    productosPorPagina = nuevaLimit;
    cargarDatosCategoria();
  }

  function toggleVista() {
    vistaGrid = !vistaGrid;
  }

  onMount(() => {
    cargarDatosCategoria();
  });

  // Generar rango de productos mostrados
  $: rangoInicio = totalProductos > 0 ? (paginaActual - 1) * productosPorPagina + 1 : 0;
  $: rangoFin = Math.min(paginaActual * productosPorPagina, totalProductos);
</script>

<div class="space-y-6">
  <!-- Header de productos -->
  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6 p-4 bg-surface-50 rounded-lg">
    <div class="flex items-center space-x-4 mb-3 sm:mb-0">
      {#if loading}
        <div class="h-4 bg-surface-200 rounded w-48 animate-pulse"></div>
      {:else}
        <span class="text-sm text-surface-700">
          Mostrando <span class="font-medium">{rangoInicio}</span>-<span class="font-medium">{rangoFin}</span> de <span class="font-medium">{totalProductos.toLocaleString()}</span> productos
        </span>
        {#if categoria}
          <Badge variant="outline" size="sm">{categoria.nombre}</Badge>
        {/if}
      {/if}
    </div>

    <div class="flex items-center space-x-3">
      <!-- Filtros móviles -->
      <div class="lg:hidden">
        <Button variant="outline" size="sm">
          🔧 Filtros
        </Button>
      </div>

      <!-- Ordenamiento -->
      <select
        class="px-3 py-2 border border-surface-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 text-sm"
        on:change={cambiarOrden}
        value={`${ordenActual}|${direccionActual}`}
      >
        <option value="nombre|asc">Nombre A-Z</option>
        <option value="nombre|desc">Nombre Z-A</option>
        <option value="precio|asc">Precio: menor a mayor</option>
        <option value="precio|desc">Precio: mayor a menor</option>
        <option value="fecha|desc">Más nuevos</option>
        <option value="fecha|asc">Más antiguos</option>
      </select>

      <!-- Vista en grid/lista -->
      <div class="flex border border-surface-300 rounded-lg overflow-hidden">
        <button
          class="px-3 py-2 text-sm transition-colors {vistaGrid ? 'bg-primary-600 text-white' : 'bg-white text-surface-700 hover:bg-surface-50'}"
          on:click={toggleVista}
        >
          <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
            <path d="M5 3a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2V5a2 2 0 00-2-2H5zM5 11a2 2 0 00-2 2v2a2 2 0 002 2h2a2 2 0 002-2v-2a2 2 0 00-2-2H5zM11 5a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V5zM11 13a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
          </svg>
        </button>
        <button
          class="px-3 py-2 text-sm transition-colors {!vistaGrid ? 'bg-primary-600 text-white' : 'bg-white text-surface-700 hover:bg-surface-50'}"
          on:click={toggleVista}
        >
          <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M3 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clip-rule="evenodd" />
          </svg>
        </button>
      </div>

      <!-- Productos por página -->
      <select
        class="px-3 py-2 border border-surface-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        value={productosPorPagina}
        on:change={cambiarProductosPorPagina}
      >
        <option value="24">24 por página</option>
        <option value="48">48 por página</option>
        <option value="96">96 por página</option>
      </select>
    </div>
  </div>

  <!-- Contenido -->
  {#if loading}
    <!-- Estado de carga -->
    <div class="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 lg:gap-6">
      {#each Array(productosPorPagina) as _}
        <div class="bg-white rounded-lg border border-surface-200 p-4 animate-pulse">
          <div class="aspect-square bg-surface-200 rounded-lg mb-4"></div>
          <div class="space-y-2">
            <div class="h-4 bg-surface-200 rounded"></div>
            <div class="h-4 bg-surface-200 rounded w-3/4"></div>
            <div class="h-6 bg-surface-200 rounded w-1/2"></div>
          </div>
        </div>
      {/each}
    </div>

  {:else if error}
    <!-- Estado de error -->
    <div class="bg-red-50 border border-red-200 rounded-lg p-8 text-center">
      <div class="text-red-500 text-4xl mb-4">⚠️</div>
      <h3 class="text-red-800 font-medium mb-2">Error al cargar productos</h3>
      <p class="text-red-600 text-sm mb-4">{error}</p>
      <button
        on:click={cargarDatosCategoria}
        class="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
      >
        Intentar de nuevo
      </button>
    </div>

  {:else if productos.length === 0}
    <!-- Estado vacío -->
    <div class="bg-surface-50 border border-surface-200 rounded-lg p-12 text-center">
      <div class="text-surface-400 text-5xl mb-4">📦</div>
      <h3 class="text-surface-900 font-medium mb-2">No hay productos disponibles</h3>
      <p class="text-surface-600 text-sm mb-4">
        {#if categoria}
          No encontramos productos en la categoría "{categoria.nombre}".
        {:else}
          No encontramos productos en esta categoría.
        {/if}
      </p>
      <Button variant="outline" href="/productos">
        Ver todos los productos
      </Button>
    </div>

  {:else}
    <!-- Grid de productos -->
    <div class="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 lg:gap-6 mb-8">
      {#each productos as producto}
        <ProductCard
          id={producto.id.toString()}
          name={producto.nombre}
          description={producto.descripcion || ''}
          price={Math.round(parseFloat(producto.precio_unitario) * 100)}
          originalPrice={null}
          image={producto.imagenes?.[0]?.url || '/placeholder-product.svg'}
          rating={4.5}
          reviewCount={0}
          inStock={producto.en_stock}
          stockCount={parseInt(producto.stock_disponible?.toString() || '0')}
          isNew={false}
          isFeatured={false}
          slug={`producto-${producto.id}`}
          brand={producto.marca || ''}
          category={producto.clase_id?.toString() || ''}
          size="md"
          showQuickView={true}
          showWishlist={true}
        />
      {/each}
    </div>

    <!-- Paginación -->
    {#if totalPaginas > 1}
      <div class="flex justify-center">
        <Pagination
          currentPage={paginaActual}
          totalPages={totalPaginas}
          totalItems={totalProductos}
          itemsPerPage={productosPorPagina}
          on:page-change={(e) => cambiarPagina(e.detail.page)}
        />
      </div>
    {/if}
  {/if}
</div>