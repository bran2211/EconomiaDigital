<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo, type FiltrosCatalogo } from '../../lib/api/catalog';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';
  import Badge from '../ui/Badge.svelte';
  import Button from '../ui/Button.svelte';
  import Pagination from '../ui/Pagination.svelte';
  import SearchResults from './SearchResults.svelte';
  import SkeletonCard from '../ui/SkeletonCard.svelte';

  export let filtrosIniciales: FiltrosCatalogo = {};
  export let titulo = 'Nuestros Productos';
  export let subtitulo = '';

  let productos: ProductoCatalogo[] = [];
  let loading = true;
  let error: string | null = null;
  let totalProductos = 0;
  let paginaActual = 1;
  let productosPorPagina = 24;
  let totalPaginas = 0;
  let hasNext = false;
  let hasPrev = false;

  // Estado de búsqueda
  let terminoBusqueda = '';
  let busquedaActiva = false;
  let mostrarResultadosBusqueda = false;

  // Filtros activos
  let filtros: FiltrosCatalogo = {
    page: 1,
    limit: productosPorPagina,
    solo_disponibles: false,
    orden: 'fecha',
    direccion: 'desc',
    ...filtrosIniciales
  };

  // Estado de vista y filtros
  let vistaGrid = true;
  let productosPerPage = 24;
  let mostrarFiltros = false;

  // Detectar parámetros de URL para búsqueda
  let urlParams: URLSearchParams;
  if (typeof window !== 'undefined') {
    urlParams = new URLSearchParams(window.location.search);
    const searchParam = urlParams.get('search');
    if (searchParam) {
      terminoBusqueda = searchParam;
      busquedaActiva = true;
      filtros.search = searchParam;
    }
  }

  async function cargarProductos() {
    try {
      loading = true;
      error = null;

      const response = await catalogAPI.getProductos(filtros);

      productos = response.productos;
      totalProductos = response.total;
      paginaActual = response.page;
      productosPorPagina = response.limit;
      totalPaginas = response.total_pages || Math.ceil(response.total / response.limit);
      hasNext = response.has_next;
      hasPrev = response.has_prev;

      // Actualizar subtítulo con el conteo
      if (!subtitulo) {
        subtitulo = `Descubre ${totalProductos.toLocaleString()} productos con la mejor calidad y precios en Guatemala`;
      }

    } catch (err) {
      console.error('Error al cargar productos:', err);
      error = err instanceof Error ? err.message : 'Error al cargar productos';
    } finally {
      loading = false;
    }
  }

  function aplicarFiltro(nuevosFiltros: Partial<FiltrosCatalogo>) {
    filtros = {
      ...filtros,
      ...nuevosFiltros,
      page: 1 // Reset page cuando se aplican filtros
    };
    cargarProductos();
  }

  function cambiarPagina(nuevaPagina: number) {
    filtros = { ...filtros, page: nuevaPagina };
    cargarProductos();
  }

  function cambiarOrden(orden: string, direccion: string) {
    aplicarFiltro({ orden, direccion });
  }

  function cambiarProductosPorPagina(nuevaLimit: number) {
    filtros = { ...filtros, limit: nuevaLimit, page: 1 };
    productosPorPagina = nuevaLimit;
    cargarProductos();
  }

  function toggleVista() {
    vistaGrid = !vistaGrid;
  }

  function toggleFiltros() {
    mostrarFiltros = !mostrarFiltros;
  }

  // Funciones de búsqueda
  function realizarBusqueda() {
    if (terminoBusqueda.trim().length >= 2) {
      busquedaActiva = true;
      aplicarFiltro({ search: terminoBusqueda.trim() });

      // Actualizar URL sin recargar la página
      if (typeof window !== 'undefined') {
        const newUrl = new URL(window.location.href);
        newUrl.searchParams.set('search', terminoBusqueda.trim());
        window.history.pushState({}, '', newUrl.toString());
      }
    } else {
      limpiarBusqueda();
    }
  }

  function limpiarBusqueda() {
    terminoBusqueda = '';
    busquedaActiva = false;
    mostrarResultadosBusqueda = false;

    // Remover search de filtros
    const { search, ...nuevosFiltros } = filtros;
    filtros = nuevosFiltros;
    cargarProductos();

    // Actualizar URL
    if (typeof window !== 'undefined') {
      const newUrl = new URL(window.location.href);
      newUrl.searchParams.delete('search');
      window.history.pushState({}, '', newUrl.toString());
    }
  }

  function manejarInputBusqueda(event: Event) {
    const target = event.target as HTMLInputElement;
    terminoBusqueda = target.value;

    // Mostrar resultados de búsqueda en tiempo real si hay 2+ caracteres
    if (terminoBusqueda.trim().length >= 2) {
      mostrarResultadosBusqueda = true;
    } else {
      mostrarResultadosBusqueda = false;
    }
  }

  function manejarEnterBusqueda(event: KeyboardEvent) {
    if (event.key === 'Enter') {
      realizarBusqueda();
      mostrarResultadosBusqueda = false;
    }
  }

  // Función para limpiar todos los filtros
  function limpiarFiltros() {
    filtros = {
      page: 1,
      limit: productosPorPagina,
      solo_disponibles: false,
      orden: 'fecha',
      direccion: 'desc'
    };
    cargarProductos();
  }

  onMount(() => {
    cargarProductos();
  });

  // Generar rango de productos mostrados
  $: rangoInicio = totalProductos > 0 ? (paginaActual - 1) * productosPorPagina + 1 : 0;
  $: rangoFin = Math.min(paginaActual * productosPorPagina, totalProductos);
