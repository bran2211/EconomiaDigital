import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const POST: APIRoute = async ({ request }) => {
  try {
    // Obtener el header de autorización
    const authHeader = request.headers.get('Authorization');

    // Hacer proxy al backend
    const response = await fetch(`${BACKEND_URL}/auth/logout`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader ? { 'Authorization': authHeader } : {})
      }
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'POST',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization',
      }
    });

  } catch (error) {
    console.error('Error in auth/logout proxy:', error);

    return new Response(JSON.stringify({
      detail: 'Error de conexión con el servidor'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
