<script lang="ts">
  import type { Configuracion } from '../../lib/api/config';
  import Card from '../ui/Card.svelte';
  import Button from '../ui/Button.svelte';

  export let config: Configuracion | null = null;

  // Función para generar logo placeholder
  function generateLogoPlaceholder(name: string, primaryColor: string): string {
    const initials = name
      .split(' ')
      .map(word => word.charAt(0).toUpperCase())
      .join('')
      .slice(0, 2);

    return `data:image/svg+xml;base64,${btoa(`
      <svg width="100" height="100" xmlns="http://www.w3.org/2000/svg">
        <rect width="100" height="100" fill="${primaryColor}"/>
        <text x="50" y="50" text-anchor="middle" dy="0.3em"
              font-family="Arial, sans-serif" font-size="32" font-weight="bold"
              fill="white">${initials}</text>
      </svg>
    `)}`;
  }

  // Función para formatear precio
  function formatPrice(amount: number, currency: string): string {
    const symbols: { [key: string]: string } = {
      'GTQ': 'Q',
      'USD': '$',
      'EUR': '€',
      'MXN': '$',
      'COP': '$',
      'CRC': '₡'
    };

    const symbol = symbols[currency] || currency;
    return `${symbol}${amount.toLocaleString()}`;
  }

  $: logoUrl = config?.logo_url ||
    (config ? generateLogoPlaceholder(config.nombre_empresa, config.color_primario || '#0303b5') : '');

  $: primaryColor = config?.color_primario || '#0303b5';
  $: secondaryColor = config?.color_secundario || '#f59e0b';
</script>

