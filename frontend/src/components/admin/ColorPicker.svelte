<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let value: string = '#000000';
  export let error: string | undefined = undefined;

  const dispatch = createEventDispatcher<{
    change: string;
  }>();

  // Colores predefinidos comunes
  const presetColors = [
    '#0303b5', // Azul INSSA
    '#f59e0b', // Amarillo/Naranja
    '#ef4444', // Rojo
    '#22c55e', // Verde
    '#3b82f6', // Azul
    '#8b5cf6', // Púrpura
    '#f97316', // Naranja
    '#06b6d4', // Cian
    '#84cc16', // Lima
    '#f43f5e', // Rosa
    '#6b7280', // Gris
    '#1f2937', // Gris oscuro
    '#ffffff', // Blanco
    '#000000', // Negro
  ];

  let showCustomInput = false;
  let customValue = value;

  function handlePresetClick(color: string) {
    value = color;
    customValue = color;
    dispatch('change', color);
  }

  function handleCustomInput() {
    // Validar formato hexadecimal
    let cleanColor = customValue.trim();

    // Agregar # si no tiene
    if (!cleanColor.startsWith('#')) {
      cleanColor = '#' + cleanColor;
    }

    // Validar longitud y caracteres
    const hexRegex = /^#[0-9A-Fa-f]{6}$/;
    if (hexRegex.test(cleanColor)) {
      value = cleanColor;
      customValue = cleanColor;
      dispatch('change', cleanColor);
    }
  }

  function handleColorInputChange(event: Event) {
    const target = event.target as HTMLInputElement;
    value = target.value;
    customValue = target.value;
    dispatch('change', target.value);
  }

  // Convertir hex a RGB para mostrar
  function hexToRgb(hex: string): string {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    if (result) {
      const r = parseInt(result[1], 16);
      const g = parseInt(result[2], 16);
      const b = parseInt(result[3], 16);
      return `rgb(${r}, ${g}, ${b})`;
    }
    return hex;
  }
</script>

<div class="space-y-4">
  <!-- Color actual y preview -->
  <div class="flex items-center space-x-4">
    <div class="relative">
      <div
        class="w-16 h-16 rounded-lg border-2 border-gray-300 shadow-sm"
        style="background-color: {value}"
        title="Color actual: {value}"
      ></div>
      <input
        type="color"
        bind:value
        on:input={handleColorInputChange}
        class="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        title="Selector de color nativo"
      />
    </div>

    <div class="flex-1">
      <div class="text-sm font-medium text-gray-700">Color Seleccionado</div>
      <div class="text-lg font-mono text-gray-900">{value}</div>
      <div class="text-sm text-gray-500">{hexToRgb(value)}</div>
    </div>
  </div>

  <!-- Colores predefinidos -->
  <div>
    <div class="text-sm font-medium text-gray-700 mb-3">Colores Predefinidos</div>
    <div class="grid grid-cols-7 gap-2">
      {#each presetColors as color}
        <button
          type="button"
          class="w-8 h-8 rounded border-2 transition-all hover:scale-110 hover:shadow-md
                 {value === color ? 'border-gray-900 ring-2 ring-blue-500' : 'border-gray-300'}"
          style="background-color: {color}"
          on:click={() => handlePresetClick(color)}
          title={color}
        ></button>
      {/each}
    </div>
  </div>

  <!-- Input personalizado -->
  <div>
    <div class="flex items-center justify-between mb-2">
      <label class="text-sm font-medium text-gray-700">Color Personalizado</label>
      <button
        type="button"
        on:click={() => showCustomInput = !showCustomInput}
        class="text-sm text-blue-600 hover:text-blue-800"
      >
        {showCustomInput ? 'Ocultar' : 'Personalizar'}
      </button>
    </div>

    {#if showCustomInput}
      <div class="flex space-x-2">
        <input
          type="text"
          bind:value={customValue}
          on:blur={handleCustomInput}
          on:keydown={(e) => e.key === 'Enter' && handleCustomInput()}
          class="flex-1 px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono"
          placeholder="#000000"
          maxlength="7"
        />
        <button
          type="button"
          on:click={handleCustomInput}
          class="px-4 py-2 text-sm bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
        >
          Aplicar
        </button>
      </div>
    {/if}
  </div>

  <!-- Error de validación -->
  {#if error}
    <p class="text-sm text-red-600 mt-1">{error}</p>
  {/if}

  <!-- Consejos -->
  <div class="text-xs text-gray-500 bg-gray-50 p-3 rounded-md">
    <strong>💡 Consejos:</strong>
    <ul class="mt-1 space-y-1 list-disc list-inside">
      <li>Haz clic en el cuadro grande para usar el selector nativo</li>
      <li>Usa los colores predefinidos para opciones populares</li>
      <li>El formato debe ser #RRGGBB (ej: #FF5722)</li>
    </ul>
  </div>
</div>