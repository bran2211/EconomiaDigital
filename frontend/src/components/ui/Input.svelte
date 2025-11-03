<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let value = '';
  export let type: 'text' | 'email' | 'password' | 'number' | 'tel' | 'search' = 'text';
  export let placeholder = '';
  export let disabled = false;
  export let error = '';
  export let label = '';
  export let required = false;
  export let id = '';

  let inputElement: HTMLInputElement;
  const dispatch = createEventDispatcher();

  export function focus() {
    inputElement?.focus();
  }

  $: hasError = error.length > 0;

  function handleInput(event: Event) {
    const target = event.target as HTMLInputElement;
    value = target.value;

    dispatch('value', value);
    dispatch('input', event);
  }

  function forwardEvent(name: 'change' | 'focus' | 'blur' | 'keydown', event: Event) {
    dispatch(name, event);
  }
</script>

<div class="space-y-1">
  {#if label}
    <label for={id} class="block text-sm font-medium text-surface-700">
      {label}
      {#if required}
        <span class="text-error-500">*</span>
      {/if}
    </label>
  {/if}

  <input
    bind:this={inputElement}
    value={value}
    type={type}
    placeholder={placeholder}
    disabled={disabled}
    required={required}
    id={id}
    class="block w-full px-3 py-2 border rounded-md text-sm placeholder-surface-400 focus:outline-none focus:ring-2 focus:ring-offset-0 transition-colors
      {hasError
        ? 'border-error-300 text-error-900 focus:ring-error-500 focus:border-error-500'
        : 'border-surface-300 text-surface-900 focus:ring-primary-500 focus:border-primary-500'
      }
      {disabled ? 'bg-surface-50 text-surface-500 cursor-not-allowed' : 'bg-white'}
    "
    on:input={handleInput}
    on:change={(event) => forwardEvent('change', event)}
    on:focus={(event) => forwardEvent('focus', event)}
    on:blur={(event) => forwardEvent('blur', event)}
    on:keydown={(event) => forwardEvent('keydown', event)}
  />

  {#if hasError}
    <p class="text-sm text-error-600" role="alert">
      {error}
    </p>
  {/if}
</div>
