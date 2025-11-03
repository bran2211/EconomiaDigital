<script lang="ts">
  import { authStore } from '../lib/stores/auth';
  import { authAPI } from '../lib/api/auth';
  import { notifications } from '../lib/stores/notifications';
  import { Eye, EyeOff, Lock, User, Loader2 } from 'lucide-svelte';

  let login: string = '';
  let password: string = '';
  let rememberMe: boolean = false;
  let showPassword: boolean = false;
  let isSubmitting: boolean = false;
  let loginError: string = '';

  const handleSubmit = async () => {
    if (!login.trim() || !password.trim()) {
      loginError = 'Por favor, completa todos los campos';
      return;
    }

    isSubmitting = true;
    loginError = '';
    authStore.clearError();

    try {
      const response = await authAPI.login({ login: login.trim(), password });
      
      // Store auth data
      authStore.login(response.user, response.tokens, rememberMe);
      
      // Show success notification
      notifications.add({
        type: 'success',
        title: '¡Bienvenido!',
        message: `Hola ${response.user.first_name}`,
        duration: 3000
      });

      // Clear form
      login = '';
      password = '';
      rememberMe = false;
      showPassword = false;

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Error de conexión';
      loginError = errorMessage;
      
      notifications.add({
        type: 'error',
        title: 'Error de autenticación',
        message: errorMessage,
        duration: 5000
      });
    } finally {
      isSubmitting = false;
    }
  };

  const handleKeyPress = (event: KeyboardEvent) => {
    if (event.key === 'Enter') {
      handleSubmit();
    }
  };
</script>

<!-- Backdrop with background image -->
<div class="fixed inset-0 bg-cover bg-center bg-no-repeat flex items-center justify-center p-4 z-50" style="background-image: url('/images/login-background.svg')">
  <!-- Overlay for better readability -->
  <div class="absolute inset-0 bg-gradient-to-br from-slate-900/20 via-slate-800/10 to-slate-900/20"></div>
  <!-- Modal -->
  <div class="relative bg-white rounded-2xl shadow-2xl w-full max-w-md transform transition-all z-10">
    <!-- Header -->
    <div class="bg-gradient-to-r from-primary-600 to-primary-700 rounded-t-2xl p-8 text-center">
      <div class="w-20 h-20 bg-white bg-opacity-20 rounded-full flex items-center justify-center mx-auto mb-4">
        <Lock class="w-10 h-10 text-white" />
      </div>
      <h2 class="text-2xl font-bold text-white mb-2">Iniciar Sesión</h2>
      <p class="text-primary-100">Accede a tu cuenta de CompraFácil</p>
    </div>

    <!-- Form -->
    <div class="p-8">
      <form on:submit|preventDefault={handleSubmit} class="space-y-6">
        <!-- Login Input -->
        <div>
          <label for="login" class="block text-sm font-medium text-gray-700 mb-2">
            Email o Usuario
          </label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <User class="h-5 w-5 text-gray-400" />
            </div>
            <input
              id="login"
              type="text"
              bind:value={login}
              on:keypress={handleKeyPress}
              placeholder="tu@email.com o usuario"
              class="block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-xl shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-colors"
              disabled={isSubmitting}
              required
            />
          </div>
        </div>

        <!-- Password Input -->
        <div>
          <label for="password" class="block text-sm font-medium text-gray-700 mb-2">
            Contraseña
          </label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Lock class="h-5 w-5 text-gray-400" />
            </div>
{#if showPassword}
            <input
              id="password"
              type="text"
              bind:value={password}
              on:keypress={handleKeyPress}
              placeholder="Tu contraseña"
              class="block w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-colors"
              disabled={isSubmitting}
              required
            />
            {:else}
            <input
              id="password"
              type="password"
              bind:value={password}
              on:keypress={handleKeyPress}
              placeholder="Tu contraseña"
              class="block w-full pl-10 pr-12 py-3 border border-gray-300 rounded-xl shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-colors"
              disabled={isSubmitting}
              required
            />
            {/if}
            <button
              type="button"
              class="absolute inset-y-0 right-0 pr-3 flex items-center"
              on:click={() => showPassword = !showPassword}
              disabled={isSubmitting}
            >
              {#if showPassword}
                <EyeOff class="h-5 w-5 text-gray-400 hover:text-gray-600 transition-colors" />
              {:else}
                <Eye class="h-5 w-5 text-gray-400 hover:text-gray-600 transition-colors" />
              {/if}
            </button>
          </div>
        </div>

        <!-- Remember Me -->
        <div class="flex items-center justify-between">
          <label class="flex items-center">
            <input
              type="checkbox"
              bind:checked={rememberMe}
              class="rounded border-gray-300 text-primary-600 shadow-sm focus:border-primary-300 focus:ring focus:ring-primary-200 focus:ring-opacity-50"
              disabled={isSubmitting}
            />
            <span class="ml-2 text-sm text-gray-700">Mantener sesión iniciada</span>
          </label>
        </div>

        <!-- Error Message -->
        {#if loginError}
          <div class="rounded-lg bg-red-50 border border-red-200 p-4">
            <div class="flex">
              <div class="ml-3">
                <h3 class="text-sm font-medium text-red-800">
                  Error de autenticación
                </h3>
                <div class="mt-1 text-sm text-red-700">
                  {loginError}
                </div>
              </div>
            </div>
          </div>
        {/if}

        <!-- Submit Button -->
        <button
          type="submit"
          disabled={isSubmitting || !login.trim() || !password.trim()}
          class="w-full flex justify-center items-center py-3 px-4 border border-transparent rounded-xl shadow-sm text-sm font-medium text-white bg-gradient-to-r from-primary-600 to-primary-700 hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 transform hover:scale-[1.02]"
        >
          {#if isSubmitting}
            <Loader2 class="animate-spin h-5 w-5 mr-2" />
            Iniciando sesión...
          {:else}
            Iniciar Sesión
          {/if}
        </button>
      </form>

      <!-- Footer -->
      <div class="mt-8 text-center">
        <p class="text-xs text-gray-500">
          Al iniciar sesión, aceptas nuestros términos de uso y política de privacidad.
        </p>
      </div>
    </div>
  </div>
</div>

<style>
  /* Custom focus styles for better accessibility */
  input:focus {
    @apply ring-2 ring-primary-500 border-transparent;
  }
  
  button:focus {
    @apply ring-2 ring-offset-2 ring-primary-500;
  }

  /* Smooth transitions */
  * {
    transition-property: all;
    transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    transition-duration: 150ms;
  }
</style>