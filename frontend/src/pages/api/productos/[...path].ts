import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

const handleRequest = async (request: Request, path: string, method: string) => {
  try {
    const authHeader = request.headers.get('Authorization');
    const url = new URL(request.url);
    const queryString = url.search;
    const contentType = request.headers.get('Content-Type');

    // Detect if this is a multipart/form-data request (image upload)
    const isMultipart = contentType?.includes('multipart/form-data');

    const fetchOptions: RequestInit = {
      method,
      headers: {
        ...(authHeader && { 'Authorization': authHeader }),
        // Only add Content-Type for non-multipart requests
        ...(!isMultipart && { 'Content-Type': 'application/json' }),
      }
    };

    if (['POST', 'PUT', 'PATCH'].includes(method)) {
      if (isMultipart) {
        // For multipart/form-data, pass the FormData directly
        fetchOptions.body = await request.formData();
      } else {
        // For JSON, use text
        fetchOptions.body = await request.text();
      }
    }

    const response = await fetch(`${BACKEND_URL}/productos/${path}${queryString}`, fetchOptions);
    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }
    });
  } catch (error) {
    console.error('Error in productos proxy:', error);
    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: error instanceof Error ? error.message : 'Error desconocido'
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};

export const GET: APIRoute = async ({ params, request }) => {
  return handleRequest(request, params.path || '', 'GET');
};

export const POST: APIRoute = async ({ params, request }) => {
  return handleRequest(request, params.path || '', 'POST');
};

export const PUT: APIRoute = async ({ params, request }) => {
  return handleRequest(request, params.path || '', 'PUT');
};

export const PATCH: APIRoute = async ({ params, request }) => {
  return handleRequest(request, params.path || '', 'PATCH');
};

export const DELETE: APIRoute = async ({ params, request }) => {
  return handleRequest(request, params.path || '', 'DELETE');
};
