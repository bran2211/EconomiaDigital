<script lang="ts">
  import { onMount, onDestroy } from 'svelte';

  export let endDate: Date | string;
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let variant: 'default' | 'accent' | 'primary' = 'default';
  export let showLabels: boolean = true;
  export let showDays: boolean = true;
  export let compact: boolean = false;

  let days = 0;
  let hours = 0;
  let minutes = 0;
  let seconds = 0;
  let isExpired = false;
  let interval: NodeJS.Timeout;

  const variants = {
    default: {
      bg: 'bg-surface-900',
      text: 'text-white',
      accent: 'text-accent-400'
    },
    accent: {
      bg: 'bg-accent-600',
      text: 'text-white',
      accent: 'text-accent-100'
    },
    primary: {
      bg: 'bg-primary-600',
      text: 'text-white',
      accent: 'text-primary-100'
    }
  };

  const sizes = {
    sm: {
      container: 'text-sm',
      number: 'text-lg font-bold',
      padding: 'px-2 py-1',
      gap: 'gap-1'
    },
    md: {
      container: 'text-base',
      number: 'text-2xl font-bold',
      padding: 'px-3 py-2',
      gap: 'gap-2'
    },
    lg: {
      container: 'text-lg',
      number: 'text-4xl font-bold',
      padding: 'px-4 py-3',
      gap: 'gap-4'
    }
  };

  $: currentVariant = variants[variant];
  $: currentSize = sizes[size];

  function updateCountdown() {
    const target = new Date(endDate);
    const now = new Date();
    const difference = target.getTime() - now.getTime();

    if (difference <= 0) {
      isExpired = true;
      days = hours = minutes = seconds = 0;
      return;
    }

    days = Math.floor(difference / (1000 * 60 * 60 * 24));
    hours = Math.floor((difference % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
    minutes = Math.floor((difference % (1000 * 60 * 60)) / (1000 * 60));
    seconds = Math.floor((difference % (1000 * 60)) / 1000);
  }

  onMount(() => {
    updateCountdown();
    interval = setInterval(updateCountdown, 1000);
  });

  onDestroy(() => {
    if (interval) {
      clearInterval(interval);
    }
  });
</script>

{#if isExpired}
  <div class="text-center {currentSize.container}">
    <div class="inline-flex items-center px-4 py-2 bg-red-100 text-red-800 rounded-lg">
      <svg class="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" />
      </svg>
      ¡Oferta expirada!
    </div>
  </div>
{:else if compact}
  <!-- Compact version -->
  <div class="inline-flex items-center {currentSize.gap} {currentSize.container}">
    {#if showDays && days > 0}
      <span class="font-bold {currentVariant.accent}">{days}d</span>
    {/if}
    <span class="font-bold {currentVariant.accent}">
      {hours.toString().padStart(2, '0')}:{minutes.toString().padStart(2, '0')}:{seconds.toString().padStart(2, '0')}
    </span>
  </div>
{:else}
  <!-- Full version -->
  <div class="flex items-center justify-center {currentSize.gap} {currentSize.container}">
    {#if showDays}
      <div class="text-center">
        <div class="{currentVariant.bg} {currentVariant.text} {currentSize.padding} rounded-lg min-w-[60px]">
          <div class="{currentSize.number}">{days.toString().padStart(2, '0')}</div>
        </div>
        {#if showLabels}
          <div class="text-xs {currentVariant.accent} mt-1">
            {days === 1 ? 'día' : 'días'}
          </div>
        {/if}
      </div>
    {/if}

    <div class="text-center">
      <div class="{currentVariant.bg} {currentVariant.text} {currentSize.padding} rounded-lg min-w-[60px]">
        <div class="{currentSize.number}">{hours.toString().padStart(2, '0')}</div>
      </div>
      {#if showLabels}
        <div class="text-xs {currentVariant.accent} mt-1">horas</div>
      {/if}
    </div>

    <div class="text-center">
      <div class="{currentVariant.bg} {currentVariant.text} {currentSize.padding} rounded-lg min-w-[60px]">
        <div class="{currentSize.number}">{minutes.toString().padStart(2, '0')}</div>
      </div>
      {#if showLabels}
        <div class="text-xs {currentVariant.accent} mt-1">min</div>
      {/if}
    </div>

    <div class="text-center">
      <div class="{currentVariant.bg} {currentVariant.text} {currentSize.padding} rounded-lg min-w-[60px]">
        <div class="{currentSize.number}">{seconds.toString().padStart(2, '0')}</div>
      </div>
      {#if showLabels}
        <div class="text-xs {currentVariant.accent} mt-1">seg</div>
      {/if}
    </div>
  </div>
{/if}

<!-- Usage Examples:
Full countdown:
<CountdownTimer endDate="2024-12-31T23:59:59" />

Compact version:
<CountdownTimer
  endDate="2024-12-31T23:59:59"
  compact={true}
  size="sm"
/>

Accent style:
<CountdownTimer
  endDate="2024-12-31T23:59:59"
  variant="accent"
  size="lg"
/>

No labels:
<CountdownTimer
  endDate="2024-12-31T23:59:59"
  showLabels={false}
/>
-->