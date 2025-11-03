<script lang="ts">
  export let size: 'sm' | 'md' | 'lg' | 'xl' = 'md';
  export let message: string = 'Cargando...';
  export let fullScreen: boolean = false;

  const sizeClasses = {
    sm: 'h-5 w-5',
    md: 'h-8 w-8',
    lg: 'h-12 w-12',
    xl: 'h-16 w-16'
  };

  const containerClass = fullScreen 
    ? 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50'
    : 'flex items-center justify-center p-8';
</script>

<div class={containerClass}>
  <div class="text-center">
    <!-- Spinner -->
    <div class="relative">
      <!-- Outer ring -->
      <div class="{sizeClasses[size]} border-4 border-gray-200 rounded-full"></div>
      <!-- Inner spinning ring -->
      <div class="absolute top-0 left-0 {sizeClasses[size]} border-4 border-primary-600 rounded-full border-t-transparent animate-spin"></div>
    </div>
    
    <!-- Message -->
    {#if message}
      <p class="mt-4 text-sm font-medium text-gray-700 {fullScreen ? 'text-white' : ''}">
        {message}
      </p>
    {/if}
  </div>
</div>

<style>
  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
  
  .animate-spin {
    animation: spin 1s linear infinite;
  }
</style>