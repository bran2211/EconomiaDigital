<script lang="ts">
  import { onMount } from 'svelte';
  import { configStore, configLoading, configError, loadConfig, updateConfig } from '../../lib/stores/configStore';
  import type { Configuracion } from '../../lib/api/config';
  import Card from '../ui/Card.svelte';
  import Button from '../ui/Button.svelte';
  import { notifications } from '../../lib/stores/notifications';
  import { API_BASE_URL } from '../../config/env';
  import Cookies from 'js-cookie';

  // Reactive configuration state
  $: config = $configStore;
  $: loading = $configLoading;
  $: error = $configError;

  // Form state
  let formData: any = {};
  let isSubmitting = false;
  let validationErrors: { [key: string]: string } = {};
  let hasUnsavedChanges = false;

  // Logo upload state
  let logoFile: File | null = null;
  let logoPreview: string | null = null;
  let isUploadingLogo = false;

  // Initialize form data when config loads
  $: if (config && Object.keys(formData).length === 0) {
    formData = {
      nombre_empresa: config.nombre_empresa || '',
      telefono: config.telefono || '',
      correo: config.correo || '',
      direccion: config.direccion || '',
      moneda: config.moneda || 'GTQ',
      facebook_url: config.facebook_url || '',
      instagram_url: config.instagram_url || '',
      tiktok_url: config.tiktok_url || '',
      terms_url: config.terms_url || '',
      privacy_url: config.privacy_url || ''
    };
    logoPreview = config.logo_url;
  }

  // Track unsaved changes
  $: if (config && Object.keys(formData).length > 0) {
    hasUnsavedChanges = JSON.stringify(formData) !== JSON.stringify({
      nombre_empresa: config.nombre_empresa || '',
      telefono: config.telefono || '',
      correo: config.correo || '',
      direccion: config.direccion || '',
      moneda: config.moneda || 'GTQ',
      facebook_url: config.facebook_url || '',
      instagram_url: config.instagram_url || '',
      tiktok_url: config.tiktok_url || '',
      terms_url: config.terms_url || '',
      privacy_url: config.privacy_url || ''
    }) || logoFile !== null;
  }

  // Available currencies
  const currencies = [
    { code: 'GTQ', name: 'Quetzal Guatemalteco (Q)', symbol: 'Q' },
    { code: 'USD', name: 'Dólar Estadounidense ($)', symbol: '$' },
    { code: 'EUR', name: 'Euro (€)', symbol: '€' },
    { code: 'MXN', name: 'Peso Mexicano ($)', symbol: '$' },
    { code: 'COP', name: 'Peso Colombiano ($)', symbol: '$' },
    { code: 'CRC', name: 'Colón Costarricense (₡)', symbol: '₡' }
  ];

  // Validation functions
  function validateEmail(email: string): boolean {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  }

  function validateUrl(url: string): boolean {
    if (!url.trim()) return true; // Optional fields
    try {
      new URL(url);
      return true;
    } catch {
      return false;
    }
  }

  function validatePhone(phone: string): boolean {
    if (!phone.trim()) return true; // Optional
    const phoneRegex = /^[\+]?[0-9\s\-\(\)]+$/;
    return phoneRegex.test(phone) && phone.replace(/\D/g, '').length >= 7;
  }

  // Logo upload handling
  function handleLogoSelect(event: Event) {
    const target = event.target as HTMLInputElement;
    const file = target.files?.[0];

    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
      validationErrors.logo = 'Solo se permiten archivos de imagen';
      return;
    }

    // Validate file size (max 5MB)
    if (file.size > 5 * 1024 * 1024) {
      validationErrors.logo = 'El archivo no debe superar 5MB';
      return;
    }

    logoFile = file;
    delete validationErrors.logo;

    // Create preview
    const reader = new FileReader();
    reader.onload = (e) => {
      logoPreview = e.target?.result as string;
    };
    reader.readAsDataURL(file);
  }

  function removeLogoFile() {
    logoFile = null;
    logoPreview = config?.logo_url || null;

    // Reset file input
    const fileInput = document.getElementById('logo-input') as HTMLInputElement;
    if (fileInput) {
      fileInput.value = '';
    }
  }

  // Upload logo to S3
  async function uploadLogoToS3(): Promise<string | null> {
    if (!logoFile) return null;

    try {
      isUploadingLogo = true;

      const uploadFormData = new FormData();
      uploadFormData.append('logo', logoFile);

      // Get auth token
      const token = Cookies.get('access_token');

      const response = await fetch(`${API_BASE_URL}/configuraciones/upload-logo`, {
        method: 'POST',
        headers: {
          ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: uploadFormData
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(`Error uploading logo: ${errorData.detail || response.statusText}`);
      }

      const result = await response.json();
      return result.logo_url;

    } catch (error) {
      console.error('Error uploading logo:', error);
      throw error;
    } finally {
      isUploadingLogo = false;
    }
  }

  // Form validation
  function validateForm(): boolean {
    validationErrors = {};

    // Required fields
    if (!formData.nombre_empresa?.trim()) {
      validationErrors.nombre_empresa = 'El nombre de la empresa es requerido';
    }

    // Email validation
    if (formData.correo && !validateEmail(formData.correo)) {
      validationErrors.correo = 'Formato de email inválido';
    }

    // Phone validation
    if (formData.telefono && !validatePhone(formData.telefono)) {
      validationErrors.telefono = 'Formato de teléfono inválido';
    }

    // URL validations
    if (formData.facebook_url && !validateUrl(formData.facebook_url)) {
      validationErrors.facebook_url = 'URL de Facebook inválida';
    }
    if (formData.instagram_url && !validateUrl(formData.instagram_url)) {
      validationErrors.instagram_url = 'URL de Instagram inválida';
    }
    if (formData.tiktok_url && !validateUrl(formData.tiktok_url)) {
      validationErrors.tiktok_url = 'URL de TikTok inválida';
    }
    if (formData.terms_url && !validateUrl(formData.terms_url)) {
      validationErrors.terms_url = 'URL de términos inválida';
    }
    if (formData.privacy_url && !validateUrl(formData.privacy_url)) {
      validationErrors.privacy_url = 'URL de privacidad inválida';
    }

    return Object.keys(validationErrors).length === 0;
  }

  // Handle form submission
  async function handleSubmit() {
    if (!validateForm()) {
      notifications.add({
        type: 'error',
        title: 'Error de Validación',
        message: 'Por favor corrige los errores en el formulario',
        duration: 5000
      });
      return;
    }

    try {
      isSubmitting = true;

      // Upload logo if file selected
      let logoUrl = null;
      if (logoFile) {
        logoUrl = await uploadLogoToS3();
      }

      // Prepare data for submission (remove empty strings)
      const submitData: any = {};
      for (const [key, value] of Object.entries(formData)) {
        if (typeof value === 'string' && value.trim() === '') {
          submitData[key] = null;
        } else {
          submitData[key] = value;
        }
      }

      // Add logo URL if uploaded
      if (logoUrl) {
        submitData.logo_url = logoUrl;
      }

      await updateConfig(submitData);

      // Reset logo file state after successful save
      logoFile = null;
      const fileInput = document.getElementById('logo-input') as HTMLInputElement;
      if (fileInput) {
        fileInput.value = '';
      }

      notifications.add({
        type: 'success',
        title: 'Configuración Guardada',
        message: 'Los cambios se han guardado exitosamente',
        duration: 3000
      });

      // Dispatch save event for parent components
      if (typeof document !== 'undefined') {
        document.dispatchEvent(new CustomEvent('configSaved'));
      }

    } catch (error) {
      console.error('Error saving config:', error);
      notifications.add({
        type: 'error',
        title: 'Error al Guardar',
        message: 'No se pudieron guardar los cambios. Inténtalo de nuevo.',
        duration: 5000
      });
    } finally {
      isSubmitting = false;
    }
  }

  // Handle form reset
  function handleReset() {
    if (!config) return;

    formData = {
      nombre_empresa: config.nombre_empresa || '',
      telefono: config.telefono || '',
      correo: config.correo || '',
      direccion: config.direccion || '',
      moneda: config.moneda || 'GTQ',
      facebook_url: config.facebook_url || '',
      instagram_url: config.instagram_url || '',
      tiktok_url: config.tiktok_url || '',
      terms_url: config.terms_url || '',
      privacy_url: config.privacy_url || ''
    };

    // Reset logo
    logoFile = null;
    logoPreview = config.logo_url;
    const fileInput = document.getElementById('logo-input') as HTMLInputElement;
    if (fileInput) {
      fileInput.value = '';
    }

    validationErrors = {};

    notifications.add({
      type: 'info',
      title: 'Formulario Restablecido',
      message: 'Los campos han sido restablecidos a sus valores originales',
      duration: 2000
    });
  }

  // Load config on mount
  onMount(() => {
    if (!config) {
      loadConfig();
    }
  });
</script>

<div class="space-y-8">
  <!-- Header -->
  <div class="flex items-center justify-between">
    <div>
      <h2 class="text-2xl font-bold text-gray-900">Configuración del Sistema</h2>
      <p class="text-gray-600 mt-1">Personaliza la información de tu empresa y tienda</p>
    </div>

    <div class="flex items-center space-x-2">
      {#if hasUnsavedChanges}
        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
          <span class="w-2 h-2 bg-amber-400 rounded-full mr-1.5 animate-pulse"></span>
          Cambios sin guardar
        </span>
      {/if}

      {#if loading}
        <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
          <span class="w-2 h-2 bg-blue-400 rounded-full mr-1.5 animate-pulse"></span>
          Guardando...
        </span>
      {/if}
    </div>
  </div>

  {#if error}
    <Card class="p-4 bg-red-50 border-red-200">
      <div class="flex items-center">
        <span class="text-red-500 text-xl mr-3">⚠️</span>
        <div>
          <h3 class="text-red-800 font-semibold">Error de Configuración</h3>
          <p class="text-red-700 text-sm">{error}</p>
        </div>
      </div>
    </Card>
  {/if}

  <!-- Logo Upload Section -->
  <Card class="p-6">
    <div class="flex items-center mb-6">
      <span class="text-2xl mr-3">🖼️</span>
      <h3 class="text-xl font-semibold text-gray-900">Logo de la Empresa</h3>
    </div>

    <div class="flex items-start space-x-6">
      <!-- Current Logo Preview -->
      <div class="flex-shrink-0">
        <div class="w-32 h-32 border-2 border-dashed border-gray-300 rounded-lg flex items-center justify-center bg-gray-50">
          {#if logoPreview}
            <img
              src={logoPreview}
              alt="Logo preview"
              class="max-w-full max-h-full object-contain rounded"
            />
          {:else}
            <div class="text-center text-gray-400">
              <span class="text-3xl block">🏢</span>
              <span class="text-sm">Sin logo</span>
            </div>
          {/if}
        </div>
      </div>

      <!-- Upload Controls -->
      <div class="flex-1">
        <div class="mb-4">
          <label for="logo-input" class="block text-sm font-medium text-gray-700 mb-2">
            Subir Nuevo Logo
          </label>
          <input
            id="logo-input"
            type="file"
            accept="image/*"
            on:change={handleLogoSelect}
            class="w-full px-3 py-2 border border-gray-300 rounded-md text-sm
                   file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0
                   file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700
                   hover:file:bg-blue-100"
          />
          {#if validationErrors.logo}
            <p class="text-red-600 text-sm mt-1">{validationErrors.logo}</p>
          {/if}
        </div>

        <div class="text-sm text-gray-500 space-y-1">
          <p>• Formatos admitidos: JPG, PNG, GIF, SVG</p>
          <p>• Tamaño máximo: 5MB</p>
          <p>• Dimensiones recomendadas: 200x200px</p>
        </div>

        {#if logoFile}
          <div class="mt-4">
            <Button
              variant="outline"
              size="sm"
              on:click={removeLogoFile}
              disabled={isUploadingLogo}
            >
              🗑️ Quitar Archivo
            </Button>
          </div>
        {/if}
      </div>
    </div>
  </Card>

  <!-- Company Information -->
  <Card class="p-6">
    <div class="flex items-center mb-6">
      <span class="text-2xl mr-3">🏢</span>
      <h3 class="text-xl font-semibold text-gray-900">Información de la Empresa</h3>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
      <!-- Company Name -->
      <div class="md:col-span-2">
        <label for="nombre_empresa" class="block text-sm font-medium text-gray-700 mb-2">
          Nombre de la Empresa *
        </label>
        <input
          id="nombre_empresa"
          type="text"
          bind:value={formData.nombre_empresa}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.nombre_empresa ? 'border-red-300 bg-red-50' : ''}"
          placeholder="CompraFácil INSSA"
          required
        />
        {#if validationErrors.nombre_empresa}
          <p class="text-red-600 text-sm mt-1">{validationErrors.nombre_empresa}</p>
        {/if}
      </div>

      <!-- Phone -->
      <div>
        <label for="telefono" class="block text-sm font-medium text-gray-700 mb-2">
          Teléfono
        </label>
        <input
          id="telefono"
          type="tel"
          bind:value={formData.telefono}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.telefono ? 'border-red-300 bg-red-50' : ''}"
          placeholder="+502 2222-3333"
        />
        {#if validationErrors.telefono}
          <p class="text-red-600 text-sm mt-1">{validationErrors.telefono}</p>
        {/if}
      </div>

      <!-- Email -->
      <div>
        <label for="correo" class="block text-sm font-medium text-gray-700 mb-2">
          Correo Electrónico
        </label>
        <input
          id="correo"
          type="email"
          bind:value={formData.correo}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.correo ? 'border-red-300 bg-red-50' : ''}"
          placeholder="info@comprafacil.com.gt"
        />
        {#if validationErrors.correo}
          <p class="text-red-600 text-sm mt-1">{validationErrors.correo}</p>
        {/if}
      </div>

      <!-- Address -->
      <div class="md:col-span-2">
        <label for="direccion" class="block text-sm font-medium text-gray-700 mb-2">
          Dirección
        </label>
        <textarea
          id="direccion"
          bind:value={formData.direccion}
          rows="2"
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          placeholder="Guatemala, Guatemala"
        ></textarea>
      </div>

      <!-- Currency -->
      <div>
        <label for="moneda" class="block text-sm font-medium text-gray-700 mb-2">
          Moneda
        </label>
        <select
          id="moneda"
          bind:value={formData.moneda}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
          {#each currencies as currency}
            <option value={currency.code}>
              {currency.name}
            </option>
          {/each}
        </select>
      </div>
    </div>
  </Card>

  <!-- Social Media -->
  <Card class="p-6">
    <div class="flex items-center mb-6">
      <span class="text-2xl mr-3">📱</span>
      <h3 class="text-xl font-semibold text-gray-900">Redes Sociales</h3>
    </div>

    <div class="space-y-4">
      <!-- Facebook -->
      <div>
        <label for="facebook_url" class="block text-sm font-medium text-gray-700 mb-2">
          📘 Facebook
        </label>
        <input
          id="facebook_url"
          type="url"
          bind:value={formData.facebook_url}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.facebook_url ? 'border-red-300 bg-red-50' : ''}"
          placeholder="https://facebook.com/comprafacil"
        />
        {#if validationErrors.facebook_url}
          <p class="text-red-600 text-sm mt-1">{validationErrors.facebook_url}</p>
        {/if}
      </div>

      <!-- Instagram -->
      <div>
        <label for="instagram_url" class="block text-sm font-medium text-gray-700 mb-2">
          📷 Instagram
        </label>
        <input
          id="instagram_url"
          type="url"
          bind:value={formData.instagram_url}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.instagram_url ? 'border-red-300 bg-red-50' : ''}"
          placeholder="https://instagram.com/comprafacil"
        />
        {#if validationErrors.instagram_url}
          <p class="text-red-600 text-sm mt-1">{validationErrors.instagram_url}</p>
        {/if}
      </div>

      <!-- TikTok -->
      <div>
        <label for="tiktok_url" class="block text-sm font-medium text-gray-700 mb-2">
          🎵 TikTok
        </label>
        <input
          id="tiktok_url"
          type="url"
          bind:value={formData.tiktok_url}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.tiktok_url ? 'border-red-300 bg-red-50' : ''}"
          placeholder="https://tiktok.com/@comprafacil"
        />
        {#if validationErrors.tiktok_url}
          <p class="text-red-600 text-sm mt-1">{validationErrors.tiktok_url}</p>
        {/if}
      </div>
    </div>
  </Card>

  <!-- Legal Links -->
  <Card class="p-6">
    <div class="flex items-center mb-6">
      <span class="text-2xl mr-3">📋</span>
      <h3 class="text-xl font-semibold text-gray-900">Enlaces Legales</h3>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
      <!-- Terms -->
      <div>
        <label for="terms_url" class="block text-sm font-medium text-gray-700 mb-2">
          📋 Términos y Condiciones
        </label>
        <input
          id="terms_url"
          type="url"
          bind:value={formData.terms_url}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.terms_url ? 'border-red-300 bg-red-50' : ''}"
          placeholder="https://comprafacil.com.gt/terminos"
        />
        {#if validationErrors.terms_url}
          <p class="text-red-600 text-sm mt-1">{validationErrors.terms_url}</p>
        {/if}
      </div>

      <!-- Privacy -->
      <div>
        <label for="privacy_url" class="block text-sm font-medium text-gray-700 mb-2">
          🔒 Política de Privacidad
        </label>
        <input
          id="privacy_url"
          type="url"
          bind:value={formData.privacy_url}
          class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent
                 {validationErrors.privacy_url ? 'border-red-300 bg-red-50' : ''}"
          placeholder="https://comprafacil.com.gt/privacidad"
        />
        {#if validationErrors.privacy_url}
          <p class="text-red-600 text-sm mt-1">{validationErrors.privacy_url}</p>
        {/if}
      </div>
    </div>
  </Card>

  <!-- Form Actions -->
  <Card class="p-6">
    <div class="flex items-center justify-between">
      <div class="text-sm text-gray-500">
        {#if hasUnsavedChanges}
          <span class="flex items-center">
            <span class="w-2 h-2 bg-amber-400 rounded-full mr-2 animate-pulse"></span>
            Tienes cambios sin guardar
          </span>
        {:else}
          <span class="flex items-center">
            <span class="w-2 h-2 bg-green-400 rounded-full mr-2"></span>
            Todos los cambios guardados
          </span>
        {/if}
      </div>

      <div class="flex space-x-3">
        <Button
          variant="outline"
          on:click={handleReset}
          disabled={isSubmitting || loading || isUploadingLogo}
          data-reset-config
        >
          ↺ Resetear
        </Button>

        <Button
          on:click={handleSubmit}
          disabled={isSubmitting || loading || isUploadingLogo}
          data-save-config
          class={isSubmitting || isUploadingLogo ? 'loading' : ''}
        >
          {#if isSubmitting || isUploadingLogo}
            ⏳ Guardando...
          {:else}
            💾 Guardar Cambios
          {/if}
        </Button>
      </div>
    </div>
  </Card>
</div>
