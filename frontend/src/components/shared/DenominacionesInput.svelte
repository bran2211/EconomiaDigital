<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let value: Record<string, number> = {};
  export let label: string = 'Conteo de denominaciones';
  export let disabled: boolean = false;
  export let error: string = '';
  export let id: string = '';

  const dispatch = createEventDispatcher<{ change: { denominaciones: Record<string, number>; total: string } }>();

  // GTQ denominations as specified by the user
  const denominaciones = [
    { value: '200', label: 'Q 200', type: 'billete' },
    { value: '100', label: 'Q 100', type: 'billete' },
    { value: '50', label: 'Q 50', type: 'billete' },
    { value: '20', label: 'Q 20', type: 'billete' },
    { value: '10', label: 'Q 10', type: 'billete' },
    { value: '5', label: 'Q 5', type: 'billete' },
    { value: '1', label: 'Q 1', type: 'moneda' },
    { value: '0.50', label:'Q 0.50', type: 'moneda' },
    { value: '0.25', label: 'Q 0.25', type: 'moneda' }
  ];

  // Initialize values if empty
  $: if (Object.keys(value).length === 0) {
    value = denominaciones.reduce((acc, denom) => {
      acc[denom.value] = 0;
      return acc;
    }, {} as Record<string, number>);
  }

  // Calculate total
  $: total = Object.entries(value).reduce((sum, [denomination, quantity]) => {
    return sum + (parseFloat(denomination) * (quantity || 0));
  }, 0);

  $: formattedTotal = total.toFixed(2);

  function handleQuantityChange(denomination: string, event: Event) {
    const target = event.target as HTMLInputElement;
    const quantity = parseInt(target.value) || 0;
    
    value = {
      ...value,
      [denomination]: quantity
    };

    dispatch('change', { 
      denominaciones: value, 
      total: formattedTotal 
    });
  }

  function clearAll() {
    value = denominaciones.reduce((acc, denom) => {
      acc[denom.value] = 0;
      return acc;
    }, {} as Record<string, number>);

    dispatch('change', { 
      denominaciones: value, 
      total: '0.00' 
    });
  }

  function handleKeydown(event: KeyboardEvent) {
    // Allow: backspace, delete, tab, escape, enter, and numbers
    if ([46, 8, 9, 27, 13].indexOf(event.keyCode) !== -1 ||
        // Allow: Ctrl+A, Ctrl+C, Ctrl+V, Ctrl+X
        (event.keyCode === 65 && event.ctrlKey === true) ||
        (event.keyCode === 67 && event.ctrlKey === true) ||
        (event.keyCode === 86 && event.ctrlKey === true) ||
        (event.keyCode === 88 && event.ctrlKey === true) ||
        // Allow: home, end, left, right
        (event.keyCode >= 35 && event.keyCode <= 39)) {
      return;
    }
    // Ensure that it is a number and stop the keypress if not
    if ((event.shiftKey || (event.keyCode < 48 || event.keyCode > 57)) && (event.keyCode < 96 || event.keyCode > 105)) {
      event.preventDefault();
    }
  }
</script>

<div class="mb-4">
  {#if label}
    <label for={id} class="block text-sm font-medium text-gray-700 mb-3">
      {label}
    </label>
  {/if}

  <div class="bg-gray-50 rounded-lg p-4 border {error ? 'border-red-300' : 'border-gray-200'}">
    <!-- Billetes Section -->
    <div class="mb-6">
      <h4 class="text-sm font-medium text-gray-700 mb-3 flex items-center">
        <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z"/>
        </svg>
        Billetes
      </h4>
      <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3">
        {#each denominaciones.filter(d => d.type === 'billete') as denominacion}
          <div class="flex flex-col">
            <label class="text-xs font-medium text-gray-600 mb-1">
              {denominacion.label}
            </label>
            <div class="flex items-center space-x-2">
              <input
                type="number"
                min="0"
                step="1"
                value={value[denominacion.value] || 0}
                {disabled}
                class="w-16 px-2 py-1 text-sm border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-center
                       {disabled ? 'bg-gray-100 text-gray-500 cursor-not-allowed' : ''}"
                on:input={(e) => handleQuantityChange(denominacion.value, e)}
                on:keydown={handleKeydown}
              />
              <span class="text-xs text-gray-500 min-w-16 text-right">
                Q {((value[denominacion.value] || 0) * parseFloat(denominacion.value)).toFixed(2)}
              </span>
            </div>
          </div>
        {/each}
      </div>
    </div>

    <!-- Monedas Section -->
    <div class="mb-6">
      <h4 class="text-sm font-medium text-gray-700 mb-3 flex items-center">
        <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1"/>
        </svg>
        Monedas
      </h4>
      <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-3 gap-3">
        {#each denominaciones.filter(d => d.type === 'moneda') as denominacion}
          <div class="flex flex-col">
            <label class="text-xs font-medium text-gray-600 mb-1">
              {denominacion.label}
            </label>
            <div class="flex items-center space-x-2">
              <input
                type="number"
                min="0"
                step="1"
                value={value[denominacion.value] || 0}
                {disabled}
                class="w-16 px-2 py-1 text-sm border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 text-center
                       {disabled ? 'bg-gray-100 text-gray-500 cursor-not-allowed' : ''}"
                on:input={(e) => handleQuantityChange(denominacion.value, e)}
                on:keydown={handleKeydown}
              />
              <span class="text-xs text-gray-500 min-w-16 text-right">
                Q {((value[denominacion.value] || 0) * parseFloat(denominacion.value)).toFixed(2)}
              </span>
            </div>
          </div>
        {/each}
      </div>
    </div>

    <!-- Total and Actions -->
    <div class="flex items-center justify-between pt-4 border-t border-gray-200">
      <button
        type="button"
        class="text-sm text-red-600 hover:text-red-800 focus:outline-none focus:underline disabled:opacity-50 disabled:cursor-not-allowed"
        {disabled}
        on:click={clearAll}
      >
        Limpiar todo
      </button>
      
      <div class="text-right">
        <div class="text-sm text-gray-600">Total contado:</div>
        <div class="text-lg font-bold text-green-600">
          Q {formattedTotal}
        </div>
      </div>
    </div>
  </div>

  {#if error}
    <p class="mt-1 text-sm text-red-600">{error}</p>
  {/if}
</div>