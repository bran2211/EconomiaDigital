<script lang="ts">
  import { onMount } from 'svelte';
  import { userStore } from '../lib/stores/user';
  import { notifications } from '../lib/stores/notifications';
  import { User, Lock, Mail, Phone, Shield, Calendar, Check, X, Eye, EyeOff } from 'lucide-svelte';
  import Cookies from 'js-cookie';
  import { API_BASE_URL } from '../config/env';

  interface UserProfile {
    id: number;
    email: string;
    username: string;
    first_name: string;
    last_name: string;
    phone: string | null;
    role: string;
    is_active: boolean;
    created_at: string;
    updated_at: string | null;
  }

  let user: UserProfile | null = null;
  let loading = true;
  let saving = false;

  // Formulario de edición
  let editMode = false;
  let formData = {
    email: '',
    username: '',
    first_name: '',
    last_name: '',
    phone: ''
  };

  // Cambio de contraseña
  let showPasswordChange = false;
  let passwordData = {
    current_password: '',
    new_password: '',
    confirm_password: ''
  };
  let showCurrentPassword = false;
  let showNewPassword = false;
  let showConfirmPassword = false;
  let changingPassword = false;

  onMount(async () => {
    await loadProfile();
  });

  async function loadProfile() {
    try {
      const accessToken = Cookies.get('access_token');
      if (!accessToken) {
        throw new Error('No hay token de autenticación');
      }

      const response = await fetch(`${API_BASE_URL}/users/me`, {
        headers: {
          'Authorization': `Bearer ${accessToken}`
        }
      });

      if (!response.ok) {
        throw new Error('Error al cargar perfil');
      }

      user = await response.json();

      // Inicializar formData
      if (user) {
        formData = {
          email: user.email,
          username: user.username,
          first_name: user.first_name,
          last_name: user.last_name,
          phone: user.phone || ''
        };
      }
    } catch (error) {
      console.error('Error:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudo cargar el perfil'
      });
    } finally {
      loading = false;
    }
  }

  async function updateProfile() {
    if (!user) return;

    saving = true;
    try {
      const accessToken = Cookies.get('access_token');
      if (!accessToken) {
        throw new Error('No hay token de autenticación');
      }

      const response = await fetch(`${API_BASE_URL}/users/${user.id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${accessToken}`
        },
        body: JSON.stringify(formData)
      });

      if (!response.ok) {
        throw new Error('Error al actualizar perfil');
      }

      const updatedUser = await response.json();
      user = updatedUser;

      // Actualizar el store global con el formato correcto
      userStore.updateProfile({
        id: updatedUser.id.toString(),
        email: updatedUser.email,
        firstName: updatedUser.first_name,
        lastName: updatedUser.last_name,
        phone: updatedUser.phone || undefined,
        isEmailVerified: true
      });

      notifications.add({
        type: 'success',
        title: 'Perfil actualizado',
        message: 'Tus datos se actualizaron correctamente'
      });

      editMode = false;
    } catch (error) {
      console.error('Error:', error);
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudo actualizar el perfil'
      });
    } finally {
      saving = false;
    }
  }

  async function changePassword() {
    if (passwordData.new_password !== passwordData.confirm_password) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Las contraseñas no coinciden'
      });
      return;
    }

    changingPassword = true;
    try {
      const accessToken = Cookies.get('access_token');
      if (!accessToken) {
        throw new Error('No hay token de autenticación');
      }

      const response = await fetch(`${API_BASE_URL}/users/me/change-password`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${accessToken}`
        },
        body: JSON.stringify({
          current_password: passwordData.current_password,
          new_password: passwordData.new_password
        })
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error al cambiar contraseña');
      }

      notifications.add({
        type: 'success',
        title: 'Contraseña actualizada',
        message: 'Tu contraseña se cambió correctamente'
      });

      // Resetear formulario
      passwordData = {
        current_password: '',
        new_password: '',
        confirm_password: ''
      };
      showPasswordChange = false;
    } catch (error: any) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error.message || 'No se pudo cambiar la contraseña'
      });
    } finally {
      changingPassword = false;
    }
  }

  function cancelEdit() {
    if (user) {
      formData = {
        email: user.email,
        username: user.username,
        first_name: user.first_name,
        last_name: user.last_name,
        phone: user.phone || ''
      };
    }
    editMode = false;
  }

  function getRoleBadgeClass(role: string): string {
    switch (role) {
      case 'admin':
        return 'bg-red-100 text-red-800';
      case 'manager':
        return 'bg-blue-100 text-blue-800';
      case 'sales':
        return 'bg-green-100 text-green-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  }

  function formatDate(date: string): string {
    return new Date(date).toLocaleDateString('es-GT', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  }
</script>

{#if loading}
  <div class="flex items-center justify-center min-h-screen">
    <div class="text-center">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
      <p class="mt-4 text-gray-600">Cargando perfil...</p>
    </div>
  </div>
{:else if user}
  <div class="max-w-4xl mx-auto py-8 px-4">
    <!-- Header -->
    <div class="mb-8">
      <h1 class="text-3xl font-bold text-gray-900">Mi Perfil</h1>
      <p class="text-gray-600 mt-2">Administra tu información personal y configuración</p>
    </div>

    <!-- Tarjeta de Perfil -->
    <div class="bg-white shadow-lg rounded-lg overflow-hidden mb-6">
      <!-- Header con avatar -->
      <div class="bg-gradient-to-r from-primary-600 to-primary-700 px-6 py-8">
        <div class="flex items-center">
          <div class="w-20 h-20 bg-white rounded-full flex items-center justify-center text-primary-600 text-2xl font-bold">
            {user.first_name.charAt(0)}{user.last_name.charAt(0)}
          </div>
          <div class="ml-6 text-white">
            <h2 class="text-2xl font-bold">{user.first_name} {user.last_name}</h2>
            <p class="text-primary-100">@{user.username}</p>
            <div class="mt-2">
              <span class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium {getRoleBadgeClass(user.role)}">
                <Shield class="w-4 h-4 mr-1" />
                {user.role.toUpperCase()}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Información del perfil -->
      <div class="p-6">
        {#if !editMode}
          <!-- Vista de solo lectura -->
          <div class="space-y-4">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div class="flex items-start space-x-3">
                <Mail class="w-5 h-5 text-gray-400 mt-0.5" />
                <div>
                  <p class="text-sm text-gray-500">Email</p>
                  <p class="font-medium text-gray-900">{user.email}</p>
                </div>
              </div>

              <div class="flex items-start space-x-3">
                <Phone class="w-5 h-5 text-gray-400 mt-0.5" />
                <div>
                  <p class="text-sm text-gray-500">Teléfono</p>
                  <p class="font-medium text-gray-900">{user.phone || 'No registrado'}</p>
                </div>
              </div>

              <div class="flex items-start space-x-3">
                <User class="w-5 h-5 text-gray-400 mt-0.5" />
                <div>
                  <p class="text-sm text-gray-500">Usuario</p>
                  <p class="font-medium text-gray-900">{user.username}</p>
                </div>
              </div>

              <div class="flex items-start space-x-3">
                <Calendar class="w-5 h-5 text-gray-400 mt-0.5" />
                <div>
                  <p class="text-sm text-gray-500">Miembro desde</p>
                  <p class="font-medium text-gray-900">{formatDate(user.created_at)}</p>
                </div>
              </div>
            </div>

            <!-- Estado -->
            <div class="pt-4 border-t border-gray-200">
              <div class="flex items-center">
                {#if user.is_active}
                  <Check class="w-5 h-5 text-green-500 mr-2" />
                  <span class="text-green-700 font-medium">Cuenta activa</span>
                {:else}
                  <X class="w-5 h-5 text-red-500 mr-2" />
                  <span class="text-red-700 font-medium">Cuenta inactiva</span>
                {/if}
              </div>
            </div>

            <!-- Botones -->
            <div class="flex gap-3 pt-4">
              <button
                on:click={() => editMode = true}
                class="flex-1 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors font-medium"
              >
                Editar Perfil
              </button>
              <button
                on:click={() => showPasswordChange = !showPasswordChange}
                class="flex-1 border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors font-medium"
              >
                <Lock class="w-4 h-4 inline mr-2" />
                Cambiar Contraseña
              </button>
            </div>
          </div>
        {:else}
          <!-- Modo de edición -->
          <form on:submit|preventDefault={updateProfile} class="space-y-4">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Nombre
                </label>
                <input
                  type="text"
                  bind:value={formData.first_name}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  required
                />
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Apellido
                </label>
                <input
                  type="text"
                  bind:value={formData.last_name}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  required
                />
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Email
                </label>
                <input
                  type="email"
                  bind:value={formData.email}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  required
                />
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Teléfono
                </label>
                <input
                  type="tel"
                  bind:value={formData.phone}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
              </div>

              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Usuario
                </label>
                <input
                  type="text"
                  bind:value={formData.username}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  required
                />
              </div>
            </div>

            <div class="flex gap-3 pt-4">
              <button
                type="submit"
                disabled={saving}
                class="flex-1 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors font-medium disabled:opacity-50"
              >
                {saving ? 'Guardando...' : 'Guardar Cambios'}
              </button>
              <button
                type="button"
                on:click={cancelEdit}
                class="flex-1 border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors font-medium"
              >
                Cancelar
              </button>
            </div>
          </form>
        {/if}
      </div>
    </div>

    <!-- Cambiar Contraseña -->
    {#if showPasswordChange}
      <div class="bg-white shadow-lg rounded-lg p-6">
        <h3 class="text-lg font-semibold text-gray-900 mb-4 flex items-center">
          <Lock class="w-5 h-5 mr-2" />
          Cambiar Contraseña
        </h3>

        <form on:submit|preventDefault={changePassword} class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Contraseña Actual
            </label>
            <div class="relative">
              {#if showCurrentPassword}
                <input
                  type="text"
                  bind:value={passwordData.current_password}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent pr-10"
                  required
                />
              {:else}
                <input
                  type="password"
                  bind:value={passwordData.current_password}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent pr-10"
                  required
                />
              {/if}
              <button
                type="button"
                on:click={() => showCurrentPassword = !showCurrentPassword}
                class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
              >
                {#if showCurrentPassword}
                  <EyeOff class="w-5 h-5" />
                {:else}
                  <Eye class="w-5 h-5" />
                {/if}
              </button>
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Nueva Contraseña
            </label>
            <div class="relative">
              {#if showNewPassword}
                <input
                  type="text"
                  bind:value={passwordData.new_password}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent pr-10"
                  required
                />
              {:else}
                <input
                  type="password"
                  bind:value={passwordData.new_password}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent pr-10"
                  required
                />
              {/if}
              <button
                type="button"
                on:click={() => showNewPassword = !showNewPassword}
                class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
              >
                {#if showNewPassword}
                  <EyeOff class="w-5 h-5" />
                {:else}
                  <Eye class="w-5 h-5" />
                {/if}
              </button>
            </div>
            <p class="text-sm text-gray-500 mt-1">Mínimo 8 caracteres, incluir mayúsculas, minúsculas y números</p>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Confirmar Nueva Contraseña
            </label>
            <div class="relative">
              {#if showConfirmPassword}
                <input
                  type="text"
                  bind:value={passwordData.confirm_password}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent pr-10"
                  required
                />
              {:else}
                <input
                  type="password"
                  bind:value={passwordData.confirm_password}
                  class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent pr-10"
                  required
                />
              {/if}
              <button
                type="button"
                on:click={() => showConfirmPassword = !showConfirmPassword}
                class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
              >
                {#if showConfirmPassword}
                  <EyeOff class="w-5 h-5" />
                {:else}
                  <Eye class="w-5 h-5" />
                {/if}
              </button>
            </div>
          </div>

          <div class="flex gap-3 pt-2">
            <button
              type="submit"
              disabled={changingPassword}
              class="flex-1 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors font-medium disabled:opacity-50"
            >
              {changingPassword ? 'Cambiando...' : 'Cambiar Contraseña'}
            </button>
            <button
              type="button"
              on:click={() => {
                showPasswordChange = false;
                passwordData = { current_password: '', new_password: '', confirm_password: '' };
              }}
              class="flex-1 border border-gray-300 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-50 transition-colors font-medium"
            >
              Cancelar
            </button>
          </div>
        </form>
      </div>
    {/if}
  </div>
{:else}
  <div class="flex items-center justify-center min-h-screen">
    <div class="text-center">
      <p class="text-gray-600">No se pudo cargar el perfil</p>
    </div>
  </div>
{/if}
