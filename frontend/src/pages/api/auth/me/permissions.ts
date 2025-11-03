import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../../config/env';

export const GET: APIRoute = async ({ request }) => {
  try {
    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/auth/me/permissions/`, {
      method: 'GET',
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
    console.error('Error in auth/me/permissions proxy:', error);

    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: 'No se pudieron cargar los permisos del usuario'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
