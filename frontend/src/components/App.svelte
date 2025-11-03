<script lang="ts">
  import AuthGuard from './AuthGuard.svelte';
  import Sidebar from './Sidebar.svelte';
  import NotificationToast from './NotificationToast.svelte';

  export let children: any = undefined;
</script>

<!-- Auth Guard wraps everything -->
<AuthGuard>
  <!-- Main App Layout -->
  <div class="flex h-screen bg-gray-50">
    <!-- Sidebar -->
    <div id="sidebar-container">
      <Sidebar />
    </div>
    
    <!-- Main Content Area -->
    <div class="flex-1 flex flex-col">
      <!-- Mobile header space -->
      <div class="h-16 lg:hidden"></div>
      
      <!-- Page content -->
      <main id="main-content" class="flex-1 p-4 lg:p-8 overflow-auto lg:ml-64">
        {#if children}
          {@html children}
        {:else}
          <slot />
        {/if}
      </main>
    </div>
  </div>
</AuthGuard>

<!-- Global Notifications -->
<NotificationToast />