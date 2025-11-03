import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const POST: APIRoute = async ({ request }) => {
  try {
    // Obtener el body de la petición
    const body = await request.text();

    // Hacer proxy al backend (login de USUARIOS del sistema, no clientes)
    const response = await fetch(`${BACKEND_URL}/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: body
    });

    const data = await response.json();

    // Retornar la respuesta del backend con el mismo status code
    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'POST',
        'Access-Control-Allow-Headers': 'Content-Type',
      }
    });

  } catch (error) {
    console.error('Error in user login proxy:', error);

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
