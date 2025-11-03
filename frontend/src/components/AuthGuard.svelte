<script lang="ts">
  import { onMount } from 'svelte';
  import { authStore, isAuthenticated, isLoading } from '../lib/stores/auth';
  import LoginModal from './LoginModal.svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  // Check if current route requires authentication
  let requiresAuth = false;
  let skipAuth = false; // Set to true to disable authentication (for development only)

  // Check if current path requires authentication
  onMount(() => {
    if (typeof window !== 'undefined') {
      const currentPath = window.location.pathname;
      requiresAuth = currentPath.startsWith('/panel');
    }
  });

  // Initialize auth guard when component mounts
  onMount(() => {
    if (skipAuth) {
      // For testing: simulate authenticated state
      const mainContent = document.getElementById('main-content');
      const sidebar = document.getElementById('sidebar-container');

      if (mainContent) {
        mainContent.style.visibility = 'visible';
        mainContent.style.opacity = '1';
      }

      if (sidebar) {
        sidebar.style.visibility = 'visible';
        sidebar.style.opacity = '1';
      }
      return;
    }

    // Watch authentication state and control content visibility
    const unsubscribe = isAuthenticated.subscribe((authenticated) => {
      const mainContent = document.getElementById('main-content');
      const sidebar = document.getElementById('sidebar-container');

      if (authenticated) {
        // User is authenticated - show content
        if (mainContent) {
          mainContent.style.visibility = 'visible';
          mainContent.style.opacity = '1';
        }

        if (sidebar) {
          sidebar.style.visibility = 'visible';
          sidebar.style.opacity = '1';
        }
      } else {
        // User is not authenticated - content will be hidden by modal overlay
        // We don't need to explicitly hide content since LoginModal covers the screen
        if (mainContent) {
          mainContent.style.visibility = 'visible';
          mainContent.style.opacity = '1';
        }

        if (sidebar) {
          sidebar.style.visibility = 'visible';
          sidebar.style.opacity = '1';
        }
      }
    });

    return unsubscribe;
  });
</script>

{#if requiresAuth && !skipAuth && $isLoading}
  <!-- Show loading overlay while checking authentication -->
  <div class="fixed inset-0 z-50 bg-white flex items-center justify-center">
    <LoadingSpinner
      size="lg"
      message="Verificando autenticación..."
    />
  </div>
{:else if requiresAuth && !skipAuth && !$isAuthenticated}
  <!-- Show login modal if not authenticated and route requires auth -->
  <div class="fixed inset-0 z-50">
    <LoginModal />
  </div>
{:else}
  <!-- Show content when authenticated, auth is skipped, or route is public -->
  <slot />
{/if}