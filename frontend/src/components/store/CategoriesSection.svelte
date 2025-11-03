<script lang="ts">
  import { onMount } from 'svelte';
  import Button from '../ui/Button.svelte';

  export let title = 'Explora por categoría';
  export let subtitle = 'Encuentra exactamente lo que necesitas';
  export let categories = [];
  export let loading = false;
  export let error = null;
  export let showHeader = true;
  export let showViewAllButton = true;

  // Mapeo de categorías a información visual - Solo gradientes
  const categoryStyles = {
    'Electrodomésticos': {
      emoji: '🏠',
      color: 'from-blue-500 to-blue-600',
      featured: ['Refrigeradoras', 'Lavadoras', 'Estufas']
    },
    'Refrigeradores': {
      emoji: '❄️',
      color: 'from-cyan-500 to-blue-600',
      featured: ['Refrigeradoras', 'Congeladores', 'Frigoríficos']
    },
    'Televisores': {
      emoji: '📺',
      color: 'from-purple-500 to-indigo-600',
      featured: ['Smart TV', 'LED', '4K']
    },
    'Electrónicos': {
      emoji: '📱',
      color: 'from-purple-500 to-purple-600',
      featured: ['Smartphones', 'Laptops', 'Tablets']
    },
    'Comedores': {
      emoji: '🍽️',
      color: 'from-amber-500 to-orange-500',
      featured: ['Mesas', 'Sillas', 'Juegos de comedor']
    },
    'Lavadoras': {
      emoji: '🧺',
      color: 'from-teal-500 to-cyan-600',
      featured: ['Lavadoras', 'Secadoras', 'Lavasecas']
    },
    'Hogar': {
      emoji: '🛋️',
      color: 'from-green-500 to-green-600',
      featured: ['Muebles', 'Decoración', 'Textiles']
    },
    'Gaming': {
      emoji: '🎮',
      color: 'from-red-500 to-red-600',
      featured: ['Consolas', 'Accesorios', 'Juegos']
    },
    'Audio': {
      emoji: '🎵',
      color: 'from-yellow-500 to-orange-500',
      featured: ['Auriculares', 'Parlantes', 'Smart TV']
    },
    'Deportes': {
      emoji: '⚽',
      color: 'from-teal-500 to-cyan-500',
      featured: ['Fitness', 'Ropa deportiva', 'Accesorios']
    }
  };

  // Estilos dinámicos para generar automáticamente - Solo gradientes
  const dynamicStyles = [
    {
      emoji: '🏠',
      color: 'from-blue-500 to-blue-600'
    },
    {
      emoji: '📱',
      color: 'from-purple-500 to-purple-600'
    },
    {
      emoji: '❄️',
      color: 'from-cyan-500 to-blue-600'
    },
    {
      emoji: '🛋️',
      color: 'from-green-500 to-green-600'
    },
    {
      emoji: '🎮',
      color: 'from-red-500 to-red-600'
    },
    {
      emoji: '🎵',
      color: 'from-yellow-500 to-orange-500'
    },
    {
      emoji: '⚽',
      color: 'from-teal-500 to-cyan-500'
    },
    {
      emoji: '🍕',
      color: 'from-orange-500 to-red-500'
    },
    {
      emoji: '👕',
      color: 'from-pink-500 to-rose-500'
    },
    {
      emoji: '🚗',
      color: 'from-gray-500 to-slate-600'
    },
    {
      emoji: '📚',
      color: 'from-amber-500 to-yellow-600'
    },
    {
      emoji: '💄',
      color: 'from-rose-400 to-pink-500'
    }
  ];

  // Función inteligente para detectar tipo de categoría con keywords expandidos
  function detectCategoryType(categoryName) {
    // Normalizar texto: minúsculas, sin acentos, sin caracteres especiales
    const name = categoryName.toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '') // Remove diacritics
      .replace(/[^a-z0-9\s]/g, ' ') // Replace special chars with spaces
      .replace(/\s+/g, ' ') // Collapse multiple spaces
      .trim();

    // Refrigeradores y electrodomésticos de frío - PRIORITARIO (específico)
    if (name.includes('refriger') || name.includes('nevera') || name.includes('congelad') ||
        name.includes('frigor') || name.includes('frio') || name.includes('heladera') ||
        name.includes('freezer') || name.includes('minibar') || name.includes('enfriador')) {
      return 'refrigerador';
    }

    // Electrodomésticos de cocina y limpieza
    if (name.includes('electro') || name.includes('lavado') || name.includes('estufa') ||
        name.includes('microond') || name.includes('horno') || name.includes('plancha') ||
        name.includes('aspirad') || name.includes('batido') || name.includes('licuado') ||
        name.includes('tostador') || name.includes('cafetera') || name.includes('freidora') ||
        name.includes('secador') || name.includes('ventilador') || name.includes('aire acondicionado') ||
        name.includes('calefac') || name.includes('extractor') || name.includes('purificador')) {
      return 'electrodomestico';
    }

    // Televisores - ESPECÍFICO (antes de electrónicos genéricos)
    if (name.includes('televisor') || name.includes('television') || name.includes(' tv ') ||
        name.includes('smart tv') || name.includes('pantalla') || name.includes('led tv') ||
        name.includes('plasma') || name.match(/\btv\b/)) {
      return 'televisor';
    }

    // Lavadoras - ESPECÍFICO
    if (name.includes('lavador') || name.includes('secador') || name.includes('lavaseca')) {
      return 'lavadora';
    }

    // Comedores y muebles de comedor - ESPECÍFICO
    if (name.includes('comedor') || name.includes('juego de comedor') ||
        name.includes('mesa de comedor') || name.includes('silla de comedor')) {
      return 'comedor';
    }

    // Tecnología y electrónicos (genéricos)
    if (name.includes('telefon') || name.includes('celular') || name.includes('smartphone') ||
        name.includes('laptop') || name.includes('computador') || name.includes('tablet') ||
        name.includes('electronic') || name.includes('pc') || name.includes('monitor') ||
        name.includes('teclado') || name.includes('mouse') || name.includes('camara') ||
        name.includes('tecnologia') || name.includes('digital') || name.includes('movil')) {
      return 'electronico';
    }

    // Gaming y entretenimiento digital
    if (name.includes('juego') || name.includes('gaming') || name.includes('consola') ||
        name.includes('playstation') || name.includes('xbox') || name.includes('nintendo') ||
        name.includes('videojuego') || name.includes('gamer') || name.includes('joystick') ||
        name.includes('mando') || name.includes('controlador')) {
      return 'gaming';
    }

    // Ropa, calzado y accesorios de moda
    if (name.includes('ropa') || name.includes('vestido') || name.includes('camisa') ||
        name.includes('pantalon') || name.includes('zapato') || name.includes('moda') ||
        name.includes('jean') || name.includes('falda') || name.includes('blusa') ||
        name.includes('sueter') || name.includes('chaqueta') || name.includes('abrigo') ||
        name.includes('calcetines') || name.includes('ropa interior') || name.includes('bolso') ||
        name.includes('cartera') || name.includes('cinturon') || name.includes('sombrero') ||
        name.includes('textil') || name.includes('calzado') || name.includes('accesorio')) {
      return 'ropa';
    }

    // Audio, música y sonido
    if (name.includes('audio') || name.includes('music') || name.includes('auricular') ||
        name.includes('parlante') || name.includes('sonido') || name.includes('radio') ||
        name.includes('bluetooth') || name.includes('microfono') || name.includes('instrumento') ||
        name.includes('guitarra') || name.includes('piano') || name.includes('amplificador') ||
        name.includes('subwoofer') || name.includes('entretenimiento') || name.includes('stereo')) {
      return 'audio';
    }

    // Alimentos, bebidas y consumibles
    if (name.includes('comida') || name.includes('alimento') || name.includes('bebida') ||
        name.includes('cocina') || name.includes('restaurante') || name.includes('lacteo') ||
        name.includes('carne') || name.includes('fruta') || name.includes('verdura') ||
        name.includes('snack') || name.includes('cereal') || name.includes('pasta') ||
        name.includes('arroz') || name.includes('aceite') || name.includes('condimento') ||
        name.includes('dulce') || name.includes('chocolate') || name.includes('galleta') ||
        name.includes('refresco') || name.includes('agua') || name.includes('jugo') ||
        name.includes('cafe') || name.includes('te') || name.includes('panaderia') ||
        name.includes('grocery') || name.includes('supermercado')) {
      return 'comida';
    }

    // Automotriz y vehículos
    if (name.includes('auto') || name.includes('carro') || name.includes('vehiculo') ||
        name.includes('motor') || name.includes('llanta') || name.includes('bateria') ||
        name.includes('freno') || name.includes('filtro') || name.includes('lubricante') ||
        name.includes('moto') || name.includes('bicicleta') || name.includes('neumatico') ||
        name.includes('suspension') || name.includes('repuesto') || name.includes('taller') ||
        name.includes('mecanico') || name.includes('automotriz') || name.includes('motocicleta')) {
      return 'auto';
    }

    // Deportes y fitness
    if (name.includes('deporte') || name.includes('ejercicio') || name.includes('gym') ||
        name.includes('fitness') || name.includes('futbol') || name.includes('basket') ||
        name.includes('natacion') || name.includes('tenis') || name.includes('voleibol') ||
        name.includes('baseball') || name.includes('ciclismo') || name.includes('pesas') ||
        name.includes('yoga') || name.includes('pilates') || name.includes('atletismo') ||
        name.includes('correr') || name.includes('entrenamiento') || name.includes('deportivo')) {
      return 'deporte';
    }

    // Educación, oficina y papelería
    if (name.includes('libro') || name.includes('educacion') || name.includes('estudio') ||
        name.includes('escuela') || name.includes('universidad') || name.includes('papeleria') ||
        name.includes('oficina') || name.includes('cuaderno') || name.includes('lapiz') ||
        name.includes('boligrafo') || name.includes('marcador') || name.includes('carpeta') ||
        name.includes('archivador') || name.includes('impresora') || name.includes('papel') ||
        name.includes('calculadora') || name.includes('academico') || name.includes('escolar')) {
      return 'educacion';
    }

    // Belleza y cuidado personal
    if (name.includes('belleza') || name.includes('cosmetico') || name.includes('maquillaje') ||
        name.includes('perfume') || name.includes('skincare') || name.includes('crema') ||
        name.includes('champu') || name.includes('jabon') || name.includes('locion') ||
        name.includes('desodorante') || name.includes('higiene') || name.includes('dental') ||
        name.includes('farmacia') || name.includes('salud') || name.includes('cuidado personal') ||
        name.includes('cabello') || name.includes('piel') || name.includes('spa')) {
      return 'belleza';
    }

    // Hogar, decoración y jardín
    if (name.includes('hogar') || name.includes('casa') || name.includes('mueble') ||
        name.includes('decoracion') || name.includes('jardin') || name.includes('limpieza') ||
        name.includes('detergente') || name.includes('cama') || name.includes('sofa') ||
        name.includes('mesa') || name.includes('silla') || name.includes('armario') ||
        name.includes('estante') || name.includes('lampara') || name.includes('cortina') ||
        name.includes('alfombra') || name.includes('planta') || name.includes('herramienta') ||
        name.includes('pintura') || name.includes('domestico') || name.includes('organizacion')) {
      return 'hogar';
    }

    // Mascotas y animales
    if (name.includes('mascota') || name.includes('perro') || name.includes('gato') ||
        name.includes('animal') || name.includes('pet') || name.includes('veterinario') ||
        name.includes('acuario') || name.includes('pajaro') || name.includes('pez') ||
        name.includes('collar') || name.includes('correa') || name.includes('comida para')) {
      return 'mascotas';
    }

    // Bebés y niños
    if (name.includes('bebe') || name.includes('niño') || name.includes('infantil') ||
        name.includes('pañal') || name.includes('juguete') || name.includes('cuna') ||
        name.includes('cochecito') || name.includes('biberon') || name.includes('maternal') ||
        name.includes('niños') || name.includes('infancia') || name.includes('ninos')) {
      return 'bebes';
    }

    return 'general'; // Por defecto
  }

  // Estilos inteligentes por tipo - Solo gradientes
  const smartStyles = {
    refrigerador: {
      emoji: '❄️',
      color: 'from-cyan-500 to-blue-600',
      featured: ['Refrigeradoras', 'Congeladores', 'Frigoríficos']
    },
    televisor: {
      emoji: '📺',
      color: 'from-purple-500 to-indigo-600',
      featured: ['Smart TV', 'LED', '4K']
    },
    lavadora: {
      emoji: '🧺',
      color: 'from-teal-500 to-cyan-600',
      featured: ['Lavadoras', 'Secadoras', 'Lavasecas']
    },
    comedor: {
      emoji: '🍽️',
      color: 'from-amber-500 to-orange-500',
      featured: ['Mesas', 'Sillas', 'Juegos de comedor']
    },
    electrodomestico: {
      emoji: '🏠',
      color: 'from-blue-500 to-blue-600',
      featured: ['Lavadoras', 'Estufas', 'Microondas']
    },
    electronico: {
      emoji: '📱',
      color: 'from-purple-500 to-purple-600',
      featured: ['Smartphones', 'Laptops', 'Tablets']
    },
    ropa: {
      emoji: '👕',
      color: 'from-pink-500 to-rose-500',
      featured: ['Camisas', 'Pantalones', 'Zapatos']
    },
    comida: {
      emoji: '🍕',
      color: 'from-orange-500 to-red-500',
      featured: ['Alimentos', 'Bebidas', 'Snacks']
    },
    auto: {
      emoji: '🚗',
      color: 'from-gray-500 to-slate-600',
      featured: ['Repuestos', 'Accesorios', 'Llantas']
    },
    deporte: {
      emoji: '⚽',
      color: 'from-teal-500 to-cyan-500',
      featured: ['Fitness', 'Deportes', 'Ejercicio']
    },
    gaming: {
      emoji: '🎮',
      color: 'from-red-500 to-red-600',
      featured: ['Consolas', 'Videojuegos', 'Accesorios']
    },
    educacion: {
      emoji: '📚',
      color: 'from-amber-500 to-yellow-600',
      featured: ['Libros', 'Material escolar', 'Cursos']
    },
    belleza: {
      emoji: '💄',
      color: 'from-rose-400 to-pink-500',
      featured: ['Maquillaje', 'Perfumes', 'Cuidado']
    },
    hogar: {
      emoji: '🛋️',
      color: 'from-green-500 to-green-600',
      featured: ['Muebles', 'Decoración', 'Jardín']
    },
    audio: {
      emoji: '🎵',
      color: 'from-yellow-500 to-orange-500',
      featured: ['Auriculares', 'Parlantes', 'Audio']
    },
    mascotas: {
      emoji: '🐕',
      color: 'from-emerald-500 to-teal-600',
      featured: ['Perros', 'Gatos', 'Accesorios']
    },
    bebes: {
      emoji: '🍼',
      color: 'from-sky-400 to-blue-500',
      featured: ['Pañales', 'Juguetes', 'Ropa de bebé']
    },
    general: {
      emoji: '📦',
      color: 'from-indigo-500 to-purple-500',
      featured: ['Productos', 'Calidad', 'Variedad']
    }
  };

  // Función para obtener estilo de categoría
  function getCategoryStyle(categoryName) {
    // 1. Buscar coincidencia específica en categoryStyles (prioritario)
    for (const [key, style] of Object.entries(categoryStyles)) {
      if (categoryName.toLowerCase().includes(key.toLowerCase()) ||
          key.toLowerCase().includes(categoryName.toLowerCase())) {
        return style;
      }
    }

    // 2. Detectar tipo de categoría inteligentemente
    const categoryType = detectCategoryType(categoryName);
    return smartStyles[categoryType];
  }

  // Debug: log de las categorías para verificar
  $: if (categories && categories.length > 0) {
    console.log('Categorías recibidas:', categories);
    console.log('Primera categoría:', categories[0]);
  }

  // Procesar categorías para agregar información visual
  $: processedCategories = categories.map(category => {
    // Manejar diferentes formatos de nombre
    const categoryName = category.nombre || category.name || 'Categoría sin nombre';
    const style = getCategoryStyle(categoryName);

    console.log('Procesando categoría:', categoryName, 'estilo:', style);

    return {
      ...category,
      name: categoryName, // Asegurar que hay un name
      slug: categoryName.toLowerCase().replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, ''),
      description: category.descripcion || category.description || 'Productos de calidad',
      productCount: category.total_productos ? `${category.total_productos}+` : '...',
      ...style
    };
  });

  function goToCategory(slug) {
    window.location.href = `/categorias/${slug}`;
  }

  function goToAllCategories() {
    window.location.href = '/categorias';
  }

  import { configStore, loadConfig } from '../../lib/stores/configStore';

  onMount(async () => {
    await loadConfig();
  });

  function contactWhatsApp() {
    const config = $configStore;
    if (!config?.telefono) return;

    const phoneNumber = config.telefono.replace(/[^0-9]/g, '');
    const message = '¡Hola! Necesito ayuda para encontrar un producto específico en su catálogo.';
    const whatsappUrl = `https://wa.me/${phoneNumber}?text=${encodeURIComponent(message)}`;
    window.open(whatsappUrl, '_blank');
  }
