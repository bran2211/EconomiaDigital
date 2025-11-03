/**
 * Store de Svelte para gestionar los permisos del usuario actual
 *
 * Uso:
 * import { userPermissions, hasPermission, hasAnyPermission, hasAllPermissions } from '$lib/stores/permissions';
 *
 * // En un componente Svelte:
 * {#if $hasPermission('users.create')}
 *   <button>Crear Usuario</button>
 * {/if}
 */

import { writable, derived, get } from 'svelte/store';
import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

// Store que contiene los permisos del usuario
export const userPermissions = writable<string[]>([]);

// Store de carga
export const permissionsLoading = writable<boolean>(false);

// Store de error
export const permissionsError = writable<string | null>(null);

/**
 * Fetch permissions from API
 */
export async function loadUserPermissions(): Promise<void> {
  const accessToken = Cookies.get('access_token');

  if (!accessToken) {
    userPermissions.set([]);
    permissionsError.set('No access token found');
    return;
  }

  permissionsLoading.set(true);
  permissionsError.set(null);

  try {
    const response = await fetch(`${API_BASE_URL}/auth/me/permissions`, {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch permissions: ${response.status}`);
    }

    const data = await response.json();
    userPermissions.set(data.permissions || []);
  } catch (error) {
    console.error('Error loading user permissions:', error);
    permissionsError.set(error instanceof Error ? error.message : 'Unknown error');
    userPermissions.set([]);
  } finally {
    permissionsLoading.set(false);
  }
}

/**
 * Clear permissions (for logout)
 */
export function clearUserPermissions(): void {
  userPermissions.set([]);
  permissionsError.set(null);
}

/**
 * Check if user has a specific permission
 *
 * @param permission - Permission in format "resource.action" (e.g., "users.create")
 * @returns true if user has the permission
 */
export function hasPermission(permission: string): boolean {
  const permissions = get(userPermissions);

  // Admin wildcard
  if (permissions.includes('*.*')) {
    return true;
  }

  // Exact match
  if (permissions.includes(permission)) {
    return true;
  }

  // Resource wildcard (e.g., "users.*" allows "users.create")
  const [resource] = permission.split('.');
  if (resource && permissions.includes(`${resource}.*`)) {
    return true;
  }

  return false;
}

/**
 * Check if user has ANY of the specified permissions
 *
 * @param permissionList - Array of permissions
 * @returns true if user has at least one permission
 */
export function hasAnyPermission(permissionList: string[]): boolean {
  return permissionList.some(permission => hasPermission(permission));
}

/**
 * Check if user has ALL of the specified permissions
 *
 * @param permissionList - Array of permissions
 * @returns true if user has all permissions
 */
export function hasAllPermissions(permissionList: string[]): boolean {
  return permissionList.every(permission => hasPermission(permission));
}

// Derived stores for reactive permission checks
/**
 * Create a reactive derived store for a specific permission
 *
 * Usage:
 * const canCreateUsers = createPermissionStore('users.create');
 * {#if $canCreateUsers}
 *   <button>Create User</button>
 * {/if}
 */
export function createPermissionStore(permission: string) {
  return derived(userPermissions, ($permissions) => {
    // Admin wildcard
    if ($permissions.includes('*.*')) {
      return true;
    }

    // Exact match
    if ($permissions.includes(permission)) {
      return true;
    }

    // Resource wildcard
    const [resource] = permission.split('.');
    if (resource && $permissions.includes(`${resource}.*`)) {
      return true;
    }

    return false;
  });
}

/**
 * Create a reactive derived store for multiple permissions (ANY)
 */
export function createAnyPermissionStore(permissionList: string[]) {
  return derived(userPermissions, ($permissions) => {
    // Admin wildcard
    if ($permissions.includes('*.*')) {
      return true;
    }

    return permissionList.some(permission => {
      // Exact match
      if ($permissions.includes(permission)) {
        return true;
      }

      // Resource wildcard
      const [resource] = permission.split('.');
      if (resource && $permissions.includes(`${resource}.*`)) {
        return true;
      }

      return false;
    });
  });
}

/**
 * Create a reactive derived store for multiple permissions (ALL)
 */
export function createAllPermissionsStore(permissionList: string[]) {
  return derived(userPermissions, ($permissions) => {
    // Admin wildcard
    if ($permissions.includes('*.*')) {
      return true;
    }

    return permissionList.every(permission => {
      // Exact match
      if ($permissions.includes(permission)) {
        return true;
      }

      // Resource wildcard
      const [resource] = permission.split('.');
      if (resource && $permissions.includes(`${resource}.*`)) {
        return true;
      }

      return false;
    });
  });
}
