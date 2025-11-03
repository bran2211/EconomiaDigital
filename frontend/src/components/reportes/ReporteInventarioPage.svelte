<script lang="ts">
  import { onMount } from 'svelte';
  import { authStore } from '../../lib/stores/auth';
  import { get } from 'svelte/store';
  import FiltrosReporteInventario from './FiltrosReporteInventario.svelte';
  import VisualizadorReporteInventario from './VisualizadorReporteInventario.svelte';
  import {
    generarReporteInventario,
    descargarPDFReporteInventario,
    type ReporteInventarioFiltros,
    type ReporteInventarioResponse
  } from '../../lib/api/reportes';

  let reporte: ReporteInventarioResponse | null = null;
  let loading = false;
  let error: string | null = null;

  async function handleGenerarReporte(event: CustomEvent<ReporteInventarioFiltros>) {
    const filtros = event.detail;
    error = null;
    loading = true;

    try {
      const auth = get(authStore);
      if (!auth.tokens?.access_token) {
        throw new Error('No hay sesión activa');
      }

      reporte = await generarReporteInventario(filtros, auth.tokens.access_token);
    } catch (e: any) {
      error = e.message || 'Error al generar el reporte';
      console.error('Error generando reporte:', e);
    } finally {
      loading = false;
    }
  }

  async function handleDescargarPDF(event: CustomEvent<ReporteInventarioFiltros>) {
    const filtros = event.detail;
    error = null;
    loading = true;

    try {
      const auth = get(authStore);
      if (!auth.tokens?.access_token) {
        throw new Error('No hay sesión activa');
      }

      const blob = await descargarPDFReporteInventario(filtros, auth.tokens.access_token);

      // Crear URL temporal y descargar
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;

      // Generar nombre de archivo con fecha actual
      const fecha = new Date().toISOString().split('T')[0];
      a.download = `reporte_inventario_${fecha}.pdf`;

      document.body.appendChild(a);
      a.click();

      // Limpiar
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (e: any) {
      error = e.message || 'Error al descargar el PDF';
      console.error('Error descargando PDF:', e);
    } finally {
      loading = false;
    }
  }
</script>

<div class="container mx-auto px-4 py-6">
  <div class="mb-6">
    <h1 class="text-3xl font-bold text-gray-800">Reporte de Inventario</h1>
    <p class="text-gray-600 mt-2">Consulta el estado actual de tu inventario de productos</p>
  </div>

  <!-- Filtros -->
  <FiltrosReporteInventario
    on:generar={handleGenerarReporte}
    on:descargarPdf={handleDescargarPDF}
  />

  <!-- Mensajes de error -->
  {#if error}
    <div class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
      <div class="flex items-center">
        <svg class="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"/>
        </svg>
        <span>{error}</span>
      </div>
    </div>
  {/if}

  <!-- Loading indicator -->
  {#if loading}
    <div class="bg-blue-50 border border-blue-200 text-blue-700 px-4 py-3 rounded-lg mb-6">
      <div class="flex items-center">
        <svg class="animate-spin h-5 w-5 mr-2" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        <span>Procesando...</span>
      </div>
    </div>
  {/if}

  <!-- Visualizador de reporte -->
  <VisualizadorReporteInventario {reporte} />
</div>
