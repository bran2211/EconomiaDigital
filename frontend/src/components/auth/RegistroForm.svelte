<script>
  import { createEventDispatcher } from 'svelte';
  import { API_BASE_URL } from '../../config/env';

  const dispatch = createEventDispatcher();

  let formData = {
    nombres: '',
    apellidos: '',
    email: '',
    telefono: '',
    direccion: '',
    password: '',
    confirmPassword: ''
  };

  let errors = {};
  let loading = false;
  let showPassword = false;
  let showConfirmPassword = false;

  function validateForm() {
    errors = {};

    if (!formData.nombres.trim()) {
      errors.nombres = 'Los nombres son requeridos';
    }

    if (!formData.apellidos.trim()) {
      errors.apellidos = 'Los apellidos son requeridos';
    }

    if (!formData.email.trim()) {
      errors.email = 'El email es requerido';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = 'El email no es válido';
    }

    if (!formData.telefono.trim()) {
      errors.telefono = 'El teléfono es requerido';
    }

    if (!formData.direccion.trim()) {
      errors.direccion = 'La dirección es requerida';
    }

    if (!formData.password) {
      errors.password = 'La contraseña es requerida';
    } else if (formData.password.length < 8) {
      errors.password = 'La contraseña debe tener al menos 8 caracteres';
    }

    if (!formData.confirmPassword) {
      errors.confirmPassword = 'Confirma tu contraseña';
    } else if (formData.password !== formData.confirmPassword) {
      errors.confirmPassword = 'Las contraseñas no coinciden';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;

    try {
      const response = await fetch(`${API_BASE_URL}/auth/cliente/register`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          nombres: formData.nombres,
          apellidos: formData.apellidos,
          email: formData.email,
          telefono: formData.telefono,
          password: formData.password
        })
      });

      const result = await response.json();

      if (response.ok) {
        dispatch('success', {
          message: 'Registro exitoso. Se ha enviado un email de verificación.',
          data: result
        });
      } else {
        dispatch('error', {
          message: result.detail || 'Error al registrarse'
        });
      }
    } catch (error) {
      dispatch('error', {
        message: 'Error de conexión. Intenta nuevamente.'
      });
    } finally {
      loading = false;
    }
  }

  function togglePasswordVisibility() {
    showPassword = !showPassword;
  }

  function toggleConfirmPasswordVisibility() {
    showConfirmPassword = !showConfirmPassword;
  }
</script>

