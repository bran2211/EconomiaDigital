import type { APIRoute } from 'astro';
import { BACKEND_URL } from '../../../../config/env';

export const POST: APIRoute = async ({ params, request, cookies }) => {
  const { id } = params;

  try {
    const body = await request.json();
    const token = cookies.get('access_token')?.value;

    if (!token) {
      return new Response(JSON.stringify({ error: 'No autenticado' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' }
      });
    }

    const response = await fetch(`${BACKEND_URL}/cajas/${id}/cerrar/comprobante`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(body)
    });

    if (!response.ok) {
      const error = await response.text();
      console.error('Error al generar comprobante:', error);
      return new Response(error, {
        status: response.status,
        headers: { 'Content-Type': 'application/json' }
      });
    }

    // Obtener el PDF como blob y retornarlo
    const pdfBlob = await response.blob();
    const contentDisposition = response.headers.get('Content-Disposition');

    return new Response(pdfBlob, {
      status: 200,
      headers: {
        'Content-Type': 'application/pdf',
        'Content-Disposition': contentDisposition || 'attachment; filename=comprobante.pdf'
      }
    });
  } catch (error) {
    console.error('Error en endpoint de comprobante:', error);
    return new Response(JSON.stringify({ error: 'Error interno del servidor' }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};
