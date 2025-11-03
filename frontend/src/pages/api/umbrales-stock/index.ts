import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const GET: APIRoute = async ({ request, url }) => {
  try {
    // Obtener query parameters
    const queryParams = url.search;

    // Obtener el header de autorización
    const authHeader = request.headers.get('Authorization');

    // Hacer proxy al backend
    const response = await fetch(`${BACKEND_URL}/umbrales-stock/${queryParams}`, {
      method: 'GET',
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
      }
    });

  } catch (error) {
    console.error('Error in umbrales-stock proxy:', error);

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

export const POST: APIRoute = async ({ request }) => {
  try {
    const body = await request.text();
    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/umbrales-stock/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader ? { 'Authorization': authHeader } : {})
      },
      body: body
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
      }
    });

  } catch (error) {
    console.error('Error in umbrales-stock create proxy:', error);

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
