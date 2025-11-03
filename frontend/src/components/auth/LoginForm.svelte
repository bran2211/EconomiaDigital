<script>
  import { createEventDispatcher } from 'svelte';
  import { API_BASE_URL } from '../../config/env';

  const dispatch = createEventDispatcher();

  let formData = {
    email: '',
    password: ''
  };

  let errors = {};
  let loading = false;
  let showPassword = false;

  function validateForm() {
    errors = {};

    if (!formData.email.trim()) {
      errors.email = 'El email es requerido';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      errors.email = 'El email no es válido';
    }

    if (!formData.password) {
      errors.password = 'La contraseña es requerida';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;

    try {
      const response = await fetch(`${API_BASE_URL}/auth/cliente/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          email: formData.email,
          password: formData.password
        })
      });

      const result = await response.json();

      if (response.ok) {
        // Guardar el token y datos del cliente
        localStorage.setItem('clienteToken', result.access_token);
        localStorage.setItem('clienteData', JSON.stringify(result.cliente));

        dispatch('success', {
          message: 'Inicio de sesión exitoso',
          data: result
        });
      } else {
        dispatch('error', {
          message: result.detail || 'Error al iniciar sesión'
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
</script>

<div class="max-w-md mx-auto bg-white rounded-lg shadow-md p-6">
  <h2 class="text-2xl font-bold text-gray-900 mb-6 text-center">Iniciar Sesión</h2>

  <form on:submit|preventDefault={handleSubmit} class="space-y-4">
    <!-- Email -->
    <div>
      <label for="email" class="block text-sm font-medium text-gray-700 mb-1">
        Email
      </label>
      <input
        type="email"
        id="email"
        bind:value={formData.email}
        class="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        class:border-red-500={errors.email}
        placeholder="tu@email.com"
        disabled={loading}
        autocomplete="email"
      />
      {#if errors.email}
        <p class="text-red-500 text-xs mt-1">{errors.email}</p>
      {/if}
    </div>

    <!-- Contraseña -->
    <div>
      <label for="password" class="block text-sm font-medium text-gray-700 mb-1">
        Contraseña
      </label>
      <div class="relative">
        {#if showPassword}
          <input
            type="text"
            id="password"
            bind:value={formData.password}
            class="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            class:border-red-500={errors.password}
            placeholder="Tu contraseña"
            disabled={loading}
            autocomplete="current-password"
          />
        {:else}
          <input
            type="password"
            id="password"
            bind:value={formData.password}
            class="w-full px-3 py-2 pr-10 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            class:border-red-500={errors.password}
            placeholder="Tu contraseña"
            disabled={loading}
            autocomplete="current-password"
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

    <!-- Botón de Login -->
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
          Iniciando sesión...
        </div>
      {:else}
        Iniciar Sesión
      {/if}
    </button>
  </form>

  <div class="mt-4 text-center">
    <button
      class="text-sm text-blue-600 hover:text-blue-500"
      on:click={() => dispatch('forgot-password')}
      disabled={loading}
    >
      ¿Olvidaste tu contraseña?
    </button>
  </div>

  <div class="mt-6 text-center">
    <p class="text-sm text-gray-600">
      ¿No tienes cuenta?
      <button
        class="text-blue-600 hover:text-blue-500 font-medium"
        on:click={() => dispatch('switch-to-register')}
        disabled={loading}
      >
        Regístrate
      </button>
    </p>
  </div>
</div>
