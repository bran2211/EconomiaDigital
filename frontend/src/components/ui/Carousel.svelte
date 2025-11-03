<script lang="ts">
  import { onMount, onDestroy } from 'svelte';

  export let items: any[] = [];
  export let slidesToShow: number = 1;
  export let slidesToScroll: number = 1;
  export let infinite: boolean = false;
  export let autoplay: boolean = false;
  export let autoplaySpeed: number = 3000;
  export let arrows: boolean = true;
  export let dots: boolean = false;
  export let gap: string = '1rem';
  export let height: string = 'auto';

  let currentIndex = 0;
  let track: HTMLElement;
  let carousel: HTMLElement;
  let autoplayInterval: NodeJS.Timeout | null = null;
  let isDragging = false;

  $: totalSlides = items.length;
  $: canGoPrev = infinite || currentIndex > 0;
  $: canGoNext = infinite || currentIndex < totalSlides - slidesToShow;
  $: slideWidth = 100 / slidesToShow;

  function nextSlide() {
    if (canGoNext) {
      currentIndex = Math.min(currentIndex + slidesToScroll, totalSlides - slidesToShow);
    } else if (infinite) {
      currentIndex = 0;
    }
  }

  function prevSlide() {
    if (canGoPrev) {
      currentIndex = Math.max(currentIndex - slidesToScroll, 0);
    } else if (infinite) {
      currentIndex = totalSlides - slidesToShow;
    }
  }

  function goToSlide(index: number) {
    currentIndex = Math.max(0, Math.min(index, totalSlides - slidesToShow));
  }

  function updateTransform() {
    if (track) {
      const translateX = -(currentIndex * slideWidth);
      track.style.transform = `translateX(${translateX}%)`;
    }
  }

  function startAutoplay() {
    if (autoplay && !autoplayInterval) {
      autoplayInterval = setInterval(() => {
        if (!isDragging) {
          nextSlide();
        }
      }, autoplaySpeed);
    }
  }

  function stopAutoplay() {
    if (autoplayInterval) {
      clearInterval(autoplayInterval);
      autoplayInterval = null;
    }
  }

  onMount(() => {
    updateTransform();
    startAutoplay();
  });

  onDestroy(() => {
    stopAutoplay();
  });

  $: if (track) {
    updateTransform();
  }
</script>

<div
  bind:this={carousel}
  class="relative overflow-hidden"
  style="height: {height};"
  on:mouseenter={stopAutoplay}
  on:mouseleave={startAutoplay}
  role="region"
  aria-label="Carousel"
>
  <div
    bind:this={track}
    class="flex transition-transform duration-300 ease-out"
    style="gap: {gap}; width: {totalSlides * 100 / slidesToShow}%;"
  >
    {#each items as item, index}
      <div
        class="flex-shrink-0"
        style="width: {slideWidth}%;"
        role="group"
        aria-roledescription="slide"
        aria-label="Slide {index + 1} of {totalSlides}"
      >
        <slot {item} {index} />
      </div>
    {/each}
  </div>

  {#if arrows && totalSlides > slidesToShow}
    <button
      class="absolute left-2 top-1/2 -translate-y-1/2 z-10 bg-white/90 hover:bg-white text-surface-900 rounded-full p-2 shadow-lg transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed {!canGoPrev && !infinite ? 'opacity-0' : ''}"
      disabled={!canGoPrev && !infinite}
      on:click={prevSlide}
      aria-label="Previous slide"
    >
      <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
      </svg>
    </button>

    <button
      class="absolute right-2 top-1/2 -translate-y-1/2 z-10 bg-white/90 hover:bg-white text-surface-900 rounded-full p-2 shadow-lg transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed {!canGoNext && !infinite ? 'opacity-0' : ''}"
      disabled={!canGoNext && !infinite}
      on:click={nextSlide}
      aria-label="Next slide"
    >
      <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
      </svg>
    </button>
  {/if}

  {#if dots && totalSlides > slidesToShow}
    <div class="absolute bottom-4 left-1/2 -translate-x-1/2 flex space-x-2">
      {#each Array(Math.ceil(totalSlides / slidesToShow)) as _, i}
        <button
          class="w-2 h-2 rounded-full transition-all duration-200 {currentIndex === i * slidesToScroll ? 'bg-white' : 'bg-white/50'}"
          on:click={() => goToSlide(i * slidesToScroll)}
          aria-label="Go to slide {i + 1}"
        />
      {/each}
    </div>
  {/if}
</div>