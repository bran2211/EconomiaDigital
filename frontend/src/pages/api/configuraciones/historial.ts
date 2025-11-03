import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const GET: APIRoute = async ({ request, url }) => {
  try {
    // Get query parameters
    const searchParams = url.searchParams;
    const limit = searchParams.get('limit') || '50';

    const response = await fetch(`${BACKEND_URL}/configuraciones/historial?limit=${limit}`, {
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
        'Access-Control-Allow-Methods': 'GET',
        'Access-Control-Allow-Headers': 'Content-Type',
      }
    });

  } catch (error) {
    console.error('Error in historial configuraciones proxy:', error);

    // Return empty history on error
    return new Response(JSON.stringify({ historial: [] }), {
      status: 200,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
