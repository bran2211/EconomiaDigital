import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const POST: APIRoute = async ({ request }) => {
  try {
    // Get authorization header
    const authHeader = request.headers.get('Authorization');

    // Forward the request to backend with the same FormData
    const response = await fetch(`${BACKEND_URL}/configuraciones/upload-logo`, {
      method: 'POST',
      body: await request.formData(), // Forward the FormData directly
      headers: {
        ...(authHeader ? { 'Authorization': authHeader } : {})
      }
      // Don't set Content-Type header - let browser set it with boundary
    });

    // Get response data
    const data = await response.json();

    // Return response with same status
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
    console.error('Error in upload-logo proxy:', error);

    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: 'No se pudo procesar el upload del logo'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
}
