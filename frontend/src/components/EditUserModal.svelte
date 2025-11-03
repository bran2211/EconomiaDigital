<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, User, Mail, Phone, Shield, ToggleLeft, ToggleRight } from 'lucide-svelte';
  import { usersAPI, type User as UserType, type UserUpdate } from '../lib/api/users';
  import { rolesAPI, type Role } from '../lib/api/roles';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let user: UserType;

  const dispatch = createEventDispatcher();

  let loading = false;
  let loadingRoles = false;
  let availableRoles: Role[] = [];

  // Form data - initialize with user data
  let formData: UserUpdate & { id: number; role_id: number | null } = {
    id: user.id,
    email: user.email,
    username: user.username,
    first_name: user.first_name,
    last_name: user.last_name,
    phone: user.phone || '',
    role: user.role,
    role_id: user.role_id || null,
    is_active: user.is_active
  };

  // Validation errors
  let errors: Record<string, string> = {};

  // Cargar roles disponibles
  async function loadRoles() {
    loadingRoles = true;
    try {
      const response = await rolesAPI.getRoles({ only_active: true, limit: 100 });
      availableRoles = response.roles || [];
    } catch (error) {
      console.error('Error loading roles:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudieron cargar los roles disponibles',
        duration: 3000
      });
      availableRoles = [];
    } finally {
      loadingRoles = false;
    }
  }

  onMount(() => {
    loadRoles();
  });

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
      const { id, ...updateData } = formData;

      // Only send fields that have changed
      const changedData: any = {};
      if (updateData.email !== user.email) changedData.email = updateData.email;
      if (updateData.username !== user.username) changedData.username = updateData.username;
      if (updateData.first_name !== user.first_name) changedData.first_name = updateData.first_name;
      if (updateData.last_name !== user.last_name) changedData.last_name = updateData.last_name;
      if (updateData.phone !== (user.phone || '')) changedData.phone = updateData.phone;
      if (updateData.is_active !== user.is_active) changedData.is_active = updateData.is_active;

      // Enviar role_id si cambió (nuevo sistema de roles)
      if (updateData.role_id !== user.role_id) {
        changedData.role_id = updateData.role_id;
      }

      // Only make API call if something changed
      if (Object.keys(changedData).length === 0) {
        notifications.add({
          type: 'info',
          title: 'Sin cambios',
          message: 'No se detectaron cambios para actualizar',
          duration: 3000
        });
        dispatch('updated');
        return;
      }

      await usersAPI.updateUser(user.id, changedData);

      notifications.add({
        type: 'success',
        title: 'Usuario actualizado',
        message: `El usuario ${formData.username} ha sido actualizado exitosamente`,
        duration: 3000
      });

      dispatch('updated');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al actualizar usuario',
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

  function toggleActiveStatus() {
    formData.is_active = !formData.is_active;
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
            Editar Usuario
          </h3>
          <button
            type="button"
            on:click={handleClose}
            class="rounded-md text-gray-400 hover:text-gray-500 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <X class="h-6 w-6" />
          </button>
        </div>

        <!-- User Info -->
        <div class="mb-4 p-3 bg-gray-50 rounded-lg">
          <div class="flex items-center">
            <div class="h-10 w-10 rounded-full bg-gradient-to-r from-primary-500 to-primary-600 flex items-center justify-center mr-3">
              <User class="h-5 w-5 text-white" />
            </div>
            <div>
              <p class="text-sm font-medium text-gray-900">{user.first_name} {user.last_name}</p>
              <p class="text-xs text-gray-500">ID: {user.id} • Creado: {new Date(user.created_at).toLocaleDateString('es-ES')}</p>
            </div>
          </div>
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
            <label for="role_id" class="block text-sm font-medium text-gray-700 mb-1">
              Rol *
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Shield class="h-4 w-4 text-gray-400" />
              </div>
              <select
                id="role_id"
                bind:value={formData.role_id}
                required
                disabled={loadingRoles}
                class="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-lg focus:ring-primary-500 focus:border-primary-500 text-sm disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <option value={null}>Sin Rol</option>
                {#each availableRoles as role}
                  <option value={role.id}>{role.display_name}</option>
                {/each}
              </select>
            </div>
            {#if loadingRoles}
              <p class="mt-1 text-xs text-gray-500">Cargando roles...</p>
            {/if}
          </div>

          <!-- Active Status -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Estado
            </label>
            <div class="flex items-center">
              <button
                type="button"
                on:click={toggleActiveStatus}
                class="flex items-center space-x-3 p-2 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                {#if formData.is_active}
                  <ToggleRight class="h-6 w-6 text-green-500" />
                  <span class="text-sm font-medium text-green-700">Usuario activo</span>
                {:else}
                  <ToggleLeft class="h-6 w-6 text-gray-400" />
                  <span class="text-sm font-medium text-gray-500">Usuario inactivo</span>
                {/if}
              </button>
            </div>
            <p class="mt-1 text-xs text-gray-500">
              {formData.is_active ? 'El usuario puede iniciar sesión y usar el sistema' : 'El usuario no puede iniciar sesión'}
            </p>
          </div>
        </form>
      </div>

      <!-- Footer -->
      <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
        <button
          type="button"
          on:click={handleSubmit}
          disabled={loading}
          class="w-full inline-flex justify-center items-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-primary-600 text-base font-medium text-white hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50 disabled:cursor-not-allowed min-w-[140px]"
        >
          {#if loading}
            <div class="relative">
              <div class="h-5 w-5 border-2 border-white/30 rounded-full"></div>
              <div class="absolute top-0 left-0 h-5 w-5 border-2 border-white rounded-full border-t-transparent animate-spin"></div>
            </div>
          {:else}
            Guardar Cambios
          {/if}
        </button>
        
        <button
          type="button"
          on:click={handleClose}
          disabled={loading}
          class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm disabled:opacity-50"
        >
          Cancelar
        </button>
      </div>
    </div>
  </div>
</div>