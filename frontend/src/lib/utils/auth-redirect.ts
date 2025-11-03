/**
 * Utility para redirigir al login correcto según el contexto
 * (Panel Admin vs Área de Clientes)
 */

/**
 * Redirige al login apropiado según la ruta actual
 * - Si estamos en /panel/* → redirige a /panel (login admin)
 * - Si estamos en cualquier otra ruta → redirige a /login (login clientes)
 */
export function redirectToLogin(): void {
  if (typeof window === 'undefined') return;

  const currentPath = window.location.pathname;
  const isAdminArea = currentPath.startsWith('/panel');

  if (isAdminArea) {
    window.location.href = '/panel';
  } else {
    window.location.href = '/login';
  }
}

/**
 * Obtiene la URL de login correcta según la ruta actual
 * Útil para redirecciones con goto() de SvelteKit
 */
export function getLoginUrl(): string {
  if (typeof window === 'undefined') return '/login';

  const currentPath = window.location.pathname;
  const isAdminArea = currentPath.startsWith('/panel');

  return isAdminArea ? '/panel' : '/login';
}
