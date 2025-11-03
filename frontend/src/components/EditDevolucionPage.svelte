<script lang="ts">
  import { onMount } from 'svelte';
  import { ArrowLeft, AlertTriangle, Eye } from 'lucide-svelte';

  let devolucionId: number;

  onMount(() => {
    // Obtener ID de la URL
    const pathParts = window.location.pathname.split('/');
    devolucionId = parseInt(pathParts[pathParts.length - 1]);
  });

  function goBack() {
    window.location.href = '/panel/devoluciones';
  }

  function viewDevolucion() {
    window.location.href = `/panel/devoluciones/${devolucionId}`;
  }
</script>

<div class="min-h-screen bg-slate-50 py-8 px-4">
  <div class="max-w-4xl mx-auto">
    <!-- Header -->
    <div class="mb-6">
      <button
        on:click={goBack}
        class="inline-flex items-center gap-2 text-sm text-slate-600 hover:text-slate-900 transition-colors mb-4"
      >
        <ArrowLeft class="h-4 w-4" />
        Volver a Devoluciones
      </button>
      <h1 class="text-3xl font-bold text-slate-900">Editar Devolución</h1>
    </div>

    <!-- Mensaje de funcionalidad en desarrollo -->
    <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-8 shadow-sm text-center">
      <AlertTriangle class="h-12 w-12 text-yellow-600 mx-auto mb-4" />
      <h2 class="text-xl font-semibold text-slate-900 mb-2">
        Funcionalidad en Desarrollo
      </h2>
      <p class="text-slate-600 mb-6">
        La edición de devoluciones estará disponible próximamente.<br/>
        Por ahora, puedes ver los detalles o crear una nueva devolución si es necesario.
      </p>
      <div class="flex gap-3 justify-center">
        <button
          on:click={viewDevolucion}
          class="inline-flex items-center gap-2 px-6 py-3 bg-primary-600 text-white font-medium rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Eye class="h-4 w-4" />
          Ver Detalle
        </button>
        <button
          on:click={goBack}
          class="inline-flex items-center gap-2 px-6 py-3 bg-slate-200 text-slate-700 font-medium rounded-lg hover:bg-slate-300 transition-colors"
        >
          <ArrowLeft class="h-4 w-4" />
          Volver a la Lista
        </button>
      </div>
    </div>

    <!-- Información adicional -->
    <div class="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
      <h3 class="font-semibold text-blue-900 mb-2">📝 Nota sobre Edición</h3>
      <p class="text-sm text-blue-700">
        Por razones de integridad de datos, solo las devoluciones en estado <strong>CREADO</strong> pueden ser editadas.
        Una vez que una devolución ha sido validada, autorizada o aprobada, no puede ser modificada.
      </p>
    </div>
  </div>
</div>
