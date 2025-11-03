# ✅ Logo de Venta desde MinIO - Implementación Completa

## 📋 Cambios Realizados

### 1. **Servicio PDF Actualizado** (`backend/app/infrastructure/services/pdf_service.py`)

#### Cambios principales:
- ✅ Método `generate_venta_pdf()` ahora es **async**
- ✅ Acepta parámetro `config: Optional[ConfiguracionOut]` con la configuración del sistema
- ✅ **Logo cargado desde MinIO**: Descarga la imagen del logo desde la URL de MinIO
- ✅ **Información de empresa dinámica**: Usa datos de configuración (nombre, dirección, teléfono, email)

#### Código del logo desde MinIO:
```python
async def _build_header(self, venta: VentaResponse, config: Optional[ConfiguracionOut] = None) -> List:
    """Build PDF header with logo from MinIO"""
    elements = []

    # Logo from MinIO if available
    if config and config.logo_url:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(config.logo_url, timeout=5.0)
                if response.status_code == 200:
                    logo_buffer = io.BytesIO(response.content)
                    logo = Image(logo_buffer, width=2*inch, height=1*inch)
                    logo.hAlign = 'CENTER'
                    elements.append(logo)
                    elements.append(Spacer(1, 10))
        except Exception as e:
            # Si falla la carga del logo, continuar sin él
            print(f"Error al cargar logo desde MinIO: {e}")

    # ... resto del header
```

#### Información de empresa dinámica:
```python
def _build_company_info(self, config: Optional[ConfiguracionOut] = None) -> List:
    """Build company information section from configuration"""
    # Company info from config or defaults
    company_name = config.nombre_empresa if config else 'CompraFácil E-commerce'
    direccion = config.direccion if config else 'Guatemala, Guatemala'
    telefono = config.telefono if config else 'Tel: +502 1234-5678'
    email = config.email if config else 'info@comprafacil.com'

    # ... construir tabla con esta información
```

### 2. **Endpoint de Venta PDF** (`backend/app/presentation/api/ventas.py`)

#### Cambios:
- ✅ Obtiene la configuración del sistema antes de generar el PDF
- ✅ Pasa la configuración al servicio PDF
- ✅ Usa `await` para llamar al método async `generate_venta_pdf()`

```python
@router.get("/{venta_id}/pdf")
async def generate_venta_pdf(
    venta_id: int = Path(..., description="ID de la venta"),
    venta_use_case: VentaUseCase = Depends(get_venta_use_case),
) -> Response:
    # Obtener configuración del sistema
    from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
    from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl

    config_repo = ConfiguracionRepositoryImpl(venta_use_case.db)
    config_use_case = ConfiguracionUseCases(config_repo)
    config = await config_use_case.get_configuracion()

    # Importar el servicio PDF
    from app.infrastructure.services.pdf_service import PDFService
    pdf_service = PDFService()

    # Generar PDF con configuración
    pdf_bytes = await pdf_service.generate_venta_pdf(
        venta=venta_completa.venta,
        detalles=venta_completa.detalles,
        cliente_nombre=getattr(venta_completa.venta, "cliente_nombre", None),
        vendedor_nombre=getattr(venta_completa.venta, "vendedor_nombre", None),
        sucursal_nombre=getattr(venta_completa.venta, "sucursal_nombre", None),
        caja_nombre=getattr(venta_completa.venta, "caja_nombre", None),
        config=config  # <-- Configuración con logo de MinIO
    )
    # ...
```

### 3. **Dependencias** (`backend/pyproject.toml`)

- ✅ Agregado `httpx = "^0.27.0"` para descargar imágenes desde MinIO

## 🔄 Flujo Completo

1. **Admin sube logo**:
   ```bash
   POST /configuraciones/upload-logo
   # Logo se guarda en MinIO: http://localhost:9000/productos/logos/20250103120000-abc123.png
   ```

2. **Configuración se actualiza**:
   ```bash
   PATCH /configuraciones
   {
     "logo_url": "http://localhost:9000/productos/logos/20250103120000-abc123.png"
   }
   ```

3. **PDF de venta se genera**:
   ```bash
   GET /ventas/{id}/pdf
   ```

4. **Servicio PDF**:
   - Obtiene configuración del sistema
   - Descarga logo desde MinIO usando `httpx`
   - Convierte imagen a objeto `Image` de ReportLab
   - Incluye logo en el PDF (2" x 1")
   - Usa información de empresa de la configuración

