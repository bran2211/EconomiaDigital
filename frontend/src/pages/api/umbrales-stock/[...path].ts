import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../config/env';

export const GET: APIRoute = async ({ params, request, url }) => {
  try {
    const { path } = params;

    const queryParams = url.search;
    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/umbrales-stock/${path}${queryParams}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader ? { 'Authorization': authHeader } : {})
      }
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: { 'Content-Type': 'application/json' }
    });

  } catch (error) {
    console.error('Error in umbrales-stock path proxy:', error);
    return new Response(JSON.stringify({
      detail: 'Error de conexión con el servidor'
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};

export const PUT: APIRoute = async ({ params, request }) => {
  try {
    const { path } = params;

    const body = await request.text();
    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/umbrales-stock/${path}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader ? { 'Authorization': authHeader } : {})
      },
      body: body
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: { 'Content-Type': 'application/json' }
    });

  } catch (error) {
    console.error('Error in umbrales-stock update proxy:', error);
    return new Response(JSON.stringify({
      detail: 'Error de conexión con el servidor'
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};

export const DELETE: APIRoute = async ({ params, request }) => {
  try {
    const { path } = params;

    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/umbrales-stock/${path}`, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
        ...(authHeader ? { 'Authorization': authHeader } : {})
      }
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: { 'Content-Type': 'application/json' }
    });

  } catch (error) {
    console.error('Error in umbrales-stock delete proxy:', error);
    return new Response(JSON.stringify({
      detail: 'Error de conexión con el servidor'
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};

export const POST: APIRoute = async ({ params, request }) => {
  try {
    const { path } = params;

    const body = await request.text();
    const authHeader = request.headers.get('Authorization');

    const response = await fetch(`${BACKEND_URL}/umbrales-stock/${path}`, {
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
      headers: { 'Content-Type': 'application/json' }
    });

  } catch (error) {
    console.error('Error in umbrales-stock post proxy:', error);
    return new Response(JSON.stringify({
      detail: 'Error de conexión con el servidor'
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};
