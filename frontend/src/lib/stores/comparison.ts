import { writable } from 'svelte/store';

export interface ComparisonProduct {
  id: string;
  name: string;
  description: string;
  price: number;
  originalPrice?: number;
  image: string;
  rating: number;
  reviewCount: number;
  inStock: boolean;
  stockCount: number;
  isNew: boolean;
  isFeatured?: boolean;
  slug: string;
  brand: string;
  category: string;
}

function createComparisonStore() {
  const { subscribe, set, update } = writable<ComparisonProduct[]>([]);

  // Load comparison from localStorage on initialization
  if (typeof window !== 'undefined') {
    const stored = localStorage.getItem('comprafacil-comparison');
    if (stored) {
      try {
        const parsed = JSON.parse(stored);
        set(parsed);
      } catch (error) {
        console.error('Error loading comparison from localStorage:', error);
        set([]);
      }
    }
  }

  return {
    subscribe,

    // Add product to comparison
    addProduct: (product: ComparisonProduct) => {
      update(products => {
        // Check if product already exists
        if (products.find(p => p.id === product.id)) {
          throw new Error('El producto ya está en la comparación');
        }

        let newProducts;

        // Check max limit (4 products)
        if (products.length >= 4) {
          throw new Error('No puedes comparar más de 4 productos al mismo tiempo');
        }

        newProducts = [...products, product];

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-comparison', JSON.stringify(newProducts));
        }

        return newProducts;
      });
    },

    // Remove product from comparison
    removeProduct: (productId: string) => {
      update(products => {
        const newProducts = products.filter(p => p.id !== productId);

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-comparison', JSON.stringify(newProducts));
        }

        return newProducts;
      });
    },

    // Clear all products
    clearAll: () => {
      set([]);
      if (typeof window !== 'undefined') {
        localStorage.removeItem('comprafacil-comparison');
      }
    },

    // Check if product is in comparison
    isInComparison: (productId: string, products: ComparisonProduct[]) => {
      return products.some(p => p.id === productId);
    },

    // Get comparison count
    getCount: (products: ComparisonProduct[]) => products.length,

    // Get max count allowed
    getMaxCount: () => 4,

    // Check if can add more products
    canAddMore: (products: ComparisonProduct[]) => products.length < 4
  };
}

export const comparisonStore = createComparisonStore();