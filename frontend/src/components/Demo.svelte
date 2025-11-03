<script lang="ts">
  let count: number = 0;
  
  function increment(): void {
    count += 1;
  }
</script>

<div class="bg-white rounded-lg shadow-md p-6 max-w-md mx-auto">
  <h2 class="text-2xl font-bold text-gray-800 mb-4">Componente Svelte Demo</h2>
  
  <div class="text-center">
    <p class="text-lg text-gray-600 mb-4">
      Contador: <span class="font-bold text-blue-600">{count}</span>
    </p>
    
    <button 
      on:click={increment}
      class="bg-blue-500 hover:bg-blue-600 text-white font-semibold py-2 px-4 rounded transition-colors duration-200"
    >
      Incrementar
    </button>
  </div>
  
  <p class="text-sm text-gray-500 mt-4 text-center">
    Este componente usa Svelte 4.2+ con Tailwind CSS 3.4+
  </p>
</div>