5. **Usuario descarga PDF** con:
   - ✅ Logo de la empresa desde MinIO
   - ✅ Nombre de empresa dinámico
   - ✅ Dirección, teléfono y email configurados
   - ✅ Información completa de la venta

## 📦 Estructura del PDF

```
┌─────────────────────────────┐
│    [LOGO DESDE MINIO]       │  <- Cargado desde http://localhost:9000/productos/logos/...
├─────────────────────────────┤
│   COMPROBANTE DE VENTA      │
│      Venta #VEN-001         │
│   Fecha: 03/01/2025 14:30   │
├─────────────────────────────┤
│      CompraFácil SRL        │  <- Desde config.nombre_empresa
│  Ciudad de Guatemala, GT    │  <- Desde config.direccion
│    Tel: +502 2234-5678      │  <- Desde config.telefono
│  ventas@comprafacil.com     │  <- Desde config.email
├─────────────────────────────┤
│  Estado: CONFIRMADO         │
│  Cliente: Juan Pérez        │
│  Vendedor: María López      │
│  ...                        │
└─────────────────────────────┘
```

## ✅ Verificación

### 1. Instalar dependencias
```bash
cd backend/
poetry install
# O si usas pip:
pip install httpx
```

### 2. Subir logo a MinIO
```bash
curl -X POST "http://localhost:8000/configuraciones/upload-logo" \
  -F "logo=@/path/to/logo.png"

# Respuesta:
# {"logo_url":"http://localhost:9000/productos/logos/20250103120000-abc123.png"}
```

### 3. Actualizar configuración con logo
```bash
curl -X PATCH "http://localhost:8000/configuraciones" \
  -H "Content-Type: application/json" \
  -d '{
    "logo_url": "http://localhost:9000/productos/logos/20250103120000-abc123.png",
    "nombre_empresa": "Mi Empresa SRL",
    "direccion": "Ciudad de Guatemala, Guatemala",
    "telefono": "+502 2234-5678",
    "email": "info@miempresa.com"
  }'
```

### 4. Generar PDF de venta
```bash
curl "http://localhost:8000/ventas/1/pdf" -o venta_1.pdf
```

### 5. Abrir PDF y verificar
- ✅ Logo aparece en el header
- ✅ Nombre de empresa correcto
- ✅ Dirección, teléfono y email actualizados

## 🐛 Solución de Problemas

### Logo no aparece en PDF

1. **Verificar que MinIO está corriendo**:
   ```bash
   docker ps | grep minio
   ```

2. **Verificar que el logo existe en MinIO**:
   ```bash
   curl -I "http://localhost:9000/productos/logos/20250103120000-abc123.png"
   # Debe retornar HTTP 200
   ```

3. **Verificar configuración tiene logo_url**:
   ```bash
   curl "http://localhost:8000/configuraciones" | jq '.logo_url'
   ```

4. **Revisar logs del backend**:
   ```bash
   # Buscar: "Error al cargar logo desde MinIO"
   ```

### Error "module 'httpx' not found"

```bash
cd backend/
poetry install
# O:
pip install httpx
```

### Logo se ve distorsionado

Ajustar dimensiones en `pdf_service.py`:
```python
logo = Image(logo_buffer, width=3*inch, height=1.5*inch)  # Ajustar según necesidad
```

### Timeout al descargar logo

Aumentar timeout en `pdf_service.py`:
```python
response = await client.get(config.logo_url, timeout=10.0)  # 10 segundos
```

## 📊 Resumen

| Característica | Estado | Ubicación |
|---------------|--------|-----------|
| Logo desde MinIO | ✅ Implementado | `pdf_service.py:130-147` |
| Info empresa dinámica | ✅ Implementado | `pdf_service.py:167-197` |
| Upload logo a MinIO | ✅ Implementado | `configuraciones.py:78-117` |
| Endpoint PDF async | ✅ Actualizado | `ventas.py:509-563` |
| Dependencia httpx | ✅ Agregada | `pyproject.toml:28` |

## 🎯 Próximos Pasos

1. ✅ **Completado**: Logo de venta desde MinIO
2. ⏳ **Pendiente**: Migrar imágenes de productos a MinIO
3. ⏳ **Pendiente**: Cargar comprobantes de pago a MinIO
4. ⏳ **Pendiente**: Implementar caché de logos para mejorar performance
5. ⏳ **Pendiente**: Agregar watermark al PDF con logo transparente

## 📞 Soporte

- Ver `MINIO_SETUP.md` para configuración de MinIO
- Ver `RESUMEN_MINIO.md` para información general de S3
