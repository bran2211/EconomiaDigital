<!--
Ejemplo de componente Svelte que hace fetch correctamente
con el proxy configurado
-->
<script lang="ts">
  import { stockAPI } from '../lib/api/stock';
  import { notifications } from '../lib/stores/notifications';
  
  let loading = false;
  let result: any = null;
  
  // Ejemplo 1: Usando la clase API (recomendado)
  async function agregarStockConAPI() {
    loading = true;
    try {
      const response = await stockAPI.inicializarStock(
        1, // producto_id
        1, // branch_id
        100, // cantidad
        'Inicialización desde ejemplo',
        10, // stock_minimo
        500 // stock_maximo
      );
      
      result = response;
      console.log('Stock agregado:', response);
      
      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Stock agregado correctamente',
        duration: 3000
      });
      
    } catch (error) {
      console.error('Error al agregar stock:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al agregar stock',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }
  
  // Ejemplo 2: Usando fetch directo (para referencia)
  async function agregarStockConFetch() {
    loading = true;
    try {
      const response = await fetch('/api/stock/inicializar', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
          // Authorization se agrega automáticamente si hay token
        },
        body: JSON.stringify({
          producto_id: 1,
          branch_id: 1,
          cantidad: 100,
          motivo: 'Inicialización directa con fetch',
          stock_minimo: 10,
          stock_maximo: 500
        })
      });
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }
      
      const data = await response.json();
      result = data;
      console.log('Stock agregado:', data);
      
      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Stock agregado correctamente',
        duration: 3000
      });
      
    } catch (error) {
      console.error('Error al agregar stock:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al agregar stock',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }
</script>

<div class="p-6">
  <h2 class="text-xl font-bold mb-4">Ejemplo de Fetch Correcto</h2>
  
  <div class="space-y-4">
    <button
      on:click={agregarStockConAPI}
      disabled={loading}
      class="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50"
    >
      {loading ? 'Agregando...' : 'Agregar Stock (API Class)'}
    </button>
    
    <button
      on:click={agregarStockConFetch}
      disabled={loading}
      class="px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-50"
    >
      {loading ? 'Agregando...' : 'Agregar Stock (Fetch Directo)'}
    </button>
  </div>
  
  {#if result}
    <div class="mt-4 p-4 bg-gray-100 rounded">
      <h3 class="font-semibold">Resultado:</h3>
      <pre class="text-sm overflow-auto">{JSON.stringify(result, null, 2)}</pre>
    </div>
  {/if}
</div>

<!--
Notas importantes sobre el fetch:

1. URL: Usa '/api' que será proxy a 'http://localhost:8000' en desarrollo
2. Method: POST para crear recursos
3. Headers:
   - Content-Type: application/json (obligatorio para JSON)
   - Accept: application/json (buena práctica)
   - Authorization: Se agrega automáticamente por la clase API
4. Body: JSON.stringify del objeto de datos
5. Error handling: Verificar response.ok y parsear errores del backend
6. Loading states: Para UX mejor
7. Notifications: Para feedback al usuario
-->