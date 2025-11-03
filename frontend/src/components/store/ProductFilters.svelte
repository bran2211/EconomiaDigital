<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import Card from '../ui/Card.svelte';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';

  export let categories: Array<{id: string, name: string, count: number}> = [];
  export let brands: Array<{id: string, name: string, count: number}> = [];
  export let priceRanges: Array<{id: string, label: string, min: number, max: number, count: number}> = [];
  export let features: Array<{id: string, name: string, count: number}> = [];

  export let selectedCategory: string = '';
  export let selectedBrands: string[] = [];
  export let selectedPriceRange: string = '';
  export let selectedFeatures: string[] = [];
  export let minPrice: number = 0;
  export let maxPrice: number = 0;
  export let sortBy: string = 'relevance';
  export let showOnSale: boolean = false;
  export let showInStock: boolean = false;
  export let showNew: boolean = false;

  const dispatch = createEventDispatcher<{
    filtersChange: {
      category: string;
      brands: string[];
      priceRange: string;
      features: string[];
      minPrice: number;
      maxPrice: number;
      sortBy: string;
      showOnSale: boolean;
      showInStock: boolean;
      showNew: boolean;
    };
    clearFilters: {};
  }>();

  const sortOptions = [
    { value: 'relevance', label: 'Más relevantes' },
    { value: 'price-asc', label: 'Precio: menor a mayor' },
    { value: 'price-desc', label: 'Precio: mayor a menor' },
    { value: 'name-asc', label: 'Nombre: A a Z' },
    { value: 'name-desc', label: 'Nombre: Z a A' },
    { value: 'rating', label: 'Mejor valorados' },
    { value: 'newest', label: 'Más nuevos' },
    { value: 'bestsellers', label: 'Más vendidos' }
  ];

  // Contar filtros activos
  $: activeFiltersCount = [
    selectedCategory ? 1 : 0,
    selectedBrands.length,
    selectedPriceRange ? 1 : 0,
    selectedFeatures.length,
    (minPrice > 0 || maxPrice > 0) ? 1 : 0,
    showOnSale ? 1 : 0,
    showInStock ? 1 : 0,
    showNew ? 1 : 0
  ].reduce((a, b) => a + b, 0);

  function emitFiltersChange() {
    dispatch('filtersChange', {
      category: selectedCategory,
      brands: selectedBrands,
      priceRange: selectedPriceRange,
      features: selectedFeatures,
      minPrice,
      maxPrice,
      sortBy,
      showOnSale,
      showInStock,
      showNew
    });
  }

  function clearAllFilters() {
    selectedCategory = '';
    selectedBrands = [];
    selectedPriceRange = '';
    selectedFeatures = [];
    minPrice = 0;
    maxPrice = 0;
    showOnSale = false;
    showInStock = false;
    showNew = false;
    dispatch('clearFilters');
    emitFiltersChange();
  }

  function toggleBrand(brandId: string) {
    if (selectedBrands.includes(brandId)) {
      selectedBrands = selectedBrands.filter(id => id !== brandId);
    } else {
      selectedBrands = [...selectedBrands, brandId];
    }
    emitFiltersChange();
  }

  function toggleFeature(featureId: string) {
    if (selectedFeatures.includes(featureId)) {
      selectedFeatures = selectedFeatures.filter(id => id !== featureId);
    } else {
      selectedFeatures = [...selectedFeatures, featureId];
    }
    emitFiltersChange();
  }
</script>

