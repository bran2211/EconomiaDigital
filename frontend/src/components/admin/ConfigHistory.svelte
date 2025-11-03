<script lang="ts">
  import { onMount } from 'svelte';
  import Card from '../ui/Card.svelte';
  import Button from '../ui/Button.svelte';
  import { API_BASE_URL } from '../../config/env';

  interface HistorialEntry {
    id: number;
    campo_modificado: string;
    valor_anterior: string | null;
    valor_nuevo: string | null;
    usuario: string;
    created_at: string;
  }

  interface ConfigChange {
    id: string;
    timestamp: Date;
    changes: Record<string, any>;
    user?: string;
  }

  let history: ConfigChange[] = [];
  let isLoading = false;

  // Cargar historial real desde el backend
  async function loadHistory() {
    try {
      isLoading = true;

      const response = await fetch(`${API_BASE_URL}/configuraciones/historial?limit=20`);
      if (!response.ok) {
        throw new Error('Error fetching history');
      }

      const data = await response.json();
      const historialEntries: HistorialEntry[] = data.historial || [];

      // Agrupar cambios por timestamp similar (mismo minuto)
      const groupedChanges = new Map<string, ConfigChange>();

      historialEntries.forEach((entry) => {
        const timestamp = new Date(entry.created_at);
        const timeKey = `${timestamp.getFullYear()}-${timestamp.getMonth()}-${timestamp.getDate()}-${timestamp.getHours()}-${timestamp.getMinutes()}`;

        if (!groupedChanges.has(timeKey)) {
          groupedChanges.set(timeKey, {
            id: entry.id.toString(),
            timestamp,
            changes: {},
            user: entry.usuario
          });
        }

        const group = groupedChanges.get(timeKey)!;
        group.changes[entry.campo_modificado] = {
          from: entry.valor_anterior,
          to: entry.valor_nuevo
        };
      });

      history = Array.from(groupedChanges.values())
        .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());

      console.log('✅ Historial cargado:', history);

    } catch (error) {
      console.error('❌ Error cargando historial:', error);
      history = [];
    } finally {
      isLoading = false;
    }
  }

  function formatDate(date: Date): string {
    return new Intl.DateTimeFormat('es-GT', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    }).format(date);
  }

  function getTimeAgo(date: Date): string {
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / (1000 * 60));
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffMins < 60) {
      return `hace ${diffMins} ${diffMins === 1 ? 'minuto' : 'minutos'}`;
    } else if (diffHours < 24) {
      return `hace ${diffHours} ${diffHours === 1 ? 'hora' : 'horas'}`;
    } else {
      return `hace ${diffDays} ${diffDays === 1 ? 'día' : 'días'}`;
    }
  }

  function getChangeIcon(field: string): string {
    const icons: { [key: string]: string } = {
      nombre_empresa: '🏢',
      logo_url: '🖼️',
      telefono: '📞',
      correo: '📧',
      direccion: '📍',
      moneda: '💰',
      color_primario: '🎨',
      color_secundario: '🎨',
      facebook_url: '📘',
      instagram_url: '📷',
      tiktok_url: '🎵',
      terms_url: '📋',
      privacy_url: '🔒'
    };
    return icons[field] || '⚙️';
  }

  function getFieldName(field: string): string {
    const names: { [key: string]: string } = {
      nombre_empresa: 'Nombre de Empresa',
      logo_url: 'Logo',
      telefono: 'Teléfono',
      correo: 'Email',
      direccion: 'Dirección',
      moneda: 'Moneda',
      color_primario: 'Color Primario',
      color_secundario: 'Color Secundario',
      facebook_url: 'Facebook',
      instagram_url: 'Instagram',
      tiktok_url: 'TikTok',
      terms_url: 'Términos y Condiciones',
      privacy_url: 'Política de Privacidad'
    };
    return names[field] || field;
  }

  function renderValue(value: any): string {
    if (value === null || value === undefined) {
      return '(vacío)';
    }
    if (typeof value === 'string' && value.startsWith('#')) {
      return value; // Color hex
    }
    return String(value);
  }

  onMount(() => {
    loadHistory();
  });
</script>

<div class="space-y-6">
  <div class="flex items-center justify-between">
    <div>
      <h2 class="text-2xl font-bold text-gray-900">Historial de Cambios</h2>
      <p class="text-gray-600 mt-1">Registro de todas las modificaciones realizadas</p>
    </div>

    <Button
      variant="outline"
      size="sm"
      on:click={loadHistory}
      disabled={isLoading}
    >
      {#if isLoading}
        ⏳ Cargando...
      {:else}
        🔄 Actualizar
      {/if}
    </Button>
  </div>

  {#if history.length === 0}
    <Card class="p-8 text-center">
      <div class="text-gray-400 text-4xl mb-4">📜</div>
      <h3 class="text-lg font-semibold text-gray-900 mb-2">Sin historial</h3>
      <p class="text-gray-600">No se han realizado cambios en la configuración</p>
    </Card>
  {:else}
    <div class="space-y-4">
      {#each history as change (change.id)}
        <Card class="p-6">
          <div class="flex items-start justify-between mb-4">
            <div>
              <div class="flex items-center space-x-2">
                <h3 class="font-semibold text-gray-900">
                  Cambios de configuración
                </h3>
                <span class="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full">
                  {Object.keys(change.changes).length} campo{Object.keys(change.changes).length !== 1 ? 's' : ''}
                </span>
              </div>
              <div class="text-sm text-gray-500 mt-1">
                {formatDate(change.timestamp)} • {getTimeAgo(change.timestamp)}
                {#if change.user}
                  • Por: {change.user}
                {/if}
              </div>
            </div>
          </div>

          <div class="space-y-3">
            {#each Object.entries(change.changes) as [field, values]}
              <div class="flex items-center space-x-3 py-2 border-l-4 border-blue-200 pl-4">
                <span class="text-xl">{getChangeIcon(field)}</span>
                <div class="flex-1">
                  <div class="font-medium text-gray-900 text-sm">
                    {getFieldName(field)}
                  </div>
                  <div class="flex items-center space-x-2 text-sm mt-1">
                    {#if values.from !== null && values.from !== undefined}
                      <span class="px-2 py-1 bg-red-50 text-red-700 rounded border">
                        {renderValue(values.from)}
                      </span>
                    {:else}
                      <span class="px-2 py-1 bg-gray-50 text-gray-500 rounded border">
                        (sin valor)
                      </span>
                    {/if}

                    <span class="text-gray-400">→</span>

                    <span class="px-2 py-1 bg-green-50 text-green-700 rounded border">
                      {renderValue(values.to)}
                    </span>
                  </div>
                </div>

                <!-- Color preview para cambios de color -->
                {#if field.includes('color') && values.to}
                  <div class="flex space-x-2">
                    {#if values.from}
                      <div
                        class="w-6 h-6 rounded border border-gray-300"
                        style="background-color: {values.from}"
                        title="Color anterior: {values.from}"
                      ></div>
                    {/if}
                    <div
                      class="w-6 h-6 rounded border border-gray-300"
                      style="background-color: {values.to}"
                      title="Color nuevo: {values.to}"
                    ></div>
                  </div>
                {/if}
              </div>
            {/each}
          </div>
        </Card>
      {/each}
    </div>

    <!-- TODO: Implementar paginación cuando se conecte con backend -->
    <div class="text-center py-6 text-gray-500 text-sm">
      Mostrando los últimos {history.length} cambios
    </div>
  {/if}
</div>
