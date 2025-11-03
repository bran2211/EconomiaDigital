<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, User, Mail, Phone, Shield, Eye, EyeOff } from 'lucide-svelte';
  import { usersAPI, type UserCreate } from '../lib/api/users';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  const dispatch = createEventDispatcher();

  let loading = false;
  let showPassword = false;
  let showConfirmPassword = false;

  // Form data
  let formData: UserCreate & { confirm_password: string } = {
    email: '',
    username: '',
    password: '',
    confirm_password: '',
    first_name: '',
    last_name: '',
    phone: '',
    role: 'sales'
  };

  // Validation errors
  let errors: Record<string, string> = {};

  const roleOptions = [
    { value: 'admin', label: 'Administrador' },
    { value: 'manager', label: 'Gerente' },
    { value: 'sales', label: 'Ventas' }
  ];

  function validateForm() {
    errors = {};

    // Email validation
    if (!formData.email) {
      errors.email = 'El email es obligatorio';
    } else if (!/\S+@\S+\.\S+/.test(formData.email)) {
      errors.email = 'El email no es válido';
    }

    // Username validation
    if (!formData.username) {
      errors.username = 'El nombre de usuario es obligatorio';
    } else if (formData.username.length < 3) {
      errors.username = 'El nombre de usuario debe tener al menos 3 caracteres';
    }

    // Password validation
    if (!formData.password) {
      errors.password = 'La contraseña es obligatoria';
    } else if (formData.password.length < 8) {
      errors.password = 'La contraseña debe tener al menos 8 caracteres';
    } else if (!/[A-Z]/.test(formData.password)) {
      errors.password = 'La contraseña debe contener al menos una mayúscula';
    } else if (!/[a-z]/.test(formData.password)) {
      errors.password = 'La contraseña debe contener al menos una minúscula';
    } else if (!/\d/.test(formData.password)) {
      errors.password = 'La contraseña debe contener al menos un número';
    }

    // Confirm password validation
    if (!formData.confirm_password) {
      errors.confirm_password = 'Confirma la contraseña';
    } else if (formData.password !== formData.confirm_password) {
      errors.confirm_password = 'Las contraseñas no coinciden';
    }

    // Name validation
    if (!formData.first_name) {
      errors.first_name = 'El nombre es obligatorio';
    }

    if (!formData.last_name) {
      errors.last_name = 'El apellido es obligatorio';
    }

    // Phone validation for Guatemala (optional but if provided should be valid)
    if (formData.phone && !/^\+502\s?\d{4}-?\d{4}$/.test(formData.phone)) {
      errors.phone = 'El teléfono debe tener formato guatemalteco: +502 0000-0000';
    }

    return Object.keys(errors).length === 0;
  }

  async function handleSubmit() {
    if (!validateForm()) {
      return;
    }

    loading = true;
    try {
      const { confirm_password, ...createData } = formData;
      await usersAPI.createUser(createData);
      
      notifications.add({
        type: 'success',
        title: 'Usuario creado',
        message: `El usuario ${formData.username} ha sido creado exitosamente`,
        duration: 3000
      });
      
      dispatch('created');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al crear usuario',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  }

  function handleClose() {
    dispatch('close');
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleClose();
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      handleClose();
    }
  }

  function togglePasswordVisibility() {
    showPassword = !showPassword;
  }

  function toggleConfirmPasswordVisibility() {
    showConfirmPassword = !showConfirmPassword;
  }
</script>

<svelte:window on:keydown={handleKeydown} />

<div 
  class="fixed inset-0 z-50 overflow-y-auto"
  on:click={handleBackdropClick}
  role="dialog"
  aria-modal="true"
  aria-labelledby="modal-title"
>
  <div class="flex items-center justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
    <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

    <!-- This element is to trick the browser into centering the modal contents. -->
    <span class="hidden sm:inline-block sm:align-middle sm:h-screen" aria-hidden="true">&#8203;</span>

    <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full">
      <!-- Header -->
      <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg leading-6 font-medium text-gray-900" id="modal-title">
            Crear Nuevo Usuario
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- Form -->
        <form on:submit|preventDefault={handleSubmit} class="space-y-4">
          <!-- Email -->
          <div>
            <label for="email" class="block text-sm font-medium text-gray-700 mb-1">
              Email *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Mail class="h-4 w-4 text-gray-400" />
              </div>
              <input
                id="email"
                bind:value={formData.email}
                type="email"
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.email ? 'border-red-300' : ''}"
                placeholder="usuario@ejemplo.com"
              />
            </div>
            {#if errors.email}
              <p class="mt-1 text-sm text-red-600">{errors.email}</p>
            {/if}
          </div>

          <!-- Username -->
          <div>
            <label for="username" class="block text-sm font-medium text-gray-700 mb-1">
              Nombre de usuario *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <User class="h-4 w-4 text-gray-400" />
              </div>
              <input
                id="username"
                bind:value={formData.username}
                type="text"
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.username ? 'border-red-300' : ''}"
                placeholder="nombre_usuario"
              />
            </div>
            {#if errors.username}
              <p class="mt-1 text-sm text-red-600">{errors.username}</p>
            {/if}
          </div>

          <!-- First Name & Last Name -->
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label for="first_name" class="block text-sm font-medium text-gray-700 mb-1">
                Nombre *
              </label>
              <input
                id="first_name"
                bind:value={formData.first_name}
                type="text"
                required
                class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.first_name ? 'border-red-300' : ''}"
                placeholder="Juan"
              />
              {#if errors.first_name}
                <p class="mt-1 text-sm text-red-600">{errors.first_name}</p>
              {/if}
            </div>

            <div>
              <label for="last_name" class="block text-sm font-medium text-gray-700 mb-1">
                Apellido *
              </label>
              <input
                id="last_name"
                bind:value={formData.last_name}
                type="text"
                required
                class="block w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.last_name ? 'border-red-300' : ''}"
                placeholder="Pérez"
              />
              {#if errors.last_name}
                <p class="mt-1 text-sm text-red-600">{errors.last_name}</p>
              {/if}
            </div>
          </div>

          <!-- Phone -->
          <div>
            <label for="phone" class="block text-sm font-medium text-gray-700 mb-1">
              Teléfono
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Phone class="h-4 w-4 text-gray-400" />
              </div>
              <input
                id="phone"
                bind:value={formData.phone}
                type="tel"
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.phone ? 'border-red-300' : ''}"
                placeholder="+502 0000-0000"
              />
            </div>
            {#if errors.phone}
              <p class="mt-1 text-sm text-red-600">{errors.phone}</p>
            {/if}
          </div>

          <!-- Role -->
          <div>
            <label for="role" class="block text-sm font-medium text-gray-700 mb-1">
              Rol *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Shield class="h-4 w-4 text-gray-400" />
              </div>
              <select
                id="role"
                bind:value={formData.role}
                required
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm"
              >
                {#each roleOptions as option}
                  <option value={option.value}>{option.label}</option>
                {/each}
              </select>
            </div>
          </div>

          <!-- Password -->
          <div>
            <label for="password" class="block text-sm font-medium text-gray-700 mb-1">
              Contraseña *
            </label>
            <p class="text-xs text-gray-500 mb-1">Mínimo 8 caracteres con mayúscula, minúscula y número</p>
            <div class="relative">
              {#if showPassword}
                <input
                  id="password"
                  bind:value={formData.password}
                  type="text"
                  required
                  class="block w-full pl-3 pr-10 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.password ? 'border-red-300' : ''}"
                  placeholder="••••••••"
                />
              {:else}
                <input
                  id="password"
                  bind:value={formData.password}
                  type="password"
                  required
                  class="block w-full pl-3 pr-10 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.password ? 'border-red-300' : ''}"
                  placeholder="••••••••"
                />
              {/if}
              <div class="absolute inset-y-0 right-0 pr-3 flex items-center">
                <button
                  type="button"
                  on:click={togglePasswordVisibility}
                  class="text-gray-400 hover:text-gray-500 focus:outline-none"
                >
                  {#if showPassword}
                    <EyeOff class="h-4 w-4" />
                  {:else}
                    <Eye class="h-4 w-4" />
                  {/if}
                </button>
              </div>
            </div>
            {#if errors.password}
              <p class="mt-1 text-sm text-red-600">{errors.password}</p>
            {/if}
          </div>

          <!-- Confirm Password -->
          <div>
            <label for="confirm_password" class="block text-sm font-medium text-gray-700 mb-1">
              Confirmar contraseña *
            </label>
            <div class="relative">
              {#if showConfirmPassword}
                <input
                  id="confirm_password"
                  bind:value={formData.confirm_password}
                  type="text"
                  required
                  class="block w-full pl-3 pr-10 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.confirm_password ? 'border-red-300' : ''}"
                  placeholder="••••••••"
                />
              {:else}
                <input
                  id="confirm_password"
                  bind:value={formData.confirm_password}
                  type="password"
                  required
                  class="block w-full pl-3 pr-10 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm {errors.confirm_password ? 'border-red-300' : ''}"
                  placeholder="••••••••"
                />
              {/if}
              <div class="absolute inset-y-0 right-0 pr-3 flex items-center">
                <button
                  type="button"
                  on:click={toggleConfirmPasswordVisibility}
                  class="text-gray-400 hover:text-gray-500 focus:outline-none"
                >
                  {#if showConfirmPassword}
                    <EyeOff class="h-4 w-4" />
                  {:else}
                    <Eye class="h-4 w-4" />
                  {/if}
                </button>
              </div>
            </div>
            {#if errors.confirm_password}
              <p class="mt-1 text-sm text-red-600">{errors.confirm_password}</p>
            {/if}
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-6 py-2 bg-primary-600 text-base font-medium text-white hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 min-w-[120px]"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            Crear Usuario
          {/if}
        </button>
        
        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 transition-all duration-200"
        >
          Cancelar
        </button>
      </div>
    </div>
  </div>
</div>