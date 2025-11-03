<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let value: string = '0.00'; // Always work with string to avoid precision loss
  export let placeholder: string = 'Q 0.00';
  export let disabled: boolean = false;
  export let required: boolean = false;
  export let min: string = '0.00';
  export let max: string = '';
  export let label: string = '';
  export let error: string = '';
  export let id: string = '';
  export let name: string = '';

  const dispatch = createEventDispatcher<{ change: string; input: string }>();

  let inputElement: HTMLInputElement;
  let displayValue: string = '';
  let focused: boolean = false;

  // Format a decimal string for display (with Q and thousands separators)
  function formatForDisplay(decimalStr: string): string {
    if (!decimalStr || decimalStr === '0' || decimalStr === '0.00') return 'Q 0.00';
    
    const num = parseFloat(decimalStr);
    if (isNaN(num)) return 'Q 0.00';
    
    return `Q ${num.toLocaleString('es-GT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  // Parse display value back to decimal string
  function parseToDecimal(displayStr: string): string {
    if (!displayStr) return '0.00';
    
    // Remove Q symbol and spaces
    let cleanStr = displayStr.replace(/Q\s?/g, '').trim();
    
    // Remove thousands separators but keep decimal point
    cleanStr = cleanStr.replace(/,/g, '');
    
    // Parse to number and back to string with 2 decimals to normalize
    const num = parseFloat(cleanStr);
    if (isNaN(num)) return '0.00';
    
    return num.toFixed(2);
  }

  // Initialize display value
  $: if (!focused) {
    displayValue = formatForDisplay(value);
  }

  function handleFocus() {
    focused = true;
    // Show raw decimal value for editing (without Q symbol and formatting)
    const decimalValue = parseToDecimal(value);
    displayValue = decimalValue === '0.00' ? '' : decimalValue;
    inputElement.select();
  }

  function handleBlur() {
    focused = false;
    // Parse and normalize the value
    const parsedValue = parseToDecimal(displayValue);
    value = parsedValue;
    displayValue = formatForDisplay(parsedValue);
    dispatch('change', parsedValue);
  }

  function handleInput(event: Event) {
    const target = event.target as HTMLInputElement;
    displayValue = target.value;
    
    if (focused) {
      // During editing, emit the raw decimal value
      const parsedValue = parseToDecimal(displayValue);
      dispatch('input', parsedValue);
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    // Allow: backspace, delete, tab, escape, enter, period, and numbers
    if ([46, 8, 9, 27, 13, 110, 190].indexOf(event.keyCode) !== -1 ||
        // Allow: Ctrl+A, Ctrl+C, Ctrl+V, Ctrl+X
        (event.keyCode === 65 && event.ctrlKey === true) ||
        (event.keyCode === 67 && event.ctrlKey === true) ||
        (event.keyCode === 86 && event.ctrlKey === true) ||
        (event.keyCode === 88 && event.ctrlKey === true) ||
        // Allow: home, end, left, right, down, up
        (event.keyCode >= 35 && event.keyCode <= 40)) {
      return;
    }
    // Ensure that it is a number and stop the keypress if not
    if ((event.shiftKey || (event.keyCode < 48 || event.keyCode > 57)) && (event.keyCode < 96 || event.keyCode > 105)) {
      event.preventDefault();
    }
  }

  // Validation
  $: isValid = !error && (!required || (value && parseFloat(value) >= 0));
  $: if (min && parseFloat(value) < parseFloat(min)) {
    error = `El monto mínimo es Q ${formatForDisplay(min).replace('Q ', '')}`;
  } else if (max && parseFloat(value) > parseFloat(max)) {
    error = `El monto máximo es Q ${formatForDisplay(max).replace('Q ', '')}`;
  }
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
  
  <div class="relative">
    <input
      bind:this={inputElement}
      {id}
      {name}
      type="text"
      bind:value={displayValue}
      {placeholder}
      {disabled}
      {required}
      class="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-right font-mono
             {error ? 'border-red-300 focus:ring-red-500 focus:border-red-500' : ''} 
             {disabled ? 'bg-gray-50 text-gray-500 cursor-not-allowed' : ''}"
      class:pr-10={error}
      on:focus={handleFocus}
      on:blur={handleBlur}
      on:input={handleInput}
      on:keydown={handleKeydown}
      autocomplete="off"
      inputmode="decimal"
    />
    
    {#if error}
      <div class="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
        <svg class="h-5 w-5 text-red-500" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
        </svg>
      </div>
    {/if}
  </div>
  
  {#if error}
    <p class="mt-1 text-sm text-red-600" id="{id}-error">
      {error}
    </p>
  {/if}
</div>

<style>
  input::-webkit-outer-spin-button,
  input::-webkit-inner-spin-button {
    -webkit-appearance: none;
    margin: 0;
  }

  input[type=number] {
    -moz-appearance: textfield;
  }
</style>