import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../../config/env';

export const DELETE: APIRoute = async ({ params, request }) => {
  try {
    const { id } = params;
    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/carrito/remover/${id}/`, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader && { 'Authorization': authHeader }),
      }
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }
    });

  } catch (error) {
    console.error('Error in carrito/remover proxy:', error);

    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: 'No se pudo remover el producto del carrito'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
