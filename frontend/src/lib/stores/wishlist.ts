import { writable } from 'svelte/store';

export interface WishlistItem {
  id: string;
  name: string;
  price: number;
  originalPrice?: number;
  image: string;
  slug: string;
  brand: string;
  category: string;
  rating: number;
  inStock: boolean;
  addedAt: Date;
}

function createWishlistStore() {
  const { subscribe, set, update } = writable<WishlistItem[]>([]);

  // Load wishlist from localStorage on initialization
  if (typeof window !== 'undefined') {
    const stored = localStorage.getItem('comprafacil-wishlist');
    if (stored) {
      try {
        const parsed = JSON.parse(stored).map((item: any) => ({
          ...item,
          addedAt: new Date(item.addedAt)
        }));
        set(parsed);
      } catch (error) {
        console.error('Error loading wishlist from localStorage:', error);
        set([]);
      }
    }
  }

  return {
    subscribe,

    // Add item to wishlist
    addItem: (product: Omit<WishlistItem, 'addedAt'>) => {
      update(items => {
        // Check if item already exists
        if (items.find(item => item.id === product.id)) {
          return items;
        }

        const newItem: WishlistItem = {
          ...product,
          addedAt: new Date()
        };

        const newItems = [...items, newItem];

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-wishlist', JSON.stringify(newItems));
        }

        return newItems;
      });
    },

    // Remove item from wishlist
    removeItem: (productId: string) => {
      update(items => {
        const newItems = items.filter(item => item.id !== productId);

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-wishlist', JSON.stringify(newItems));
        }

        return newItems;
      });
    },

    // Toggle item in wishlist
    toggleItem: (product: Omit<WishlistItem, 'addedAt'>) => {
      update(items => {
        const existingIndex = items.findIndex(item => item.id === product.id);

        let newItems;
        if (existingIndex >= 0) {
          // Remove item
          newItems = items.filter(item => item.id !== product.id);
        } else {
          // Add item
          const newItem: WishlistItem = {
            ...product,
            addedAt: new Date()
          };
          newItems = [...items, newItem];
        }

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-wishlist', JSON.stringify(newItems));
        }

        return newItems;
      });
    },

    // Clear all items
    clearAll: () => {
      set([]);
      if (typeof window !== 'undefined') {
        localStorage.removeItem('comprafacil-wishlist');
      }
    },

    // Check if item is in wishlist
    isInWishlist: (productId: string, items: WishlistItem[]) => {
      return items.some(item => item.id === productId);
    },

    // Get wishlist count
    getCount: (items: WishlistItem[]) => items.length,

    // Sort wishlist by different criteria
    sortBy: (criteria: 'newest' | 'oldest' | 'name' | 'price-low' | 'price-high') => {
      update(items => {
        const sorted = [...items];

        switch (criteria) {
          case 'newest':
            sorted.sort((a, b) => b.addedAt.getTime() - a.addedAt.getTime());
            break;
          case 'oldest':
            sorted.sort((a, b) => a.addedAt.getTime() - b.addedAt.getTime());
            break;
          case 'name':
            sorted.sort((a, b) => a.name.localeCompare(b.name));
            break;
          case 'price-low':
            sorted.sort((a, b) => a.price - b.price);
            break;
          case 'price-high':
            sorted.sort((a, b) => b.price - a.price);
            break;
        }

        return sorted;
      });
    }
  };
}

export const wishlistStore = createWishlistStore();