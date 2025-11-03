/**
 * API endpoint para subir comprobantes de transferencia a pedidos.
 *
 * Este endpoint actúa como proxy hacia el backend, manejando la subida
 * de archivos de comprobante de transferencia bancaria.
 */

import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../../config/env';

export const POST: APIRoute = async ({ params, request }) => {
  try {
    const { id } = params;

    if (!id) {
      return new Response(JSON.stringify({
        success: false,
        error: 'ID del pedido requerido'
      }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' }
      });
    }

    // Verificar autenticación
    const authHeader = request.headers.get('Authorization');
    if (!authHeader) {
      return new Response(JSON.stringify({
        success: false,
        error: 'Token de autorización requerido'
      }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' }
      });
    }

    // Obtener el FormData del request original
    const formData = await request.formData();

    // Reenviar el request al backend con los mismos headers y datos
    const backendResponse = await fetch(`${BACKEND_URL}/pedidos/${id}/comprobante`, {
      method: 'POST',
      headers: {
        'Authorization': authHeader
      },
      body: formData
    });

    const result = await backendResponse.json();

    // Reenviar la respuesta del backend con el mismo status
    return new Response(JSON.stringify(result), {
      status: backendResponse.status,
      headers: { 'Content-Type': 'application/json' }
    });

  } catch (error) {
    console.error('Error en endpoint comprobante:', error);

    return new Response(JSON.stringify({
      success: false,
      error: 'Error interno del servidor',
      details: error instanceof Error ? error.message : 'Error desconocido'
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};
