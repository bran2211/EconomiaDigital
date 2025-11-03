import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../config/env';

export const GET: APIRoute = async ({ request }) => {
  try {
    const response = await fetch(`${BACKEND_URL}/configuraciones/`, {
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
        'Access-Control-Allow-Methods': 'GET, PATCH, POST',
        'Access-Control-Allow-Headers': 'Content-Type',
      }
    });

  } catch (error) {
    console.error('Error in configuraciones proxy:', error);

    // Fallback configuration
    const fallbackConfig = {
      id: 1,
      nombre_empresa: 'CompraFácil INSSA',
      logo_url: null,
      telefono: '+502 2222-3333',
      correo: 'info@comprafacil.com.gt',
      direccion: 'Guatemala, Guatemala',
      moneda: 'GTQ',
      facebook_url: 'https://facebook.com/comprafacil',
      instagram_url: 'https://instagram.com/comprafacil',
      tiktok_url: 'https://tiktok.com/@comprafacil',
      terms_url: null,
      privacy_url: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };

    return new Response(JSON.stringify(fallbackConfig), {
      status: 200,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};

export const PATCH: APIRoute = async ({ request }) => {
  try {
    const body = await request.text();

    const response = await fetch(`${BACKEND_URL}/configuraciones/`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: body
    });

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: response.status,
      headers: {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, PATCH, POST',
        'Access-Control-Allow-Headers': 'Content-Type',
      }
    });

  } catch (error) {
    console.error('Error in configuraciones update proxy:', error);

    return new Response(JSON.stringify({
      error: 'Error interno del servidor',
      detail: 'No se pudo actualizar la configuración'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json'
      }
    });
  }
};
