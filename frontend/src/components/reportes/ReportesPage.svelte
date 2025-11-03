<script lang="ts">
  import { onMount } from 'svelte';
  import { authStore } from '../../lib/stores/auth';
  import { get } from 'svelte/store';
  import { notifications } from '../../lib/stores/notifications';
  import {
    generarReporteClientes,
    descargarPDFReporteClientes,
    generarReporteVentas,
    descargarPDFReporteVentas,
    generarReporteCajas,
    descargarPDFReporteCajas,
    generarReporteInventario,
    descargarPDFReporteInventario,
    type ReporteClientesResponse,
    type ReporteClientesFiltros,
    type ReporteVentasResponse,
    type ReporteVentasFiltros,
    type ReporteCajasResponse,
    type ReporteCajasFiltros,
    type ReporteInventarioResponse,
    type ReporteInventarioFiltros
  } from '../../lib/api/reportes';

  import FiltrosReporteClientes from './FiltrosReporteClientes.svelte';
  import VisualizadorReporteClientes from './VisualizadorReporteClientes.svelte';
  import FiltrosReporteVentas from './FiltrosReporteVentas.svelte';
  import VisualizadorReporteVentas from './VisualizadorReporteVentas.svelte';
  import FiltrosReporteCajas from './FiltrosReporteCajas.svelte';
  import VisualizadorReporteCajas from './VisualizadorReporteCajas.svelte';
  import FiltrosReporteInventario from './FiltrosReporteInventario.svelte';
  import VisualizadorReporteInventario from './VisualizadorReporteInventario.svelte';

  // Estado de tabs
  type TabType = 'clientes' | 'ventas' | 'ventas-online' | 'cajas' | 'inventario';
  let activeTab: TabType = 'clientes';

  // Estado de reportes de clientes
  let reporteClientes: ReporteClientesResponse | null = null;
  let loadingClientes = false;
  let errorClientes: string | null = null;

  // Estado de reportes de ventas
  let reporteVentas: ReporteVentasResponse | null = null;
  let loadingVentas = false;
  let errorVentas: string | null = null;

  // Estado de reportes de ventas online
  let reporteVentasOnline: ReporteVentasResponse | null = null;
  let loadingVentasOnline = false;
  let errorVentasOnline: string | null = null;

  // Estado de reportes de cajas
  let reporteCajas: ReporteCajasResponse | null = null;
  let loadingCajas = false;
  let errorCajas: string | null = null;

  // Estado de reportes de inventario
  let reporteInventario: ReporteInventarioResponse | null = null;
  let loadingInventario = false;
  let errorInventario: string | null = null;

  // ============================================
  // Funciones para Reporte de Clientes
  // ============================================

  async function handleGenerarReporteClientes(event: CustomEvent<ReporteClientesFiltros>) {
    const filtros = event.detail;
    loadingClientes = true;
    errorClientes = null;
    reporteClientes = null;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      reporteClientes = await generarReporteClientes(filtros, authData.tokens.access_token);
      notifications.success('Reporte de clientes generado exitosamente');
    } catch (error) {
      errorClientes = error instanceof Error ? error.message : 'Error al generar reporte';
      notifications.error(errorClientes);
    } finally {
      loadingClientes = false;
    }
  }

  async function handleDescargarPDFClientes(event: CustomEvent<ReporteClientesFiltros>) {
    const filtros = event.detail;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      notifications.info('Generando PDF...');
      const pdfBlob = await descargarPDFReporteClientes(filtros, authData.tokens.access_token);

      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;

      // Generar nombre de archivo con fecha
      const fecha = new Date().toISOString().split('T')[0];
      a.download = `reporte_clientes_${fecha}.pdf`;

      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      notifications.success('PDF descargado exitosamente');
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : 'Error al descargar PDF';
      notifications.error(errorMsg);
    }
  }

  // ============================================
  // Funciones para Reporte de Ventas
  // ============================================

  async function handleGenerarReporteVentas(event: CustomEvent<ReporteVentasFiltros>) {
    const filtros = event.detail;
    loadingVentas = true;
    errorVentas = null;
    reporteVentas = null;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      reporteVentas = await generarReporteVentas(filtros, authData.tokens.access_token);
      notifications.success('Reporte de ventas generado exitosamente');
    } catch (error) {
      errorVentas = error instanceof Error ? error.message : 'Error al generar reporte';
      notifications.error(errorVentas);
    } finally {
      loadingVentas = false;
    }
  }

  async function handleDescargarPDFVentas(event: CustomEvent<ReporteVentasFiltros>) {
    const filtros = event.detail;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      notifications.info('Generando PDF...');
      const pdfBlob = await descargarPDFReporteVentas(filtros, authData.tokens.access_token);

      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;

      // Generar nombre de archivo con fecha
      const fecha = new Date().toISOString().split('T')[0];
      a.download = `reporte_ventas_${fecha}.pdf`;

      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      notifications.success('PDF descargado exitosamente');
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : 'Error al descargar PDF';
      notifications.error(errorMsg);
    }
  }

  // ============================================
  // Funciones para Reporte de Ventas Online
  // ============================================

  async function handleGenerarReporteVentasOnline(event: CustomEvent<ReporteVentasFiltros>) {
    const filtros = event.detail;
    loadingVentasOnline = true;
    errorVentasOnline = null;
    reporteVentasOnline = null;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      reporteVentasOnline = await generarReporteVentas(filtros, authData.tokens.access_token);
      notifications.success('Reporte de ventas online generado exitosamente');
    } catch (error) {
      errorVentasOnline = error instanceof Error ? error.message : 'Error al generar reporte';
      notifications.error(errorVentasOnline);
    } finally {
      loadingVentasOnline = false;
    }
  }

  async function handleDescargarPDFVentasOnline(event: CustomEvent<ReporteVentasFiltros>) {
    const filtros = event.detail;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      notifications.info('Generando PDF...');
      const pdfBlob = await descargarPDFReporteVentas(filtros, authData.tokens.access_token);

      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;

      // Generar nombre de archivo con fecha
      const fecha = new Date().toISOString().split('T')[0];
      a.download = `reporte_ventas_online_${fecha}.pdf`;

      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      notifications.success('PDF descargado exitosamente');
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : 'Error al descargar PDF';
      notifications.error(errorMsg);
    }
  }

  // ============================================
  // Funciones para Reporte de Cajas
  // ============================================

  async function handleGenerarReporteCajas(event: CustomEvent<ReporteCajasFiltros>) {
    const filtros = event.detail;
    loadingCajas = true;
    errorCajas = null;
    reporteCajas = null;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      reporteCajas = await generarReporteCajas(filtros, authData.tokens.access_token);
      notifications.success('Reporte de cajas generado exitosamente');
    } catch (error) {
      errorCajas = error instanceof Error ? error.message : 'Error al generar reporte';
      notifications.error(errorCajas);
    } finally {
      loadingCajas = false;
    }
  }

  async function handleDescargarPDFCajas(event: CustomEvent<ReporteCajasFiltros>) {
    const filtros = event.detail;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      notifications.info('Generando PDF...');
      const pdfBlob = await descargarPDFReporteCajas(filtros, authData.tokens.access_token);

      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;

      // Generar nombre de archivo con fecha
      const fecha = new Date().toISOString().split('T')[0];
      a.download = `reporte_cajas_${fecha}.pdf`;

      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      notifications.success('PDF descargado exitosamente');
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : 'Error al descargar PDF';
      notifications.error(errorMsg);
    }
  }

  // ============================================
  // Funciones para Reporte de Inventario
  // ============================================

  async function handleGenerarReporteInventario(event: CustomEvent<ReporteInventarioFiltros>) {
    const filtros = event.detail;
    loadingInventario = true;
    errorInventario = null;
    reporteInventario = null;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      reporteInventario = await generarReporteInventario(filtros, authData.tokens.access_token);
      notifications.success('Reporte de inventario generado exitosamente');
    } catch (error) {
      errorInventario = error instanceof Error ? error.message : 'Error al generar reporte';
      notifications.error(errorInventario);
    } finally {
      loadingInventario = false;
    }
  }

  async function handleDescargarPDFInventario(event: CustomEvent<ReporteInventarioFiltros>) {
    const filtros = event.detail;

    try {
      const authData = get(authStore);
      if (!authData || !authData.tokens || !authData.tokens.access_token) {
        throw new Error('No hay sesión activa');
      }

      notifications.info('Generando PDF...');
      const pdfBlob = await descargarPDFReporteInventario(filtros, authData.tokens.access_token);

      // Crear URL del blob y descargar
      const url = window.URL.createObjectURL(pdfBlob);
      const a = document.createElement('a');
      a.style.display = 'none';
      a.href = url;

      // Generar nombre de archivo con fecha
      const fecha = new Date().toISOString().split('T')[0];
      a.download = `reporte_inventario_${fecha}.pdf`;

      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      notifications.success('PDF descargado exitosamente');
    } catch (error) {
      const errorMsg = error instanceof Error ? error.message : 'Error al descargar PDF';
      notifications.error(errorMsg);
    }
  }