</script>

<div class="space-y-6">
  <!-- Header -->
  <div class="mb-8">
    <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between mb-6">
      <div>
        <h1 class="text-3xl font-bold text-surface-900 mb-2">
          {titulo}
        </h1>
        <p class="text-surface-600">
          {subtitulo}
        </p>
      </div>

      <!-- Vista y ordenamiento móvil -->
      <div class="flex items-center space-x-3 mt-4 lg:mt-0">
        <Badge variant="primary" size="sm">{totalProductos.toLocaleString()} productos</Badge>
        <Button variant="outline" size="sm" on:click={toggleFiltros}>
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16" />
          </svg>
          Filtros
        </Button>
      </div>
    </div>

    <!-- Barra de búsqueda -->
    <div class="relative mb-6">
      <div class="relative">
        <input
          type="text"
          placeholder="Buscar productos por nombre, código o descripción..."
          class="w-full pl-12 pr-12 py-3 border border-surface-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          bind:value={terminoBusqueda}
          on:input={manejarInputBusqueda}
          on:keydown={manejarEnterBusqueda}
        />

        <!-- Ícono de búsqueda -->
        <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <svg class="h-5 w-5 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <!-- Botones de acción -->
        <div class="absolute inset-y-0 right-0 flex items-center pr-3 space-x-2">
          {#if terminoBusqueda.length > 0}
            <button
              type="button"
              on:click={limpiarBusqueda}
              class="text-surface-400 hover:text-surface-600 transition-colors"
              title="Limpiar búsqueda"
            >
              <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          {/if}
          {#if terminoBusqueda.length >= 2}
            <Button size="sm" on:click={realizarBusqueda}>
              Buscar
            </Button>
          {/if}
        </div>
      </div>

      <!-- Resultados de búsqueda desplegable -->
      {#if mostrarResultadosBusqueda && terminoBusqueda.length >= 2}
        <div class="absolute z-50 w-full mt-1 bg-white border border-surface-200 rounded-lg shadow-lg max-h-96 overflow-y-auto">
          <SearchResults
            searchTerm={terminoBusqueda}
            maxResults={8}
            showAddToCart={false}
          />
        </div>
      {/if}
    </div>

    <!-- Indicador de búsqueda activa -->
    {#if busquedaActiva}
      <div class="flex items-center justify-between bg-primary-50 border border-primary-200 rounded-lg p-4 mb-4">
        <div class="flex items-center">
          <svg class="w-5 h-5 text-primary-600 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <span class="text-primary-800 font-medium">
            Búsqueda activa: "{filtros.search}"
          </span>
        </div>
        <Button variant="outline" size="sm" on:click={limpiarBusqueda}>
          Limpiar filtros
        </Button>
      </div>
    {/if}


    <!-- Panel de filtros avanzados -->
    {#if mostrarFiltros}
      <div class="bg-white border border-surface-200 rounded-lg p-6 mb-6 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-semibold text-surface-900">Filtros avanzados</h3>
          <button
            type="button"
            on:click={toggleFiltros}
            class="text-surface-400 hover:text-surface-600 transition-colors"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
          <!-- Filtro por categoría -->
          <div>
            <label class="block text-sm font-medium text-surface-700 mb-2">Categoría</label>
            <select
              class="w-full border border-surface-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
              value={filtros.clase_id || ''}
              on:change={(e) => {
                const value = e.target.value;
                aplicarFiltro({ clase_id: value ? parseInt(value) : undefined });
              }}
            >
              <option value="">Todas las categorías</option>
              <option value="100001">Refrigeradores</option>
              <option value="300002">Computadoras</option>
              <option value="100003">Lavadoras</option>
              <option value="300003">Celulares</option>
            </select>
          </div>

          <!-- Filtro por rango de precio -->
          <div>
            <label class="block text-sm font-medium text-surface-700 mb-2">Precio mínimo</label>
            <input
              type="number"
              placeholder="Q 0"
              class="w-full border border-surface-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
              value={filtros.precio_min || ''}
              on:input={(e) => {
                const value = e.target.value;
                aplicarFiltro({ precio_min: value ? parseFloat(value) : undefined });
              }}
            />
          </div>

          <div>
            <label class="block text-sm font-medium text-surface-700 mb-2">Precio máximo</label>
            <input
              type="number"
              placeholder="Q 99999"
              class="w-full border border-surface-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
              value={filtros.precio_max || ''}
              on:input={(e) => {
                const value = e.target.value;
                aplicarFiltro({ precio_max: value ? parseFloat(value) : undefined });
              }}
            />
          </div>
        </div>

        <!-- Filtros adicionales -->
        <div class="mt-4 pt-4 border-t border-surface-200">
          <div class="flex items-center space-x-4">
            <label class="flex items-center">
              <input
                type="checkbox"
                class="w-4 h-4 text-primary-600 border-surface-300 rounded focus:ring-primary-500"
                checked={filtros.solo_disponibles}
                on:change={(e) => aplicarFiltro({ solo_disponibles: e.target.checked })}
              />
              <span class="ml-2 text-sm text-surface-700">Solo productos disponibles</span>
            </label>

            <!-- Ordenamiento -->
            <div class="flex items-center space-x-2">
              <label class="text-sm text-surface-700">Ordenar por:</label>
              <select
                class="border border-surface-300 rounded-md px-3 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                value={`${filtros.orden}-${filtros.direccion}`}
                on:change={(e) => {
                  const [orden, direccion] = e.target.value.split('-');
                  cambiarOrden(orden, direccion);
                }}
              >
                <option value="nombre-asc">Nombre A-Z</option>
                <option value="nombre-desc">Nombre Z-A</option>
                <option value="precio-asc">Precio menor a mayor</option>
                <option value="precio-desc">Precio mayor a menor</option>
                <option value="fecha-desc">Más recientes</option>
                <option value="fecha-asc">Más antiguos</option>
              </select>
            </div>
          </div>
        </div>

        <!-- Botones de acción -->
        <div class="mt-6 flex justify-between">
          <Button
            variant="outline"
            size="sm"
            on:click={() => aplicarFiltroRapido('todos')}
          >
            Limpiar filtros
          </Button>
          <Button
            variant="primary"
            size="sm"
            on:click={toggleFiltros}
          >
            Aplicar filtros
          </Button>
        </div>
      </div>
    {/if}
  </div>

  <!-- Contenido -->
  {#if loading}
    <!-- Estado de carga -->
    <div class="space-y-6">
      <!-- Header de resultados skeleton -->
      <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between p-4 bg-surface-50 rounded-lg">
        <div class="h-4 bg-surface-200 rounded w-64 animate-pulse"></div>
        <div class="flex items-center space-x-3 mt-3 sm:mt-0">
          <div class="h-8 bg-surface-200 rounded w-20 animate-pulse"></div>
          <div class="h-8 bg-surface-200 rounded w-32 animate-pulse"></div>
        </div>
      </div>

      <!-- Grid de productos skeleton -->
      <div class="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 lg:gap-6">
        {#each Array(productosPorPagina) as _}
          <SkeletonCard variant="product" size="md" />
        {/each}
      </div>
    </div>

  {:else if error}
    <!-- Estado de error mejorado -->
    <div class="bg-red-50 border border-red-200 rounded-lg p-8 text-center">
      <div class="text-red-500 text-5xl mb-4">😔</div>
      <h3 class="text-red-800 font-bold text-lg mb-2">¡Ops! Algo salió mal</h3>
      <p class="text-red-700 mb-2">No pudimos cargar los productos en este momento</p>
      <p class="text-red-600 text-sm mb-6">{error}</p>

      <div class="flex flex-col sm:flex-row gap-3 justify-center">
        <Button variant="primary" on:click={cargarProductos}>
          🔄 Intentar nuevamente
        </Button>
        <Button variant="outline" on:click={() => window.location.reload()}>
          🔃 Recargar página
        </Button>
      </div>

      <!-- Información de ayuda -->
      <div class="mt-6 p-4 bg-white rounded-lg border border-red-200">
        <p class="text-sm text-red-600 mb-2 font-medium">Posibles soluciones:</p>
        <ul class="text-xs text-red-500 space-y-1">
          <li>• Verificar tu conexión a internet</li>
          <li>• Intentar recargar la página</li>
          <li>• Contactar soporte si el problema persiste</li>
        </ul>
      </div>
    </div>

  {:else if productos.length === 0}
    <!-- Estado vacío mejorado -->
    <div class="bg-gradient-to-br from-surface-50 to-primary-50 border border-surface-200 rounded-xl p-12 text-center">
      <div class="text-surface-400 text-6xl mb-6">🔍</div>
      <h3 class="text-surface-900 font-bold text-xl mb-3">
        {busquedaActiva ? '¡No encontramos coincidencias!' : 'No hay productos disponibles'}
      </h3>
      <p class="text-surface-600 mb-6 max-w-md mx-auto">
        {#if busquedaActiva}
          No encontramos productos que coincidan con tu búsqueda "{filtros.search}".
          Prueba con otros términos o revisa nuestro catálogo completo.
        {:else}
          Aún no hay productos en esta categoría. Vuelve pronto para ver las novedades.
        {/if}
      </p>

      <div class="flex flex-col sm:flex-row gap-3 justify-center">
        {#if busquedaActiva}
          <Button variant="primary" on:click={limpiarBusqueda}>
            🏠 Ver todos los productos
          </Button>
          <Button variant="outline" on:click={() => terminoBusqueda = ''}>
            ✏️ Nueva búsqueda
          </Button>
        {:else}
          <Button variant="primary" on:click={() => aplicarFiltroRapido('todos')}>
            🔄 Recargar productos
          </Button>
        {/if}
      </div>

      <!-- Sugerencias de búsqueda populares -->
      {#if busquedaActiva}
        <div class="mt-8 p-4 bg-white rounded-lg border border-surface-200">
          <p class="text-sm text-surface-700 mb-3 font-medium">Búsquedas populares:</p>
          <div class="flex flex-wrap gap-2 justify-center">
            {#each ['laptops', 'auriculares', 'smartphones', 'tablets'] as suggestion}
              <button
                class="px-3 py-1 text-xs bg-primary-100 text-primary-700 rounded-full hover:bg-primary-200 transition-colors"
                on:click={() => {
                  terminoBusqueda = suggestion;
                  realizarBusqueda();
                }}
              >
                {suggestion}
              </button>
            {/each}
          </div>
        </div>
      {/if}
    </div>

  {:else}
    <!-- Header de resultados -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6 p-4 bg-surface-50 rounded-lg">
      <div class="flex items-center space-x-4 mb-3 sm:mb-0">
        <span class="text-sm text-surface-700">
          Mostrando <span class="font-medium">{rangoInicio}</span>-<span class="font-medium">{rangoFin}</span> de <span class="font-medium">{totalProductos.toLocaleString()}</span> productos
        </span>
      </div>

      <div class="flex items-center space-x-3">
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

        <!-- Selector de elementos por página -->
        <select
          class="border border-surface-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
          value={productosPorPagina}
          on:change={(e) => cambiarProductosPorPagina(parseInt(e.target.value))}
        >
          <option value="24">24 por página</option>
          <option value="48">48 por página</option>
          <option value="96">96 por página</option>
        </select>
      </div>
    </div>

    <!-- Grid/Lista de productos -->
    {#if vistaGrid}
      <!-- Vista en cuadros/grid -->
      <div class="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 lg:gap-6 mb-8">
        {#each productos as producto}
          <ProductCard
            id={producto.id.toString()}
            name={producto.nombre}
            description={producto.descripcion || ''}
            price={Math.round(parseFloat(producto.precio_unitario) * 100)}
            originalPrice={null}
            image=""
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
            size="md"
            showQuickView={true}
            showWishlist={true}
          />
        {/each}
      </div>
    {:else}
      <!-- Vista en lista -->
      <div class="space-y-4 mb-8">
        {#each productos as producto}
          <div class="bg-white border border-surface-200 rounded-lg p-4 flex flex-col sm:flex-row gap-4 hover:shadow-md transition-shadow">
            <!-- Imagen -->
            <div class="flex-shrink-0">
              <div class="w-full sm:w-24 h-24 bg-surface-100 rounded-lg overflow-hidden">
                {#if producto.imagenes && producto.imagenes.length > 0}
                  <img
                    src={producto.imagenes[0].url}
                    alt={producto.nombre}
                    class="w-full h-full object-cover"
                    loading="lazy"
                  />
                {:else}
                  <div class="w-full h-full flex items-center justify-center text-surface-400">
                    <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                    </svg>
                  </div>
                {/if}
              </div>
            </div>

            <!-- Información del producto -->
            <div class="flex-1 min-w-0">
              <div class="flex flex-col sm:flex-row justify-between">
                <div class="flex-1">
                  <h3 class="text-lg font-semibold text-surface-900 mb-1">
                    {producto.nombre}
                  </h3>
                  <p class="text-sm text-surface-600 mb-2">
                    Código: {producto.codigo}
                  </p>
                  {#if producto.descripcion}
                    <p class="text-sm text-surface-600 mb-2 line-clamp-2">
                      {producto.descripcion}
                    </p>
                  {/if}
                  <div class="flex items-center space-x-4 text-sm text-surface-500">
                    <span class="flex items-center">
                      <svg class="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                      </svg>
                      Stock: {producto.stock_disponible || producto.saldo || '0'}
                    </span>
                    {#if producto.marca}
                      <span>{producto.marca}</span>
                    {/if}
                  </div>
                </div>

                <!-- Precio y acciones -->
                <div class="flex flex-col items-start sm:items-end justify-between mt-3 sm:mt-0">
                  <div class="text-right">
                    <div class="text-2xl font-bold text-primary-600 mb-2">
                      Q{parseFloat(producto.precio_unitario).toLocaleString('es-GT', { minimumFractionDigits: 2 })}
                    </div>
                    <div class="flex items-center gap-2">
                      {#if producto.en_stock}
                        <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                          ✓ Disponible
                        </span>
                      {:else}
                        <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                          ✗ Sin stock
                        </span>
                      {/if}
                    </div>
                  </div>

                  <!-- Botones de acción -->
                  <div class="flex gap-2 mt-3">
                    <button class="px-4 py-2 bg-primary-600 text-white text-sm rounded-lg hover:bg-primary-700 transition-colors">
                      Ver detalles
                    </button>
                    {#if producto.en_stock}
                      <button class="px-3 py-2 border border-primary-600 text-primary-600 text-sm rounded-lg hover:bg-primary-50 transition-colors">
                        + Carrito
                      </button>
                    {/if}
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