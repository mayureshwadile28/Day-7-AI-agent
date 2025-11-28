import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { X, ShoppingBag } from 'lucide-react';
import { Button } from '@/components/livekit/button';

// We'll import the catalog directly since it's a JSON file
import catalogData from '@/lib/catalog.json';

interface CatalogSidebarProps {
    open: boolean;
    onClose: () => void;
    stockUpdates?: Record<string, number>;
}

export function CatalogSidebar({ open, onClose, stockUpdates = {} }: CatalogSidebarProps) {
    const [filters, setFilters] = useState<any>(null);

    // Listen for catalog filter changes from the agent
    useEffect(() => {
        const checkFilters = () => {
            const windowFilters = (window as any).catalogFilters;
            if (windowFilters) {
                setFilters(windowFilters);
            }
        };

        // Check every second for filter updates
        const interval = setInterval(checkFilters, 1000);
        return () => clearInterval(interval);
    }, []);

    // Function to check if an item should be highlighted (recipe ingredients)
    const isHighlighted = (itemId: string) => {
        return filters?.highlight?.includes(itemId);
    };

    // Function to check if an item matches dietary filter
    const matchesDietaryFilter = (item: any) => {
        if (!filters?.dietary) return true; // No filter, show all

        const itemTags = item.tags || [];
        if (filters.dietary === 'vegan') {
            return itemTags.includes('vegan');
        } else if (filters.dietary === 'non-veg') {
            return itemTags.includes('non-veg');
        }
        return true;
    };

    // Function to check if item should be dimmed (doesn't match filter)
    const isDimmed = (item: any) => {
        return filters?.dietary && !matchesDietaryFilter(item);
    };

    return (
        <AnimatePresence>
            {open && (
                <>
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        onClick={onClose}
                        className="fixed inset-0 z-40 bg-black/20 backdrop-blur-sm"
                    />
                    <motion.div
                        initial={{ x: '100%' }}
                        animate={{ x: 0 }}
                        exit={{ x: '100%' }}
                        transition={{ type: 'spring', damping: 25, stiffness: 200 }}
                        className="fixed inset-y-0 right-0 z-50 w-full max-w-md border-l border-yellow-200 bg-white/90 backdrop-blur-xl shadow-2xl sm:w-[450px]"
                    >
                        <div className="flex h-full flex-col">
                            {/* Header */}
                            <div className="flex items-center justify-between border-b border-yellow-100 p-6 bg-gradient-to-r from-yellow-50 to-green-50">
                                <div className="flex items-center gap-2">
                                    <div className="rounded-full bg-yellow-400 p-2 text-green-900">
                                        <ShoppingBag className="h-5 w-5" />
                                    </div>
                                    <div>
                                        <h2 className="text-xl font-black text-green-800">Product Catalog</h2>
                                        {filters?.dietary && (
                                            <p className="text-xs text-green-600 font-medium">
                                                Filtered: {filters.dietary === 'vegan' ? '🌱 Vegan' : '🍗 Non-Veg'}
                                            </p>
                                        )}
                                        {filters?.highlight && (
                                            <p className="text-xs text-yellow-600 font-medium">
                                                ⭐ Recipe ingredients highlighted
                                            </p>
                                        )}
                                    </div>
                                </div>
                                <Button variant="ghost" size="icon" onClick={onClose} className="hover:bg-yellow-100 rounded-full">
                                    <X className="h-5 w-5 text-green-800" />
                                </Button>
                            </div>

                            {/* Content - Organized by Category */}
                            <div className="flex-1 overflow-y-auto p-6 space-y-6">
                                {catalogData.categories.map((category) => {
                                    // Filter items in this category
                                    const visibleItems = category.items.filter(item =>
                                        !filters?.dietary || matchesDietaryFilter(item)
                                    );

                                    // Skip category if all items are filtered out
                                    if (visibleItems.length === 0) return null;

                                    return (
                                        <div key={category.name} className="space-y-3">
                                            {/* Category Header */}
                                            <div className="sticky top-0 bg-gradient-to-r from-green-600 to-emerald-600 text-white px-4 py-2 rounded-lg shadow-md z-10">
                                                <h3 className="text-base font-bold uppercase tracking-wide">{category.name}</h3>
                                            </div>

                                            {/* Items in this category */}
                                            <div className="grid grid-cols-2 gap-3">
                                                {category.items.map((item) => {
                                                    const highlighted = isHighlighted(item.id);
                                                    const dimmed = isDimmed(item);
                                                    const currentStock = stockUpdates[item.id] ?? item.stock;

                                                    return (
                                                        <div
                                                            key={item.id}
                                                            className={`group relative flex flex-col overflow-hidden rounded-xl border transition-all ${highlighted
                                                                ? 'border-green-500 border-4 shadow-lg shadow-green-200 ring-4 ring-green-200 bg-green-50'
                                                                : dimmed
                                                                    ? 'border-gray-200 opacity-30'
                                                                    : 'border-yellow-100 hover:shadow-md hover:border-yellow-300'
                                                                } bg-white`}
                                                        >
                                                            {/* Highlighted Badge */}
                                                            {highlighted && (
                                                                <div className="absolute top-2 left-2 z-10 bg-green-500 text-white text-xs font-bold px-2 py-1 rounded-full shadow-md">
                                                                    ⭐ Recipe
                                                                </div>
                                                            )}

                                                            {/* Image Area */}
                                                            <div className="aspect-[4/3] w-full overflow-hidden bg-yellow-50 relative">
                                                                <img
                                                                    src={`https://placehold.co/400x300/facc15/14532d?text=${encodeURIComponent(item.name)}`}
                                                                    alt={item.name}
                                                                    className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-110"
                                                                />
                                                                {/* Stock Badge */}
                                                                <div className={`absolute top-2 right-2 rounded-full px-2 py-1 text-[10px] font-bold shadow-sm backdrop-blur-md ${currentStock === 0 ? 'bg-red-500 text-white' : 'bg-white/90 text-green-800'
                                                                    }`}>
                                                                    {currentStock === 0 ? 'Out of Stock' : `${currentStock} left`}
                                                                </div>

                                                                {/* Dietary Tags */}
                                                                {item.tags?.includes('vegan') && (
                                                                    <div className="absolute bottom-2 left-2 rounded-full bg-green-500 text-white text-[10px] font-bold px-2 py-1 shadow-sm">
                                                                        🌱 Vegan
                                                                    </div>
                                                                )}
                                                                {item.tags?.includes('non-veg') && (
                                                                    <div className="absolute bottom-2 left-2 rounded-full bg-red-500 text-white text-[10px] font-bold px-2 py-1 shadow-sm">
                                                                        🍗 Non-Veg
                                                                    </div>
                                                                )}
                                                            </div>

                                                            {/* Details */}
                                                            <div className="flex flex-1 flex-col p-3">
                                                                <h3 className={`font-bold text-sm line-clamp-2 ${highlighted ? 'text-green-900' : 'text-green-900'
                                                                    }`} title={item.name}>
                                                                    {item.name}
                                                                </h3>
                                                                <div className="mt-auto flex items-center justify-between pt-2">
                                                                    <span className={`font-bold text-lg ${highlighted ? 'text-green-700' : 'text-yellow-600'
                                                                        }`}>₹{item.price}</span>
                                                                </div>
                                                            </div>
                                                        </div>
                                                    );
                                                })}
                                            </div>
                                        </div>
                                    );
                                })}
                            </div>

                            {/* Footer Hint */}
                            <div className="border-t border-yellow-100 bg-yellow-50 p-4 text-center">
                                <p className="text-xs text-green-700 italic">
                                    💬 Ask the agent to add items: "Add 2 bottles of milk"
                                </p>
                            </div>
                        </div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
}
