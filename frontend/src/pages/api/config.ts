import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../config/env';

export const GET: APIRoute = async ({ request }) => {
  try {
    // Hacer proxy al backend
    const response = await fetch(`${BACKEND_URL}/configuraciones/`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      console.error('Error from backend:', response.status, response.statusText);

      // Fallback configuration en caso de error del backend
      const fallbackConfig = {
        id: 1,
        nombre_empresa: 'CompraFácil INSSA',
        logo_url: null,
        telefono: '+502 2222-3333',
        correo: 'info@comprafacil.com.gt',
        direccion: 'Guatemala, Guatemala',
        moneda: 'GTQ',
        color_primario: '#0303b5',
        color_secundario: '#f59e0b',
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
          'Content-Type': 'application/json',
          'Cache-Control': 'no-cache',
        },
      });
    }

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
        'Cache-Control': 'public, max-age=300', // Cache por 5 minutos
      },
    });

  } catch (error) {
    console.error('Error in config proxy:', error);

    // Fallback configuration en caso de error de red
    const fallbackConfig = {
      id: 1,
      nombre_empresa: 'CompraFácil INSSA',
      logo_url: null,
      telefono: '+502 2222-3333',
      correo: 'info@comprafacil.com.gt',
      direccion: 'Guatemala, Guatemala',
      moneda: 'GTQ',
      color_primario: '#0303b5',
      color_secundario: '#f59e0b',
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
        'Content-Type': 'application/json',
        'Cache-Control': 'no-cache',
      },
    });
  }
};

export const PATCH: APIRoute = async ({ request }) => {
  try {
    const body = await request.json();

    const response = await fetch(`${BACKEND_URL}/configuraciones/`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => null);
      return new Response(JSON.stringify({
        error: 'Error updating configuration',
        details: errorData
      }), {
        status: response.status,
        headers: {
          'Content-Type': 'application/json',
        },
      });
    }

    const data = await response.json();

    return new Response(JSON.stringify(data), {
      status: 200,
      headers: {
        'Content-Type': 'application/json',
      },
    });

  } catch (error) {
    console.error('Error in config update proxy:', error);

    return new Response(JSON.stringify({
      error: 'Internal server error',
      message: error instanceof Error ? error.message : 'Unknown error'
    }), {
      status: 500,
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }
};
