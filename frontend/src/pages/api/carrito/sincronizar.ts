import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const POST: APIRoute = async ({ request }) => {
  try {
    const authHeader = request.headers.get('Authorization');
    const body = await request.text();

    const response = await fetch(`${BACKEND_URL}/carrito/sincronizar/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader && { 'Authorization': authHeader }),
      },
      body: body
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
    console.error('Error in carrito/sincronizar proxy:', error);

    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: 'No se pudo sincronizar el carrito'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