<div class="max-w-md mx-auto bg-white rounded-lg shadow-md p-6">
  <h2 class="text-2xl font-bold text-gray-900 mb-6 text-center">Crear Cuenta</h2>

  <form on:submit|preventDefault={handleSubmit} class="space-y-4">
    <!-- Nombres -->
    <div>
      <label for="nombres" class="block text-sm font-medium text-gray-700 mb-1">
        Nombres *
      </label>
      <input
        type="text"
        id="nombres"
        bind:value={formData.nombres}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        class:border-red-500={errors.nombres}
        placeholder="Ingresa tus nombres"
        disabled={loading}
      />
      {#if errors.nombres}
        <p class="text-red-500 text-xs mt-1">{errors.nombres}</p>
      {/if}
    </div>

    <!-- Apellidos -->
    <div>
      <label for="apellidos" class="block text-sm font-medium text-gray-700 mb-1">
        Apellidos *
      </label>
      <input
        type="text"
        id="apellidos"
        bind:value={formData.apellidos}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        class:border-red-500={errors.apellidos}
        placeholder="Ingresa tus apellidos"
        disabled={loading}
      />
      {#if errors.apellidos}
        <p class="text-red-500 text-xs mt-1">{errors.apellidos}</p>
      {/if}
    </div>

    <!-- Email -->
    <div>
      <label for="email" class="block text-sm font-medium text-gray-700 mb-1">
        Email *
      </label>
      <input
        type="email"
        id="email"
        bind:value={formData.email}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        class:border-red-500={errors.email}
        placeholder="tu@email.com"
        disabled={loading}
      />
      {#if errors.email}
        <p class="text-red-500 text-xs mt-1">{errors.email}</p>
      {/if}
    </div>

    <!-- Teléfono -->
    <div>
      <label for="telefono" class="block text-sm font-medium text-gray-700 mb-1">
        Teléfono *
      </label>
      <input
        type="tel"
        id="telefono"
        bind:value={formData.telefono}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        class:border-red-500={errors.telefono}
        placeholder="123-456-7890"
        disabled={loading}
      />
      {#if errors.telefono}
        <p class="text-red-500 text-xs mt-1">{errors.telefono}</p>
      {/if}
    </div>

    <!-- Dirección -->
    <div>
      <label for="direccion" class="block text-sm font-medium text-gray-700 mb-1">
        Dirección *
      </label>
      <textarea
        id="direccion"
        bind:value={formData.direccion}
        rows="2"
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
        class:border-red-500={errors.direccion}
        placeholder="Tu dirección completa"
        disabled={loading}
      ></textarea>
      {#if errors.direccion}
        <p class="text-red-500 text-xs mt-1">{errors.direccion}</p>
      {/if}
    </div>

    <!-- Contraseña -->
    <div>
      <label for="password" class="block text-sm font-medium text-gray-700 mb-1">
        Contraseña *
      </label>
      <div class="relative">
        {#if showPassword}
          <input
            type="text"
            id="password"
            bind:value={formData.password}
            class="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            class:border-red-500={errors.password}
            placeholder="Mínimo 8 caracteres"
            disabled={loading}
          />
        {:else}
          <input
            type="password"
            id="password"
            bind:value={formData.password}
            class="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            class:border-red-500={errors.password}
            placeholder="Mínimo 8 caracteres"
            disabled={loading}
          />
        {/if}
        <button
          type="button"
          class="absolute inset-y-0 right-0 pr-3 flex items-center"
          on:click={togglePasswordVisibility}
          disabled={loading}
        >
          {#if showPassword}
            <svg class="h-4 w-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.878 9.878L12 12m-2.122-2.122L7.76 7.76m0 0L5.64 5.64m0 0L12 12m-6.36-6.36L12 12" />
            </svg>
          {:else}
            <svg class="h-4 w-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
          {/if}
        </button>
      </div>
      {#if errors.password}
        <p class="text-red-500 text-xs mt-1">{errors.password}</p>
      {/if}
    </div>

    <!-- Confirmar Contraseña -->
    <div>
      <label for="confirmPassword" class="block text-sm font-medium text-gray-700 mb-1">
        Confirmar Contraseña *
      </label>
      <div class="relative">
        {#if showConfirmPassword}
          <input
            type="text"
            id="confirmPassword"
            bind:value={formData.confirmPassword}
            class="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            class:border-red-500={errors.confirmPassword}
            placeholder="Repite tu contraseña"
            disabled={loading}
          />
        {:else}
          <input
            type="password"
            id="confirmPassword"
            bind:value={formData.confirmPassword}
            class="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            class:border-red-500={errors.confirmPassword}
            placeholder="Repite tu contraseña"
            disabled={loading}
          />
        {/if}
        <button
          type="button"
          class="absolute inset-y-0 right-0 pr-3 flex items-center"
          on:click={toggleConfirmPasswordVisibility}
          disabled={loading}
        >
          {#if showConfirmPassword}
            <svg class="h-4 w-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.878 9.878L12 12m-2.122-2.122L7.76 7.76m0 0L5.64 5.64m0 0L12 12m-6.36-6.36L12 12" />
            </svg>
          {:else}
            <svg class="h-4 w-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
          {/if}
        </button>
      </div>
      {#if errors.confirmPassword}
        <p class="text-red-500 text-xs mt-1">{errors.confirmPassword}</p>
      {/if}
    </div>

    <!-- Botón de Registro -->
    <button
      type="submit"
      disabled={loading}
      class="w-full bg-blue-600 text-white py-2 px-4 rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
    >
      {#if loading}
        <div class="flex items-center justify-center">
          <svg class="animate-spin -ml-1 mr-3 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
          Registrando...
        </div>
      {:else}
        Crear Cuenta
      {/if}
    </button>
  </form>

  <div class="mt-6 text-center">
    <p class="text-sm text-gray-600">
      ¿Ya tienes cuenta?
      <button
        class="text-blue-600 hover:text-blue-500 font-medium"
        on:click={() => dispatch('switch-to-login')}
        disabled={loading}
      >
        Inicia sesión
      </button>
    </p>
  </div>
</div>