</script>

<section class="py-12 lg:py-16 bg-surface-50">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

    <!-- Header -->
    {#if showHeader}
      <div class="text-center mb-8 lg:mb-12">
        <h2 class="text-3xl lg:text-4xl font-bold text-surface-900 mb-4">
          {title}
        </h2>
        <p class="text-lg text-surface-600 max-w-2xl mx-auto">
          {subtitle}
        </p>
      </div>
    {/if}

    <!-- Loading State -->
    {#if loading}
      <div class="text-center py-12">
        <div class="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mb-4"></div>
        <p class="text-surface-600">Cargando categorías...</p>
      </div>
    {:else if error}
      <div class="text-center py-12 bg-red-50 rounded-lg">
        <div class="text-red-500 text-4xl mb-4">⚠️</div>
        <p class="text-red-600 font-medium">Error cargando categorías</p>
        <p class="text-red-500 text-sm mt-1">{error}</p>
      </div>
    {:else}
      <!-- Categories Grid -->
      <div class="grid sm:grid-cols-2 lg:grid-cols-3 gap-6 mb-12">
        {#each processedCategories as category}
        <div
          class="group relative bg-white rounded-xl overflow-hidden shadow-sm hover:shadow-lg transition-all duration-300 cursor-pointer"
          on:click={() => goToCategory(category.slug)}
        >
          <!-- Background Gradient -->
          <div class="relative h-48 overflow-hidden">
            <!-- Gradiente de fondo -->
            <div class="absolute inset-0 bg-gradient-to-br {category.color}"></div>

            <!-- Patrón decorativo sutil -->
            <div class="absolute inset-0 opacity-10">
              <div class="w-full h-full" style="background-image: radial-gradient(circle at 25% 25%, white 1px, transparent 1px), radial-gradient(circle at 75% 75%, white 1px, transparent 1px); background-size: 30px 30px;"></div>
            </div>

            <!-- Content Overlay -->
            <div class="absolute inset-0 p-6 flex flex-col justify-between text-white">
              <!-- Top -->
              <div class="flex items-start justify-between">
                <span class="text-3xl">{category.emoji}</span>
                <span class="bg-white/20 backdrop-blur-sm px-2 py-1 rounded-full text-xs font-medium">
                  {category.productCount}
                </span>
              </div>

              <!-- Bottom -->
              <div>
                <h3 class="text-xl font-bold mb-1">{category.name}</h3>
                <p class="text-white/90 text-sm mb-3">{category.description}</p>

                <!-- Featured items -->
                <div class="flex flex-wrap gap-1">
                  {#each category.featured.slice(0, 2) as item}
                    <span class="bg-white/20 backdrop-blur-sm px-2 py-0.5 rounded text-xs">
                      {item}
                    </span>
                  {/each}
                  {#if category.featured.length > 2}
                    <span class="text-xs opacity-75">+{category.featured.length - 2} más</span>
                  {/if}
                </div>
              </div>
            </div>

            <!-- Hover Arrow -->
            <div class="absolute top-1/2 right-4 transform -translate-y-1/2 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
              <div class="w-8 h-8 bg-white/20 backdrop-blur-sm rounded-full flex items-center justify-center">
                <svg class="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
                </svg>
              </div>
            </div>
          </div>
        </div>
        {/each}
      </div>
    {/if}


    <!-- Call to Action -->
    {#if showViewAllButton}
      <div class="text-center">
        <Button
          variant="outline"
          size="lg"
          on:click={goToAllCategories}
        >
          Ver todas las categorías
          <svg class="w-5 h-5 ml-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
          </svg>
        </Button>
      </div>
    {/if}

    <!-- Feature Highlight -->
    <div class="mt-16 bg-gradient-to-r from-primary-600 to-accent-500 rounded-xl text-white p-6 lg:p-8">
      <div class="grid lg:grid-cols-2 gap-8 items-center">
        <div>
          <h3 class="text-2xl font-bold mb-4">
            ¿No encuentras lo que buscas?
          </h3>
          <p class="text-primary-100 mb-6">
            Tenemos un catálogo en constante crecimiento. Si hay algo específico que necesitas,
            contáctanos y lo conseguimos para ti.
          </p>
          <div class="flex flex-col sm:flex-row gap-3">
            <Button
              variant="accent"
              size="md"
              on:click={contactWhatsApp}
            >
              💬 Contactar por WhatsApp
            </Button>
          </div>
        </div>

        <div class="text-center lg:text-right">
          <div class="inline-flex items-center justify-center w-20 h-20 bg-white/10 backdrop-blur-sm rounded-full mb-4">
            <span class="text-3xl">🛍️</span>
          </div>
          <div class="text-sm text-primary-200">
            Más de 5,000 clientes satisfechos con INSSA en Guatemala
          </div>
        </div>
      </div>
    </div>
  </div>
</section>