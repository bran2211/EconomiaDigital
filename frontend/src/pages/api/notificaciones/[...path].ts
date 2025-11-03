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

    if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
      const body = await request.text();
      if (body) {
        fetchOptions.body = body;
      }
    }

    const response = await fetch(`${BACKEND_URL}/notificaciones/${path}${queryString}`, fetchOptions);
    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
      }
    });
  } catch (error) {
    console.error('Error in notificaciones proxy:', error);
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
