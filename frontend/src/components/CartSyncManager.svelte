<script>
  import { onMount } from 'svelte';
  import { clienteAuth } from '../lib/stores/clienteAuth';
  import { cartStore } from '../lib/stores/cart';

  let isAuthenticated = false;
  let previousAuthState = false;

  // Función para verificar si se completó un checkout recientemente
  function isRecentCheckout() {
    const checkoutCompletedStr = localStorage.getItem('checkout-completed');
    if (!checkoutCompletedStr) return false;

    const checkoutTime = parseInt(checkoutCompletedStr);
    const now = Date.now();
    const fiveMinutes = 5 * 60 * 1000; // 5 minutos en milisegundos

    // Si el checkout fue hace menos de 5 minutos, evitar sincronización
    const isRecent = (now - checkoutTime) < fiveMinutes;

    // Limpiar la bandera si ya pasó el tiempo
    if (!isRecent) {
      localStorage.removeItem('checkout-completed');
    }

    return isRecent;
  }

  // Suscribirse a cambios en la autenticación
  clienteAuth.subscribe(auth => {
    const wasAuthenticated = previousAuthState;
    const nowAuthenticated = auth.isAuthenticated;

    // Si el estado de autenticación cambió
    if (wasAuthenticated !== nowAuthenticated) {
      if (nowAuthenticated && !wasAuthenticated) {
        // El usuario acaba de autenticarse - intentar sincronizar carrito (sin redirecciones)
        console.log('Usuario autenticado, intentando sincronizar carrito...');
        // Darle tiempo al auth para estabilizarse antes de sincronizar
        setTimeout(() => {
          // Verificar nuevamente que hay sesión válida
          const token = localStorage.getItem('clienteToken');
          const clienteData = localStorage.getItem('clienteData');

          if (token && clienteData && !isRecentCheckout()) {
            cartStore.syncWithBackend().catch(err => {
              console.log('Sincronización de carrito falló silenciosamente (esto es normal si las APIs no están implementadas):', err);
              // No hacer nada más - la sincronización falló pero la sesión debe mantenerse
            });
          } else if (isRecentCheckout()) {
            console.log('Checkout reciente detectado, evitando sincronización automática');
          }
        }, 2000); // Más tiempo para asegurar estabilidad
      } else if (!nowAuthenticated && wasAuthenticated) {
        // El usuario se desautenticó - marcar carrito como no sincronizado
        console.log('Usuario desautenticado, carrito solo local');
      }
    }

    isAuthenticated = nowAuthenticated;
    previousAuthState = nowAuthenticated;
  });

  onMount(() => {
    // Inicializar autenticación desde localStorage
    clienteAuth.init();

    // Si ya está autenticado al cargar la página, intentar sincronizar (sin redirecciones)
    setTimeout(() => {
      // Verificar token Y datos de cliente antes de intentar sincronizar
      const token = localStorage.getItem('clienteToken');
      const clienteData = localStorage.getItem('clienteData');

      if (token && clienteData && !isRecentCheckout()) {
        cartStore.syncWithBackend().catch(err => {
          console.log('Sincronización inicial de carrito falló silenciosamente (esto es normal si las APIs no están implementadas):', err);
          // No hacer nada más - la sincronización falló pero la sesión debe mantenerse
        });
      } else if (!token || !clienteData) {
        console.log('No hay sesión válida, evitando sincronización de carrito');
      } else if (isRecentCheckout()) {
        console.log('Checkout reciente detectado, evitando sincronización automática inicial');
      }
    }, 2500); // Más tiempo para evitar interferir con la navegación
  });
</script>

<!-- Este componente no renderiza nada visible, solo maneja la sincronización -->
<div style="display: none;"></div>