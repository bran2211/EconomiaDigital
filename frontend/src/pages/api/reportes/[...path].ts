import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

const handleRequest = async (request: Request, path: string, method: string) => {
  try {
    const authHeader = request.headers.get('Authorization');
    const url = new URL(request.url);
    const queryString = url.search;

    const fetchOptions: RequestInit = {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader && { 'Authorization': authHeader }),
      }
    };

    if (['POST', 'PUT', 'PATCH'].includes(method)) {
      fetchOptions.body = await request.text();
    }

    const response = await fetch(`${BACKEND_URL}/reportes/${path}${queryString}`, fetchOptions);

    // Check if the response is a PDF
    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('application/pdf')) {
      const blob = await response.blob();
      return new Response(blob, {
        status: response.status,
        headers: {
          'Content-Type': 'application/pdf',
          'Content-Disposition': response.headers.get('Content-Disposition') || 'attachment',
          'Access-Control-Allow-Origin': '*',
        }
      });
    }

    // Otherwise, handle as JSON
    const data = await response.json();
    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }
    });
  } catch (error) {
    console.error('Error in reportes proxy:', error);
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