<div class="space-y-6">
  <!-- Header con filtros activos -->
  <div class="flex items-center justify-between">
    <div class="flex items-center space-x-3">
      <h2 class="text-lg font-semibold text-surface-900">Filtros</h2>
      {#if activeFiltersCount > 0}
        <Badge variant="primary" size="sm">{activeFiltersCount}</Badge>
      {/if}
    </div>

    {#if activeFiltersCount > 0}
      <Button variant="ghost" size="sm" on:click={clearAllFilters}>
        Limpiar todo
      </Button>
    {/if}
  </div>

  <!-- Filtros rápidos -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Filtros rápidos</h3>
    <div class="space-y-2">
      <label class="flex items-center">
        <input
          type="checkbox"
          bind:checked={showOnSale}
          on:change={emitFiltersChange}
          class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="ml-2 text-sm text-surface-700">En oferta</span>
      </label>

      <label class="flex items-center">
        <input
          type="checkbox"
          bind:checked={showInStock}
          on:change={emitFiltersChange}
          class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="ml-2 text-sm text-surface-700">En stock</span>
      </label>

      <label class="flex items-center">
        <input
          type="checkbox"
          bind:checked={showNew}
          on:change={emitFiltersChange}
          class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
        />
        <span class="ml-2 text-sm text-surface-700">Productos nuevos</span>
      </label>
    </div>
  </Card>

  <!-- Ordenar por -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Ordenar por</h3>
    <select
      bind:value={sortBy}
      on:change={emitFiltersChange}
      class="w-full border border-surface-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
    >
      {#each sortOptions as option}
        <option value={option.value}>{option.label}</option>
      {/each}
    </select>
  </Card>

  <!-- Categorías -->
  {#if categories.length > 0}
    <Card padding="sm">
      <h3 class="font-medium text-surface-900 mb-3">Categorías</h3>
      <div class="space-y-2">
        <label class="flex items-center justify-between">
          <div class="flex items-center">
            <input
              type="radio"
              bind:group={selectedCategory}
              value=""
              on:change={emitFiltersChange}
              class="text-primary-600 focus:ring-primary-500"
            />
            <span class="ml-2 text-sm text-surface-700">Todas</span>
          </div>
        </label>

        {#each categories as category}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="radio"
                bind:group={selectedCategory}
                value={category.id}
                on:change={emitFiltersChange}
                class="text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{category.name}</span>
            </div>
            <span class="text-xs text-surface-500">({category.count})</span>
          </label>
        {/each}
      </div>
    </Card>
  {/if}

  <!-- Marcas -->
  {#if brands.length > 0}
    <Card padding="sm">
      <h3 class="font-medium text-surface-900 mb-3">Marcas</h3>
      <div class="space-y-2 max-h-48 overflow-y-auto">
        {#each brands as brand}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="checkbox"
                checked={selectedBrands.includes(brand.id)}
                on:change={() => toggleBrand(brand.id)}
                class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{brand.name}</span>
            </div>
            <span class="text-xs text-surface-500">({brand.count})</span>
          </label>
        {/each}
      </div>
    </Card>
  {/if}

  <!-- Rango de precio -->
  <Card padding="sm">
    <h3 class="font-medium text-surface-900 mb-3">Precio</h3>

    <!-- Rangos predefinidos -->
    {#if priceRanges.length > 0}
      <div class="space-y-2 mb-4">
        <label class="flex items-center justify-between">
          <div class="flex items-center">
            <input
              type="radio"
              bind:group={selectedPriceRange}
              value=""
              on:change={emitFiltersChange}
              class="text-primary-600 focus:ring-primary-500"
            />
            <span class="ml-2 text-sm text-surface-700">Cualquier precio</span>
          </div>
        </label>

        {#each priceRanges as range}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="radio"
                bind:group={selectedPriceRange}
                value={range.id}
                on:change={emitFiltersChange}
                class="text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{range.label}</span>
            </div>
            <span class="text-xs text-surface-500">({range.count})</span>
          </label>
        {/each}
      </div>
    {/if}

    <!-- Precio personalizado -->
    <div class="border-t border-surface-200 pt-3">
      <p class="text-xs text-surface-600 mb-2">Precio personalizado (Q)</p>
      <div class="flex space-x-2">
        <input
          type="number"
          placeholder="Mín"
          bind:value={minPrice}
          on:change={emitFiltersChange}
          class="flex-1 border border-surface-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
        <span class="text-surface-400 self-center">-</span>
        <input
          type="number"
          placeholder="Máx"
          bind:value={maxPrice}
          on:change={emitFiltersChange}
          class="flex-1 border border-surface-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
      </div>
    </div>
  </Card>

  <!-- Características -->
  {#if features.length > 0}
    <Card padding="sm">
      <h3 class="font-medium text-surface-900 mb-3">Características</h3>
      <div class="space-y-2 max-h-48 overflow-y-auto">
        {#each features as feature}
          <label class="flex items-center justify-between">
            <div class="flex items-center">
              <input
                type="checkbox"
                checked={selectedFeatures.includes(feature.id)}
                on:change={() => toggleFeature(feature.id)}
                class="rounded border-surface-300 text-primary-600 focus:ring-primary-500"
              />
              <span class="ml-2 text-sm text-surface-700">{feature.name}</span>
            </div>
            <span class="text-xs text-surface-500">({feature.count})</span>
          </label>
        {/each}
      </div>
    </Card>
  {/if}
</div>

<!-- Usage Example:
<ProductFilters
  categories={[
    { id: 'electronics', name: 'Electrónicos', count: 245 },
    { id: 'home', name: 'Hogar', count: 89 }
  ]}
  brands={[
    { id: 'apple', name: 'Apple', count: 56 },
    { id: 'samsung', name: 'Samsung', count: 78 }
  ]}
  priceRanges={[
    { id: 'under-500', label: 'Menos de Q500', min: 0, max: 500, count: 34 },
    { id: '500-1000', label: 'Q500 - Q1,000', min: 500, max: 1000, count: 67 }
  ]}
  on:filtersChange={(e) => handleFiltersChange(e.detail)}
  on:clearFilters={handleClearFilters}
/>
-->