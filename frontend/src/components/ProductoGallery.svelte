<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { 
    Upload, 
    Image as ImageIcon, 
    Trash2, 
    Star, 
    Plus,
    X,
    AlertCircle,
    Check
  } from 'lucide-svelte';
  import { productosAPI, type ProductoImagen } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import ConfirmDeleteImageModal from './ConfirmDeleteImageModal.svelte';

  const dispatch = createEventDispatcher<{
    imageUploaded: ProductoImagen[];
    imageDeleted: number;
    principalChanged: number;
    imagesChanged: void;
  }>();

  export let productoId: number | null = null;
  export let imagenes: ProductoImagen[] = [];
  export let readonly = false;

  // Upload state
  let isDragOver = false;
  let uploadingFiles: UploadingFile[] = [];
  let fileInput: HTMLInputElement;

  // Delete confirmation state
  let showDeleteConfirm = false;
  let imageToDelete: ProductoImagen | null = null;
  let deletingImage = false;

  interface UploadingFile {
    file: File;
    name: string;
    size: string;
    preview: string;
    progress: number;
    error?: string;
    completed: boolean;
  }

  // File validation
  const ACCEPTED_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];
  const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5MB

  function formatFileSize(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  function validateFile(file: File): string | null {
    if (!ACCEPTED_TYPES.includes(file.type)) {
      return `Tipo de archivo no permitido. Solo se aceptan: ${ACCEPTED_TYPES.join(', ')}`;
    }
    
    if (file.size > MAX_FILE_SIZE) {
      return `El archivo es demasiado grande. Tamaño máximo: ${formatFileSize(MAX_FILE_SIZE)}`;
    }

    return null;
  }

  function createFilePreview(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = (e) => resolve(e.target?.result as string);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  }

  async function processFiles(files: FileList) {
    if (!productoId) {
      notifications.error('No se puede subir imágenes sin un producto seleccionado');
      return;
    }

    const validFiles: File[] = [];
    const newUploadingFiles: UploadingFile[] = [];

    // Process and validate files
    for (const file of Array.from(files)) {
      const error = validateFile(file);
      const preview = await createFilePreview(file);
      
      const uploadingFile: UploadingFile = {
        file,
        name: file.name,
        size: formatFileSize(file.size),
        preview,
        progress: 0,
        error,
        completed: false
      };

      newUploadingFiles.push(uploadingFile);
      
      if (!error) {
        validFiles.push(file);
      }
    }

    uploadingFiles = [...uploadingFiles, ...newUploadingFiles];

    // Upload valid files
    if (validFiles.length > 0) {
      await uploadFiles(validFiles);
    }
  }

  async function uploadFiles(files: File[]) {
    if (!productoId) return;

    try {
      // Update progress for all files to show they're uploading
      uploadingFiles = uploadingFiles.map(uf => 
        files.some(f => f.name === uf.file.name) 
          ? { ...uf, progress: 10 } 
          : uf
      );

      // Simulate progress updates
      const progressInterval = setInterval(() => {
        uploadingFiles = uploadingFiles.map(uf => {
          if (files.some(f => f.name === uf.file.name) && !uf.completed && !uf.error) {
            return { ...uf, progress: Math.min(uf.progress + 10, 90) };
          }
          return uf;
        });
      }, 200);

      // Upload to backend
      const newImages = await productosAPI.uploadImages(productoId, files);

      clearInterval(progressInterval);

      // Mark as completed
      uploadingFiles = uploadingFiles.map(uf => 
        files.some(f => f.name === uf.file.name) 
          ? { ...uf, progress: 100, completed: true } 
          : uf
      );

      // Clear completed files after a delay
      setTimeout(() => {
        uploadingFiles = uploadingFiles.filter(uf => !uf.completed);
      }, 2000);

      dispatch('imageUploaded', newImages);
      notifications.success(`${newImages.length} imagen(es) subida(s) exitosamente`);

    } catch (error) {
      // Mark failed uploads with error
      uploadingFiles = uploadingFiles.map(uf => 
        files.some(f => f.name === uf.file.name) 
          ? { ...uf, error: error instanceof Error ? error.message : 'Error desconocido', progress: 0 } 
          : uf
      );

      console.error('Upload error:', error);
      notifications.error('Error al subir imágenes: ' + (error instanceof Error ? error.message : 'Error desconocido'));
    }
  }

  async function handleSetPrincipal(imagen: ProductoImagen) {
    if (!productoId || readonly) return;

    try {
      await productosAPI.setMainImage(productoId, imagen.id);
      dispatch('principalChanged', imagen.id);
      dispatch('imagesChanged');
      notifications.success('Imagen principal actualizada');
    } catch (error) {
      console.error('Error setting main image:', error);
      notifications.error('Error al establecer imagen principal');
    }
  }

  function openDeleteConfirm(imagen: ProductoImagen) {
    if (!productoId || readonly) return;
    imageToDelete = imagen;
    showDeleteConfirm = true;
  }

  async function confirmDeleteImage() {
    if (!productoId || !imageToDelete || deletingImage) return;

    deletingImage = true;
    try {
      await productosAPI.removeImage(productoId, imageToDelete.id);
      dispatch('imageDeleted', imageToDelete.id);
      dispatch('imagesChanged');
      notifications.success('Imagen eliminada exitosamente');
      
      // Reset state
      showDeleteConfirm = false;
      imageToDelete = null;
    } catch (error) {
      console.error('Error deleting image:', error);
      notifications.error('Error al eliminar imagen');
    } finally {
      deletingImage = false;
    }
  }

  function cancelDeleteImage() {
    if (deletingImage) return;
    showDeleteConfirm = false;
    imageToDelete = null;
  }

  function handleDragOver(event: DragEvent) {
    if (readonly) return;
    event.preventDefault();
    isDragOver = true;
  }

  function handleDragLeave(event: DragEvent) {
    if (readonly) return;
    event.preventDefault();
    isDragOver = false;
  }

  function handleDrop(event: DragEvent) {
    if (readonly) return;
    event.preventDefault();
    isDragOver = false;

    const files = event.dataTransfer?.files;
    if (files) {
      processFiles(files);
    }
  }

  function handleFileSelect(event: Event) {
    const files = (event.target as HTMLInputElement).files;
    if (files) {
      processFiles(files);
    }
    // Clear input value to allow re-selecting same file
    if (fileInput) fileInput.value = '';
  }

  function openFileDialog(event?: Event) {
    if (readonly || !productoId) return;
    
    // Solo procesar eventos reales (no sintéticos generados por fileInput.click)
    if (event && !event.isTrusted) {
      return;
    }
    
    if (event) {
      event.preventDefault();
      event.stopPropagation();
    }
    
    fileInput?.click();
  }

  function removeUploadingFile(index: number) {
    uploadingFiles = uploadingFiles.filter((_, i) => i !== index);
  }
</script>

<div class="space-y-4">
  <!-- Upload Area -->
  {#if !readonly}
    <div class="space-y-4">
      <!-- Drag & Drop Area -->
      <div
        class="relative border-2 border-dashed rounded-lg p-6 text-center transition-colors {isDragOver 
          ? 'border-blue-500 bg-blue-50' 
          : 'border-gray-300 hover:border-gray-400'} {!productoId ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}"
        on:dragover={handleDragOver}
        on:dragleave={handleDragLeave}
        on:drop={handleDrop}
        on:click={(e) => openFileDialog(e)}
        role="button"
        tabindex="0"
        aria-label="Área de carga de imágenes"
      >
        <input
          bind:this={fileInput}
          type="file"
          multiple
          accept={ACCEPTED_TYPES.join(',')}
          class="hidden"
          disabled={!productoId}
          on:change={handleFileSelect}
        />
        
        <div class="space-y-4">
          <div class="flex justify-center">
            <Upload class="h-12 w-12 text-gray-400" />
          </div>
          <div>
            <p class="text-lg font-medium text-gray-900">
              {isDragOver ? 'Suelta las imágenes aquí' : 'Subir imágenes de producto'}
            </p>
            <p class="text-sm text-gray-500 mt-1">
              Arrastra y suelta archivos aquí, o haz clic para seleccionar
            </p>
          </div>
          <div class="text-xs text-gray-400 space-y-1">
            <p>Formatos aceptados: JPG, PNG, WebP</p>
            <p>Tamaño máximo: {formatFileSize(MAX_FILE_SIZE)} por archivo</p>
          </div>
        </div>
      </div>

      <!-- Upload Progress -->
      {#if uploadingFiles.length > 0}
        <div class="space-y-3">
          <h4 class="text-sm font-medium text-gray-900">Subiendo archivos</h4>
          {#each uploadingFiles as uploadingFile, index}
            <div class="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
              <!-- Preview -->
              <img 
                src={uploadingFile.preview} 
                alt="Preview" 
                class="w-10 h-10 rounded object-cover flex-shrink-0"
              />
              
              <!-- Info -->
              <div class="flex-1 min-w-0">
                <div class="text-sm font-medium text-gray-900 truncate">
                  {uploadingFile.name}
                </div>
                <div class="text-xs text-gray-500">
                  {uploadingFile.size}
                </div>
                
                <!-- Progress bar or error -->
                {#if uploadingFile.error}
                  <div class="flex items-center gap-1 text-xs text-red-600 mt-1">
                    <AlertCircle class="w-3 h-3" />
                    {uploadingFile.error}
                  </div>
                {:else if uploadingFile.completed}
                  <div class="flex items-center gap-1 text-xs text-green-600 mt-1">
                    <Check class="w-3 h-3" />
                    Completado
                  </div>
                {:else}
                  <div class="mt-1">
                    <div class="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        class="bg-blue-600 h-2 rounded-full transition-all" 
                        style="width: {uploadingFile.progress}%"
                      ></div>
                    </div>
                    <div class="text-xs text-gray-500 mt-1">
                      {uploadingFile.progress}%
                    </div>
                  </div>
                {/if}
              </div>
              
              <!-- Remove button -->
              <button
                type="button"
                on:click={() => removeUploadingFile(index)}
                class="flex-shrink-0 p-1 text-gray-400 hover:text-red-600 transition-colors"
              >
                <X class="w-4 h-4" />
              </button>
            </div>
          {/each}
        </div>
      {/if}
    </div>
  {/if}

  <!-- Images Gallery -->
  {#if imagenes.length > 0}
    <div class="space-y-4">
      <div class="flex items-center justify-between">
        <h4 class="text-sm font-medium text-gray-900 flex items-center gap-2">
          <ImageIcon class="w-4 h-4" />
          Imágenes del producto ({imagenes.length})
        </h4>
        {#if !readonly}
          <button
            type="button"
            disabled={!productoId}
            on:click={(e) => openFileDialog(e)}
            class="inline-flex items-center gap-2 px-3 py-1 text-xs font-medium text-blue-600 border border-blue-200 rounded-md hover:bg-blue-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Plus class="w-3 h-3" />
            Agregar más
          </button>
        {/if}
      </div>

      <!-- Images Grid -->
      <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
        {#each imagenes as imagen (imagen.id)}
          <div class="relative group bg-white border border-gray-200 rounded-lg overflow-hidden shadow-sm hover:shadow-md transition-shadow">
            <!-- Image -->
            <div class="aspect-square">
              <img 
                src={imagen.url} 
                alt="Imagen del producto"
                class="w-full h-full object-cover"
                loading="lazy"
                on:error={(e) => console.error('Error loading image:', imagen.url, e)}
                on:load={() => console.log('Image loaded successfully:', imagen.url)}
              />
            </div>
            
            <!-- Principal Badge -->
            {#if imagen.es_principal}
              <div class="absolute top-2 left-2">
                <span class="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                  <Star class="w-3 h-3 fill-current" />
                  Principal
                </span>
              </div>
            {/if}

            <!-- Actions -->
            {#if !readonly}
              <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-50 transition-opacity flex items-center justify-center">
                <div class="opacity-0 group-hover:opacity-100 transition-opacity flex gap-2">
                  <!-- Set as principal -->
                  {#if !imagen.es_principal}
                    <button
                      type="button"
                      on:click={() => handleSetPrincipal(imagen)}
                      class="p-2 bg-white text-yellow-600 rounded-full hover:bg-yellow-50 transition-colors"
                      title="Establecer como principal"
                    >
                      <Star class="w-4 h-4" />
                    </button>
                  {/if}
                  
                  <!-- Delete -->
                  <button
                    type="button"
                    on:click={() => openDeleteConfirm(imagen)}
                    class="p-2 bg-white text-red-600 rounded-full hover:bg-red-50 transition-colors"
                    title="Eliminar imagen"
                  >
                    <Trash2 class="w-4 h-4" />
                  </button>
                </div>
              </div>
            {/if}

            <!-- Order number -->
            <div class="absolute bottom-2 right-2">
              <span class="inline-flex items-center justify-center w-6 h-6 bg-white text-xs font-medium text-gray-600 rounded-full shadow-sm">
                {imagen.orden}
              </span>
            </div>
          </div>
        {/each}
      </div>

      <!-- TODO: Drag & Drop reordering -->
      <!-- <div class="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-md">
        <p class="text-sm text-blue-800">
          <strong>TODO:</strong> Implementar reordenamiento por drag & drop cuando el backend soporte el endpoint de reorden de imágenes.
        </p>
      </div> -->
    </div>
  {:else if productoId}
    <!-- Empty state -->
    <div class="text-center py-8">
      <ImageIcon class="mx-auto h-12 w-12 text-gray-400 mb-4" />
      <p class="text-sm text-gray-500 mb-2">
        No hay imágenes para este producto
      </p>
      {#if !readonly}
        <button
          type="button"
          on:click={(e) => openFileDialog(e)}
          class="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-blue-600 border border-blue-200 rounded-md hover:bg-blue-50"
        >
          <Plus class="w-4 h-4" />
          Subir primera imagen
        </button>
      {/if}
    </div>
  {:else}
    <!-- No product selected -->
    <div class="text-center py-8">
      <ImageIcon class="mx-auto h-12 w-12 text-gray-400 mb-4" />
      <p class="text-sm text-gray-500">
        Selecciona un producto para gestionar sus imágenes
      </p>
    </div>
  {/if}
</div>

<!-- Delete Confirmation Modal -->
{#if showDeleteConfirm && imageToDelete}
  <ConfirmDeleteImageModal
    imagen={imageToDelete}
    loading={deletingImage}
    on:confirm={confirmDeleteImage}
    on:cancel={cancelDeleteImage}
  />
{/if}