{#if config}
  <Card class="p-6 bg-white">
    <div class="flex items-center justify-between mb-6">
      <h2 class="text-xl font-semibold text-gray-900 flex items-center">
        <span class="text-2xl mr-2">👁️</span>
        Vista Previa
      </h2>
      <div class="text-sm text-gray-500">Actualización en tiempo real</div>
    </div>

    <div class="space-y-8">

      <!-- Header Preview -->
      <div class="border rounded-lg overflow-hidden">
        <div class="bg-white border-b p-4">
          <div class="flex items-center justify-between">
            <div class="flex items-center space-x-3">
              <img
                src={logoUrl}
                alt="{config.nombre_empresa} Logo"
                class="w-10 h-10 rounded"
              />
              <div>
                <div class="font-bold text-lg" style="color: {primaryColor}">
                  {config.nombre_empresa}
                </div>
                {#if config.direccion}
                  <div class="text-sm text-gray-500">{config.direccion}</div>
                {/if}
              </div>
            </div>

            <div class="flex items-center space-x-2 text-sm text-gray-600">
              {#if config.telefono}
                <span>📞 {config.telefono}</span>
              {/if}
            </div>
          </div>
        </div>

        <!-- Hero Section Preview -->
        <div
          class="px-6 py-12 text-white relative"
          style="background: linear-gradient(135deg, {primaryColor} 0%, {primaryColor}90 100%);"
        >
          <div class="max-w-2xl">
            <div
              class="inline-block px-4 py-2 rounded-full text-sm font-semibold mb-4"
              style="background-color: {secondaryColor}; color: {primaryColor};"
            >
              Nuevos productos cada semana
            </div>

            <h1 class="text-2xl font-bold mb-3">
              Más que un servicio,<br>
              una solución a su vida
            </h1>

            <p class="text-blue-100 mb-6">
              Encuentra los mejores productos al mejor precio en Guatemala con {config.nombre_empresa}.
              Envío gratis, pago contraentrega y garantía incluida.
            </p>

            <div class="flex space-x-3">
              <div
                class="px-4 py-2 rounded text-sm font-semibold"
                style="background-color: {secondaryColor}; color: {primaryColor};"
              >
                Ver productos
              </div>
              <div class="px-4 py-2 border border-white rounded text-sm font-semibold">
                🔥 Ofertas del día
              </div>
            </div>

            <div class="mt-6 space-y-2 text-sm">
              <div class="flex items-center text-blue-100">
                <span class="text-green-400 mr-2">✓</span>
                Más de 1,000 productos {config.nombre_empresa}
              </div>
              <div class="flex items-center text-blue-100">
                <span class="text-green-400 mr-2">✓</span>
                {config.direccion ? `Entrega en toda ${config.direccion.split(',').slice(-1)[0].trim()}` : 'Entrega nacional'}
              </div>
              <div class="flex items-center text-blue-100">
                <span class="text-green-400 mr-2">✓</span>
                Garantía {config.nombre_empresa} incluida
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Product Card Preview -->
      <div>
        <h3 class="text-lg font-semibold text-gray-900 mb-4">Vista de Productos</h3>
        <div class="grid grid-cols-2 gap-4">
          <div class="border rounded-lg p-4 bg-white">
            <div class="w-full h-24 bg-gray-100 rounded mb-3 flex items-center justify-center text-gray-400">
              📱
            </div>
            <h4 class="font-semibold text-sm mb-2">iPhone 15 Pro Max</h4>
            <div class="text-lg font-bold" style="color: {primaryColor}">
              {formatPrice(15999, config.moneda)}
            </div>
            <div
              class="mt-2 px-3 py-1 rounded text-xs font-semibold text-white text-center"
              style="background-color: {primaryColor};"
            >
              Agregar al carrito
            </div>
          </div>

          <div class="border rounded-lg p-4 bg-white">
            <div class="w-full h-24 bg-gray-100 rounded mb-3 flex items-center justify-center text-gray-400">
              💻
            </div>
            <h4 class="font-semibold text-sm mb-2">MacBook Pro</h4>
            <div class="text-lg font-bold" style="color: {primaryColor}">
              {formatPrice(25999, config.moneda)}
            </div>
            <div
              class="mt-2 px-3 py-1 rounded text-xs font-semibold text-white text-center"
              style="background-color: {primaryColor};"
            >
              Agregar al carrito
            </div>
          </div>
        </div>
      </div>

      <!-- Footer Preview -->
      <div class="border rounded-lg overflow-hidden">
        <div class="bg-gray-900 text-white p-6">
          <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <div class="font-bold text-lg mb-3" style="color: {secondaryColor}">
                {config.nombre_empresa}
              </div>
              {#if config.direccion}
                <p class="text-gray-300 text-sm mb-2">📍 {config.direccion}</p>
              {/if}
              {#if config.telefono}
                <p class="text-gray-300 text-sm mb-2">📞 {config.telefono}</p>
              {/if}
              {#if config.correo}
                <p class="text-gray-300 text-sm">📧 {config.correo}</p>
              {/if}
            </div>

            <div>
              <h4 class="font-semibold mb-3">Enlaces Rápidos</h4>
              <ul class="space-y-2 text-sm text-gray-300">
                <li><a href="#" class="hover:text-white">Productos</a></li>
                <li><a href="#" class="hover:text-white">Ofertas</a></li>
                <li><a href="#" class="hover:text-white">Nosotros</a></li>
                <li><a href="#" class="hover:text-white">Contacto</a></li>
              </ul>
            </div>

            <div>
              <h4 class="font-semibold mb-3">Síguenos</h4>
              <div class="flex space-x-3">
                {#if config.facebook_url}
                  <a href={config.facebook_url} class="text-blue-400 hover:text-blue-300" title="Facebook">
                    📘
                  </a>
                {/if}
                {#if config.instagram_url}
                  <a href={config.instagram_url} class="text-pink-400 hover:text-pink-300" title="Instagram">
                    📷
                  </a>
                {/if}
                {#if config.tiktok_url}
                  <a href={config.tiktok_url} class="text-purple-400 hover:text-purple-300" title="TikTok">
                    🎵
                  </a>
                {/if}
              </div>

              {#if config.terms_url || config.privacy_url}
                <div class="mt-4 space-y-1 text-xs text-gray-400">
                  {#if config.terms_url}
                    <div><a href={config.terms_url} class="hover:text-white">Términos y Condiciones</a></div>
                  {/if}
                  {#if config.privacy_url}
                    <div><a href={config.privacy_url} class="hover:text-white">Política de Privacidad</a></div>
                  {/if}
                </div>
              {/if}
            </div>
          </div>
        </div>
      </div>

      <!-- Color Palette -->
      <div>
        <h3 class="text-lg font-semibold text-gray-900 mb-4">Paleta de Colores</h3>
        <div class="flex space-x-4">
          <div class="text-center">
            <div
              class="w-16 h-16 rounded-lg border shadow-sm"
              style="background-color: {primaryColor}"
            ></div>
            <div class="text-xs text-gray-600 mt-2">Primario</div>
            <div class="text-xs font-mono text-gray-800">{primaryColor}</div>
          </div>

          <div class="text-center">
            <div
              class="w-16 h-16 rounded-lg border shadow-sm"
              style="background-color: {secondaryColor}"
            ></div>
            <div class="text-xs text-gray-600 mt-2">Secundario</div>
            <div class="text-xs font-mono text-gray-800">{secondaryColor}</div>
          </div>
        </div>
      </div>

      <!-- Info Summary -->
      <div class="bg-gray-50 rounded-lg p-4">
        <h3 class="font-semibold text-gray-900 mb-3">Resumen de Configuración</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div>
            <span class="text-gray-600">Empresa:</span> {config.nombre_empresa}
          </div>
          <div>
            <span class="text-gray-600">Moneda:</span> {config.moneda}
          </div>
          {#if config.telefono}
            <div>
              <span class="text-gray-600">Teléfono:</span> {config.telefono}
            </div>
          {/if}
          {#if config.correo}
            <div>
              <span class="text-gray-600">Email:</span> {config.correo}
            </div>
          {/if}
        </div>
      </div>
    </div>
  </Card>
{:else}
  <Card class="p-6 bg-white">
    <div class="text-center text-gray-500">
      <div class="text-4xl mb-4">⏳</div>
      <div>Cargando vista previa...</div>
    </div>
  </Card>
{/if}