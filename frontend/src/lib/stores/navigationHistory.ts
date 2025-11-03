import { writable } from 'svelte/store';

export interface HistoryItem {
  id: string;
  url: string;
  title: string;
  timestamp: Date;
  category?: string;
  image?: string;
  description?: string;
}

function createNavigationHistoryStore() {
  const { subscribe, set, update } = writable<HistoryItem[]>([]);

  // Load history from localStorage on initialization
  if (typeof window !== 'undefined') {
    const stored = localStorage.getItem('comprafacil-navigation-history');
    if (stored) {
      try {
        const parsed = JSON.parse(stored).map((item: any) => ({
          ...item,
          timestamp: new Date(item.timestamp)
        }));
        set(parsed);
      } catch (error) {
        console.error('Error loading navigation history from localStorage:', error);
        set([]);
      }
    }
  }

  return {
    subscribe,

    // Add page visit to history
    addVisit: (page: Omit<HistoryItem, 'id' | 'timestamp'>) => {
      update(items => {
        const newItem: HistoryItem = {
          ...page,
          id: `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
          timestamp: new Date()
        };

        // Remove duplicate URLs (keep most recent)
        const filteredItems = items.filter(item => item.url !== page.url);

        // Add new item at the beginning
        const newItems = [newItem, ...filteredItems];

        // Limit to last 50 items
        const limitedItems = newItems.slice(0, 50);

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-navigation-history', JSON.stringify(limitedItems));
        }

        return limitedItems;
      });
    },

    // Remove specific item from history
    removeItem: (itemId: string) => {
      update(items => {
        const newItems = items.filter(item => item.id !== itemId);

        // Save to localStorage
        if (typeof window !== 'undefined') {
          localStorage.setItem('comprafacil-navigation-history', JSON.stringify(newItems));
        }

        return newItems;
      });
    },

    // Clear all history
    clearAll: () => {
      set([]);
      if (typeof window !== 'undefined') {
        localStorage.removeItem('comprafacil-navigation-history');
      }
    },

    // Get history filtered by category
    getByCategory: (category: string, items: HistoryItem[]) => {
      return items.filter(item => item.category === category);
    },

    // Get recent history (last N items)
    getRecent: (count: number, items: HistoryItem[]) => {
      return items.slice(0, count);
    },

    // Search history
    search: (query: string, items: HistoryItem[]) => {
      const lowercaseQuery = query.toLowerCase();
      return items.filter(item =>
        item.title.toLowerCase().includes(lowercaseQuery) ||
        item.description?.toLowerCase().includes(lowercaseQuery) ||
        item.category?.toLowerCase().includes(lowercaseQuery)
      );
    },

    // Get unique categories
    getCategories: (items: HistoryItem[]) => {
      const categories = items
        .map(item => item.category)
        .filter(category => category)
        .filter((category, index, array) => array.indexOf(category) === index);
      return categories as string[];
    },

    // Group history by date
    groupByDate: (items: HistoryItem[]) => {
      const groups: { [key: string]: HistoryItem[] } = {};

      items.forEach(item => {
        const dateKey = item.timestamp.toLocaleDateString('es-GT');
        if (!groups[dateKey]) {
          groups[dateKey] = [];
        }
        groups[dateKey].push(item);
      });

      return groups;
    },

    // Get total visit count
    getCount: (items: HistoryItem[]) => items.length
  };
}

export const navigationHistoryStore = createNavigationHistoryStore();