<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let startDate: string = '';
  export let endDate: string = '';
  export let label: string = 'Rango de fechas';
  export let required: boolean = false;
  export let disabled: boolean = false;
  export let error: string = '';
  export let id: string = '';
  export let maxDate: string = '';
  export let minDate: string = '';

  const dispatch = createEventDispatcher<{ 
    change: { startDate: string; endDate: string } 
  }>();

  let startDateError: string = '';
  let endDateError: string = '';

  // Get today's date in YYYY-MM-DD format
  function getTodayString(): string {
    return new Date().toISOString().split('T')[0];
  }

  // Set default maxDate to today if not provided
  $: if (!maxDate) {
    maxDate = getTodayString();
  }

  function validateDateRange() {
    startDateError = '';
    endDateError = '';

    if (startDate && endDate) {
      const start = new Date(startDate);
      const end = new Date(endDate);

      if (start > end) {
        startDateError = 'La fecha inicial no puede ser mayor a la final';
        endDateError = 'La fecha final no puede ser menor a la inicial';
        return false;
      }

      // Check if dates are within allowed range
      if (maxDate && (start > new Date(maxDate) || end > new Date(maxDate))) {
        const maxDateFormatted = new Date(maxDate).toLocaleDateString('es-GT');
        if (start > new Date(maxDate)) {
          startDateError = `La fecha no puede ser mayor a ${maxDateFormatted}`;
        }
        if (end > new Date(maxDate)) {
          endDateError = `La fecha no puede ser mayor a ${maxDateFormatted}`;
        }
        return false;
      }

      if (minDate && (start < new Date(minDate) || end < new Date(minDate))) {
        const minDateFormatted = new Date(minDate).toLocaleDateString('es-GT');
        if (start < new Date(minDate)) {
          startDateError = `La fecha no puede ser menor a ${minDateFormatted}`;
        }
        if (end < new Date(minDate)) {
          endDateError = `La fecha no puede ser menor a ${minDateFormatted}`;
        }
        return false;
      }
    }

    return true;
  }

  function handleStartDateChange() {
    if (validateDateRange()) {
      dispatch('change', { startDate, endDate });
    }
  }

  function handleEndDateChange() {
    if (validateDateRange()) {
      dispatch('change', { startDate, endDate });
    }
  }

  // Quick date range presets
  function setToday() {
    const today = getTodayString();
    startDate = today;
    endDate = today;
    if (validateDateRange()) {
      dispatch('change', { startDate, endDate });
    }
  }

  function setThisWeek() {
    const today = new Date();
    const firstDay = new Date(today.setDate(today.getDate() - today.getDay()));
    const lastDay = new Date(today.setDate(today.getDate() - today.getDay() + 6));
    
    startDate = firstDay.toISOString().split('T')[0];
    endDate = lastDay.toISOString().split('T')[0];
    
    if (validateDateRange()) {
      dispatch('change', { startDate, endDate });
    }
  }

  function setThisMonth() {
    const today = new Date();
    const firstDay = new Date(today.getFullYear(), today.getMonth(), 1);
    const lastDay = new Date(today.getFullYear(), today.getMonth() + 1, 0);
    
    startDate = firstDay.toISOString().split('T')[0];
    endDate = lastDay.toISOString().split('T')[0];
    
    if (validateDateRange()) {
      dispatch('change', { startDate, endDate });
    }
  }

  function setLast30Days() {
    const today = new Date();
    const thirtyDaysAgo = new Date(today.getTime() - (30 * 24 * 60 * 60 * 1000));
    
    startDate = thirtyDaysAgo.toISOString().split('T')[0];
    endDate = getTodayString();
    
    if (validateDateRange()) {
      dispatch('change', { startDate, endDate });
    }
  }

  function clearDates() {
    startDate = '';
    endDate = '';
    startDateError = '';
    endDateError = '';
    dispatch('change', { startDate, endDate });
  }

  // Computed validation
  $: isValid = !error && !startDateError && !endDateError && (!required || (startDate && endDate));
</script>

<div class="mb-4">
  {#if label}
    <label for={id} class="block text-sm font-medium text-gray-700 mb-2">
      {label}
      {#if required}
        <span class="text-red-500">*</span>
      {/if}
    </label>
  {/if}
  
  <!-- Quick presets -->
  <div class="mb-3 flex flex-wrap gap-2">
    <button
      type="button"
      class="px-3 py-1 text-xs bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
      {disabled}
      on:click={setToday}
    >
      Hoy
    </button>
    <button
      type="button"
      class="px-3 py-1 text-xs bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
      {disabled}
      on:click={setThisWeek}
    >
      Esta semana
    </button>
    <button
      type="button"
      class="px-3 py-1 text-xs bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
      {disabled}
      on:click={setThisMonth}
    >
      Este mes
    </button>
    <button
      type="button"
      class="px-3 py-1 text-xs bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
      {disabled}
      on:click={setLast30Days}
    >
      Últimos 30 días
    </button>
    <button
      type="button"
      class="px-3 py-1 text-xs bg-red-50 text-red-600 rounded-md hover:bg-red-100 focus:outline-none focus:ring-2 focus:ring-red-500 focus:bg-red-100 disabled:opacity-50 disabled:cursor-not-allowed"
      {disabled}
      on:click={clearDates}
    >
      Limpiar
    </button>
  </div>

  <!-- Date inputs -->
  <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
    <!-- Start Date -->
    <div>
      <label for="{id}-start" class="block text-xs font-medium text-gray-600 mb-1">
        Fecha inicial
        {#if required}
          <span class="text-red-500">*</span>
        {/if}
      </label>
      <div class="relative">
        <input
          id="{id}-start"
          type="date"
          bind:value={startDate}
          {disabled}
          {required}
          max={maxDate}
          min={minDate}
          class="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm
                 {startDateError ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''}
                 {disabled ? 'bg-gray-50 text-gray-500 cursor-not-allowed' : ''}"
          on:change={handleStartDateChange}
        />
        {#if startDateError}
          <div class="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
            <svg class="h-5 w-5 text-red-500" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
            </svg>
          </div>
        {/if}
      </div>
      {#if startDateError}
        <p class="mt-1 text-xs text-red-600">{startDateError}</p>
      {/if}
    </div>

    <!-- End Date -->
    <div>
      <label for="{id}-end" class="block text-xs font-medium text-gray-600 mb-1">
        Fecha final
        {#if required}
          <span class="text-red-500">*</span>
        {/if}
      </label>
      <div class="relative">
        <input
          id="{id}-end"
          type="date"
          bind:value={endDate}
          {disabled}
          {required}
          max={maxDate}
          min={minDate}
          class="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm
                 {endDateError ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''}
                 {disabled ? 'bg-gray-50 text-gray-500 cursor-not-allowed' : ''}"
          on:change={handleEndDateChange}
        />
        {#if endDateError}
          <div class="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
            <svg class="h-5 w-5 text-red-500" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 00-1-1z" clip-rule="evenodd" />
            </svg>
          </div>
        {/if}
      </div>
      {#if endDateError}
        <p class="mt-1 text-xs text-red-600">{endDateError}</p>
      {/if}
    </div>
  </div>

  <!-- General error message -->
  {#if error}
    <p class="mt-1 text-sm text-red-600">{error}</p>
  {/if}
</div>