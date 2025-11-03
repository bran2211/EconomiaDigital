<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { umbralesStockAPI, type ProductoConStock, type UmbralStockCreate, type UmbralStockUpdate } from '../lib/api/umbralesStock';
  import { notifications } from '../lib/stores/notifications';
  import { X } from 'lucide-svelte';

  export let producto: ProductoConStock;
  export let modo: 'crear' | 'editar' = 'crear';

  const dispatch = createEventDispatcher();

  let umbralMinimo = producto.umbral_minimo || 10;
  let umbralCritico = producto.umbral_critico || 2;
  let notificarAlLlegar = true;
  let activo = true;
  let guardando = false;
  let errorValidacion = '';

  onMount(async () => {
    if (modo === 'editar' && producto.tiene_umbral && producto.umbral_id) {
      try {
        const umbral = await umbralesStockAPI.getUmbralByProducto(producto.producto_id);
        if (umbral) {
          umbralMinimo = umbral.umbral_minimo;
          umbralCritico = umbral.umbral_critico;
          notificarAlLlegar = umbral.notificar_al_llegar;
          activo = umbral.activo;
        }
      } catch (error) {
        console.error('Error cargando umbral:', error);
      }
    }
  });

  function validar(): boolean {
    errorValidacion = '';

    if (umbralMinimo <= 0) {
      errorValidacion = 'El umbral mínimo debe ser mayor a 0';
      return false;
    }

    if (umbralCritico < 0) {
      errorValidacion = 'El umbral crítico no puede ser negativo';
      return false;
    }

    if (umbralCritico >= umbralMinimo) {
      errorValidacion = 'El umbral crítico debe ser menor al umbral mínimo';
      return false;
    }

    return true;
  }

  async function handleSubmit() {
    if (!validar()) {
      return;
    }

    try {
      guardando = true;

      if (modo === 'crear') {
        const data: UmbralStockCreate = {
          producto_id: producto.producto_id,
          umbral_minimo: umbralMinimo,
          umbral_critico: umbralCritico,
          notificar_al_llegar: notificarAlLlegar,
          activo: activo
        };

        await umbralesStockAPI.createUmbral(data);

        notifications.add({
          type: 'success',
          title: 'Umbral Creado',
          message: `Umbral configurado para ${producto.producto_nombre}`,
          duration: 3000
        });
      } else {
        if (!producto.umbral_id) {
          throw new Error('No se encontró el ID del umbral');
        }

        const data: UmbralStockUpdate = {
          umbral_minimo: umbralMinimo,
          umbral_critico: umbralCritico,
          notificar_al_llegar: notificarAlLlegar,
          activo: activo
        };

        await umbralesStockAPI.updateUmbral(producto.umbral_id, data);

        notifications.add({
          type: 'success',
          title: 'Umbral Actualizado',
          message: `Umbral actualizado para ${producto.producto_nombre}`,
          duration: 3000
        });
      }

      dispatch('guardar');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'No se pudo guardar el umbral',
        duration: 5000
      });
      console.error('Error guardando umbral:', error);
    } finally {
      guardando = false;
    }
  }

  function handleClose() {
    dispatch('close');
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      handleClose();
    }
  }
</script>

