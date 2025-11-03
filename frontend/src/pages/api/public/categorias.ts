import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const GET: APIRoute = async ({ url }) => {
  try {
    const searchParams = url.searchParams.toString();
    const queryString = searchParams ? `?${searchParams}` : '';

    const response = await fetch(`${BACKEND_URL}/public/categorias/${queryString}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      }
    });

    if (!response.ok) {
      throw new Error(`Backend error: ${response.status} ${response.statusText}`);
    }

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }
    });

  } catch (error) {
    console.error('Error in categorias proxy:', error);

    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: 'No se pudieron cargar las categorías'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