</script>

<div class="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 px-4 py-8">
  <div class="max-w-7xl mx-auto">
    <!-- Header -->
    <div class="mb-8">
      <h1 class="text-4xl font-bold text-gray-900 mb-2">Dashboard de Reportes</h1>
      <p class="text-gray-600">Genera y visualiza reportes detallados de tu negocio</p>
    </div>

    <!-- Tabs Navigation - Estilo Dashboard -->
    <div class="mb-8">
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <button
          type="button"
          on:click={() => activeTab = 'clientes'}
          class="
            rounded-xl p-6 transition-all duration-300 transform hover:scale-105
            {activeTab === 'clientes'
              ? 'bg-gradient-to-br from-blue-500 to-blue-600 text-white shadow-lg shadow-blue-500/50'
              : 'bg-white text-gray-700 hover:shadow-md border-2 border-gray-200'}
          "
        >
          <div class="flex items-center justify-center gap-3">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
            <span class="text-lg font-semibold">Reporte de Clientes</span>
          </div>
        </button>

        <button
          type="button"
          on:click={() => activeTab = 'ventas'}
          class="
            rounded-xl p-6 transition-all duration-300 transform hover:scale-105
            {activeTab === 'ventas'
              ? 'bg-gradient-to-br from-green-500 to-green-600 text-white shadow-lg shadow-green-500/50'
              : 'bg-white text-gray-700 hover:shadow-md border-2 border-gray-200'}
          "
        >
          <div class="flex items-center justify-center gap-3">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
            <span class="text-lg font-semibold">Reporte de Ventas</span>
          </div>
        </button>

        <button
          type="button"
          on:click={() => activeTab = 'ventas-online'}
          class="
            rounded-xl p-6 transition-all duration-300 transform hover:scale-105
            {activeTab === 'ventas-online'
              ? 'bg-gradient-to-br from-purple-500 to-purple-600 text-white shadow-lg shadow-purple-500/50'
              : 'bg-white text-gray-700 hover:shadow-md border-2 border-gray-200'}
          "
        >
          <div class="flex items-center justify-center gap-3">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
            <span class="text-lg font-semibold">Ventas Online</span>
          </div>
        </button>

        <button
          type="button"
          on:click={() => activeTab = 'cajas'}
          class="
            rounded-xl p-6 transition-all duration-300 transform hover:scale-105
            {activeTab === 'cajas'
              ? 'bg-gradient-to-br from-orange-500 to-orange-600 text-white shadow-lg shadow-orange-500/50'
              : 'bg-white text-gray-700 hover:shadow-md border-2 border-gray-200'}
          "
        >
          <div class="flex items-center justify-center gap-3">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
            <span class="text-lg font-semibold">Reporte de Cajas</span>
          </div>
        </button>

        <button
          type="button"
          on:click={() => activeTab = 'inventario'}
          class="
            rounded-xl p-6 transition-all duration-300 transform hover:scale-105
            {activeTab === 'inventario'
              ? 'bg-gradient-to-br from-teal-500 to-teal-600 text-white shadow-lg shadow-teal-500/50'
              : 'bg-white text-gray-700 hover:shadow-md border-2 border-gray-200'}
          "
        >
          <div class="flex items-center justify-center gap-3">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
            </svg>
            <span class="text-lg font-semibold">Reporte de Inventario</span>
          </div>
        </button>
      </div>
    </div>

  <!-- Tab Content -->
  <div class="tab-content">
    {#if activeTab === 'clientes'}
      <!-- Reporte de Clientes -->
      <div>
        <FiltrosReporteClientes
          on:generar={handleGenerarReporteClientes}
          on:descargarPdf={handleDescargarPDFClientes}
        />

        {#if loadingClientes}
          <div class="bg-white rounded-2xl shadow-xl p-12 text-center">
            <div class="flex justify-center mb-6">
              <div class="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600"></div>
            </div>
            <h3 class="text-xl font-semibold text-gray-800 mb-2">Generando reporte...</h3>
            <p class="text-gray-500">Por favor espera mientras procesamos la información</p>
          </div>
        {:else if errorClientes}
          <div class="bg-gradient-to-br from-red-50 to-red-100 border-2 border-red-200 rounded-2xl p-6 shadow-lg">
            <div class="flex items-start gap-4">
              <div class="flex-shrink-0">
                <svg class="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p class="text-lg font-semibold text-red-800">Error al generar reporte</p>
                <p class="text-red-600 mt-1">{errorClientes}</p>
              </div>
            </div>
          </div>
        {:else if reporteClientes}
          <VisualizadorReporteClientes reporte={reporteClientes} />
        {/if}
      </div>
    {:else if activeTab === 'ventas'}
      <!-- Reporte de Ventas -->
      <div>
        <FiltrosReporteVentas
          on:generar={handleGenerarReporteVentas}
          on:descargarPdf={handleDescargarPDFVentas}
        />

        {#if loadingVentas}
          <div class="bg-white rounded-2xl shadow-xl p-12 text-center">
            <div class="flex justify-center mb-6">
              <div class="animate-spin rounded-full h-16 w-16 border-b-4 border-green-600"></div>
            </div>
            <h3 class="text-xl font-semibold text-gray-800 mb-2">Generando reporte...</h3>
            <p class="text-gray-500">Por favor espera mientras procesamos la información</p>
          </div>
        {:else if errorVentas}
          <div class="bg-gradient-to-br from-red-50 to-red-100 border-2 border-red-200 rounded-2xl p-6 shadow-lg">
            <div class="flex items-start gap-4">
              <div class="flex-shrink-0">
                <svg class="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p class="text-lg font-semibold text-red-800">Error al generar reporte</p>
                <p class="text-red-600 mt-1">{errorVentas}</p>
              </div>
            </div>
          </div>
        {:else if reporteVentas}
          <VisualizadorReporteVentas reporte={reporteVentas} />
        {/if}
      </div>
    {:else if activeTab === 'ventas-online'}
      <!-- Reporte de Ventas Online -->
      <div>
        <FiltrosReporteVentas
          origenPredeterminado="ONLINE"
          on:generar={handleGenerarReporteVentasOnline}
          on:descargarPdf={handleDescargarPDFVentasOnline}
        />

        {#if loadingVentasOnline}
          <div class="bg-white rounded-2xl shadow-xl p-12 text-center">
            <div class="flex justify-center mb-6">
              <div class="animate-spin rounded-full h-16 w-16 border-b-4 border-purple-600"></div>
            </div>
            <h3 class="text-xl font-semibold text-gray-800 mb-2">Generando reporte...</h3>
            <p class="text-gray-500">Por favor espera mientras procesamos la información</p>
          </div>
        {:else if errorVentasOnline}
          <div class="bg-gradient-to-br from-red-50 to-red-100 border-2 border-red-200 rounded-2xl p-6 shadow-lg">
            <div class="flex items-start gap-4">
              <div class="flex-shrink-0">
                <svg class="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p class="text-lg font-semibold text-red-800">Error al generar reporte</p>
                <p class="text-red-600 mt-1">{errorVentasOnline}</p>
              </div>
            </div>
          </div>
        {:else if reporteVentasOnline}
          <VisualizadorReporteVentas reporte={reporteVentasOnline} />
        {/if}
      </div>
    {:else if activeTab === 'cajas'}
      <!-- Reporte de Cajas -->
      <div>
        <FiltrosReporteCajas
          on:generar={handleGenerarReporteCajas}
          on:descargarPdf={handleDescargarPDFCajas}
        />

        {#if loadingCajas}
          <div class="bg-white rounded-2xl shadow-xl p-12 text-center">
            <div class="flex justify-center mb-6">
              <div class="animate-spin rounded-full h-16 w-16 border-b-4 border-orange-600"></div>
            </div>
            <h3 class="text-xl font-semibold text-gray-800 mb-2">Generando reporte...</h3>
            <p class="text-gray-500">Por favor espera mientras procesamos la información</p>
          </div>
        {:else if errorCajas}
          <div class="bg-gradient-to-br from-red-50 to-red-100 border-2 border-red-200 rounded-2xl p-6 shadow-lg">
            <div class="flex items-start gap-4">
              <div class="flex-shrink-0">
                <svg class="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p class="text-lg font-semibold text-red-800">Error al generar reporte</p>
                <p class="text-red-600 mt-1">{errorCajas}</p>
              </div>
            </div>
          </div>
        {:else if reporteCajas}
          <VisualizadorReporteCajas reporte={reporteCajas} />
        {/if}
      </div>
    {:else if activeTab === 'inventario'}
      <!-- Reporte de Inventario -->
      <div>
        <FiltrosReporteInventario
          on:generar={handleGenerarReporteInventario}
          on:descargarPdf={handleDescargarPDFInventario}
        />

        {#if loadingInventario}
          <div class="bg-white rounded-2xl shadow-xl p-12 text-center">
            <div class="flex justify-center mb-6">
              <div class="animate-spin rounded-full h-16 w-16 border-b-4 border-teal-600"></div>
            </div>
            <h3 class="text-xl font-semibold text-gray-800 mb-2">Generando reporte...</h3>
            <p class="text-gray-500">Por favor espera mientras procesamos la información</p>
          </div>
        {:else if errorInventario}
          <div class="bg-gradient-to-br from-red-50 to-red-100 border-2 border-red-200 rounded-2xl p-6 shadow-lg">
            <div class="flex items-start gap-4">
              <div class="flex-shrink-0">
                <svg class="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
              <div>
                <p class="text-lg font-semibold text-red-800">Error al generar reporte</p>
                <p class="text-red-600 mt-1">{errorInventario}</p>
              </div>
            </div>
          </div>
        {:else if reporteInventario}
          <VisualizadorReporteInventario reporte={reporteInventario} />
        {/if}
      </div>
    {/if}
  </div>
  </div>
</div>