<div class="modal-backdrop" on:click={handleBackdropClick}>
  <div class="modal-content">
    <!-- Header -->
    <div class="modal-header">
      <div>
        <h2 class="modal-title">
          {modo === 'crear' ? 'Configurar Umbral' : 'Editar Umbral'}
        </h2>
        <p class="modal-subtitle">{producto.producto_nombre}</p>
        <p class="modal-info">Stock actual: <strong>{producto.stock_actual}</strong> unidades</p>
      </div>
      <button class="close-button" on:click={handleClose}>
        <X size={24} />
      </button>
    </div>

    <!-- Body -->
    <form on:submit|preventDefault={handleSubmit}>
      <div class="modal-body">
        <!-- Umbral Mínimo -->
        <div class="form-group">
          <label for="umbral-minimo" class="form-label">
            Umbral Mínimo (Stock Bajo)
            <span class="label-badge badge-warning">Notifica a Managers</span>
          </label>
          <input
            type="number"
            id="umbral-minimo"
            bind:value={umbralMinimo}
            min="1"
            required
            class="form-input"
            placeholder="Ej: 10"
          />
          <p class="form-help">
            Se enviará una notificación a los managers cuando el stock llegue a este nivel o menos
          </p>
        </div>

        <!-- Umbral Crítico -->
        <div class="form-group">
          <label for="umbral-critico" class="form-label">
            Umbral Crítico (Stock Crítico)
            <span class="label-badge badge-danger">Notifica a Admins</span>
          </label>
          <input
            type="number"
            id="umbral-critico"
            bind:value={umbralCritico}
            min="0"
            required
            class="form-input"
            placeholder="Ej: 2"
          />
          <p class="form-help">
            Se enviará una notificación urgente a los admins cuando el stock llegue a este nivel o menos.
            <strong>Debe ser menor al umbral mínimo.</strong>
          </p>
        </div>

        <!-- Notificar al llegar -->
        <div class="form-group">
          <label class="checkbox-label">
            <input
              type="checkbox"
              bind:checked={notificarAlLlegar}
              class="form-checkbox"
            />
            <span>Notificar cuando se alcance el umbral</span>
          </label>
          <p class="form-help">
            Si está activado, se enviará una notificación cuando el stock llegue al umbral configurado
          </p>
        </div>

        <!-- Activo -->
        <div class="form-group">
          <label class="checkbox-label">
            <input
              type="checkbox"
              bind:checked={activo}
              class="form-checkbox"
            />
            <span>Monitoreo activo</span>
          </label>
          <p class="form-help">
            Si está activado, el sistema monitoreará automáticamente el stock de este producto
          </p>
        </div>

        <!-- Ejemplo Visual -->
        <div class="ejemplo-visual">
          <h4 class="ejemplo-title">Ejemplo visual</h4>
          <div class="ejemplo-range">
            <div class="range-bar">
              <div class="range-critico" style="width: {(umbralCritico / Math.max(producto.stock_actual, umbralMinimo, 20)) * 100}%">
                <span class="range-label">Crítico: ≤{umbralCritico}</span>
              </div>
              <div class="range-bajo" style="width: {((umbralMinimo - umbralCritico) / Math.max(producto.stock_actual, umbralMinimo, 20)) * 100}%">
                <span class="range-label">Bajo: ≤{umbralMinimo}</span>
              </div>
              <div class="range-ok">
                <span class="range-label">OK: >{umbralMinimo}</span>
              </div>
            </div>
            <div class="range-marker" style="left: {(producto.stock_actual / Math.max(producto.stock_actual, umbralMinimo, 20)) * 100}%">
              <div class="marker-line"></div>
              <div class="marker-label">Stock Actual: {producto.stock_actual}</div>
            </div>
          </div>
        </div>

        <!-- Error de validación -->
        {#if errorValidacion}
          <div class="alert-error">
            {errorValidacion}
          </div>
        {/if}
      </div>

      <!-- Footer -->
      <div class="modal-footer">
        <button type="button" class="btn btn-secondary" on:click={handleClose} disabled={guardando}>
          Cancelar
        </button>
        <button type="submit" class="btn btn-primary" disabled={guardando}>
          {#if guardando}
            Guardando...
          {:else if modo === 'crear'}
            Crear Umbral
          {:else}
            Actualizar Umbral
          {/if}
        </button>
      </div>
    </form>
  </div>
</div>

<style>
  .modal-backdrop {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0, 0, 0, 0.5);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 9999;
    padding: 20px;
  }

  .modal-content {
    background: white;
    border-radius: 12px;
    max-width: 600px;
    width: 100%;
    max-height: 90vh;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
  }

  .modal-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: 24px 24px 16px;
    border-bottom: 1px solid #e5e7eb;
  }

  .modal-title {
    font-size: 20px;
    font-weight: 700;
    color: #111827;
    margin: 0 0 4px 0;
  }

  .modal-subtitle {
    font-size: 14px;
    color: #6b7280;
    margin: 0 0 8px 0;
  }

  .modal-info {
    font-size: 13px;
    color: #9ca3af;
    margin: 0;
  }

  .close-button {
    background: none;
    border: none;
    color: #6b7280;
    cursor: pointer;
    padding: 4px;
    border-radius: 4px;
    transition: all 0.2s;
  }

  .close-button:hover {
    background: #f3f4f6;
    color: #111827;
  }

  .modal-body {
    padding: 24px;
    overflow-y: auto;
  }

  .form-group {
    margin-bottom: 20px;
  }

  .form-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 14px;
    font-weight: 600;
    color: #374151;
    margin-bottom: 8px;
  }

  .label-badge {
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
  }

  .badge-warning {
    background: #fed7aa;
    color: #92400e;
  }

  .badge-danger {
    background: #fecaca;
    color: #991b1b;
  }

  .form-input {
    width: 100%;
    padding: 10px 14px;
    border: 1px solid #d1d5db;
    border-radius: 6px;
    font-size: 14px;
    transition: all 0.2s;
  }

  .form-input:focus {
    outline: none;
    border-color: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
  }

  .form-help {
    font-size: 13px;
    color: #6b7280;
    margin: 6px 0 0 0;
  }

  .checkbox-label {
    display: flex;
    align-items: center;
    gap: 10px;
    cursor: pointer;
    font-size: 14px;
    color: #374151;
  }

  .form-checkbox {
    width: 18px;
    height: 18px;
    cursor: pointer;
  }

  /* Ejemplo Visual */
  .ejemplo-visual {
    background: #f9fafb;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 16px;
    margin-top: 24px;
  }

  .ejemplo-title {
    font-size: 14px;
    font-weight: 600;
    color: #374151;
    margin: 0 0 16px 0;
  }

  .ejemplo-range {
    position: relative;
    height: 80px;
  }

  .range-bar {
    display: flex;
    height: 40px;
    border-radius: 6px;
    overflow: hidden;
  }

  .range-critico {
    background: #fecaca;
    display: flex;
    align-items: center;
    justify-content: center;
    min-width: 60px;
  }

  .range-bajo {
    background: #fed7aa;
    display: flex;
    align-items: center;
    justify-content: center;
    min-width: 60px;
  }

  .range-ok {
    flex: 1;
    background: #d1fae5;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .range-label {
    font-size: 11px;
    font-weight: 600;
    color: #374151;
  }

  .range-marker {
    position: absolute;
    top: 0;
    transform: translateX(-50%);
  }

  .marker-line {
    width: 2px;
    height: 40px;
    background: #111827;
    margin: 0 auto;
  }

  .marker-label {
    margin-top: 4px;
    font-size: 12px;
    font-weight: 600;
    color: #111827;
    white-space: nowrap;
  }

  .alert-error {
    background: #fef2f2;
    border: 1px solid #fecaca;
    border-radius: 6px;
    padding: 12px;
    color: #991b1b;
    font-size: 14px;
    margin-top: 16px;
  }

  .modal-footer {
    display: flex;
    gap: 12px;
    justify-content: flex-end;
    padding: 16px 24px;
    border-top: 1px solid #e5e7eb;
  }

  .btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 20px;
    border: none;
    border-radius: 6px;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s;
  }

  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .btn-primary {
    background: #3b82f6;
    color: white;
  }

  .btn-primary:hover:not(:disabled) {
    background: #2563eb;
  }

  .btn-secondary {
    background: #f3f4f6;
    color: #374151;
  }

  .btn-secondary:hover:not(:disabled) {
    background: #e5e7eb;
  }

  /* Responsive */
  @media (max-width: 640px) {
    .modal-content {
      max-height: 95vh;
    }

    .modal-header,
    .modal-body,
    .modal-footer {
      padding: 16px;
    }
  }
</style>
