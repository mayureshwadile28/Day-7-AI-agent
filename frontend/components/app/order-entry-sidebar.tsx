import React from 'react';
import { motion } from 'motion/react';
import { X, ShoppingCart, User } from 'lucide-react';

interface CartItem {
    id: string;
    name: string;
    quantity: number;
    price: number;
    total: number;
    category?: string;
    notes?: string;
}

interface OrderData {
    items?: CartItem[];
    total_price?: number;
    customer_name?: string;
}

interface OrderEntrySidebarProps {
    orderData: OrderData;
    open: boolean;
    onClose: () => void;
}

export function OrderEntrySidebar({ orderData, open, onClose }: OrderEntrySidebarProps) {
    const items = orderData?.items || [];
    const totalPrice = orderData?.total_price || 0;
    const customerName = orderData?.customer_name || 'Guest';

    // Group items by category
    const itemsByCategory = items.reduce((acc, item) => {
        const category = item.category || 'Other';
        if (!acc[category]) {
            acc[category] = [];
        }
        acc[category].push(item);
        return acc;
    }, {} as Record<string, CartItem[]>);

    return (
        <motion.div
            initial={{ x: '-100%' }}
            animate={{ x: open ? '0%' : '-100%' }}
            transition={{ type: 'tween', duration: 0.3, ease: 'easeOut' }}
            className="fixed left-0 top-0 z-50 h-full w-full max-w-md bg-gradient-to-br from-green-50 to-emerald-50 p-6 text-zinc-800 shadow-2xl border-r border-green-200 md:w-[400px]"
        >
            <div className="relative z-10 h-full flex flex-col">
                {/* Header */}
                <div className="flex items-center justify-between mb-6">
                    <h2 className="text-2xl font-bold text-green-800 flex items-center gap-2">
                        <ShoppingCart className="w-6 h-6 text-green-700" />
                        Your Cart
                    </h2>
                    <button
                        onClick={onClose}
                        className="rounded-full p-2 hover:bg-green-100 text-green-800 transition-colors"
                    >
                        <X className="w-6 h-6" />
                    </button>
                </div>

                {/* Customer Name */}
                <div className="mb-4 bg-white/60 backdrop-blur-sm rounded-lg p-3 border border-green-200/50 flex items-center gap-2">
                    <User className="w-5 h-5 text-green-700" />
                    <span className="text-sm font-medium text-green-800">Customer:</span>
                    <span className="text-sm font-bold text-green-900">{customerName}</span>
                </div>

                {/* Cart Items by Category */}
                <div className="flex-1 overflow-y-auto space-y-4 mb-4">
                    {items.length === 0 ? (
                        <div className="text-center py-12">
                            <ShoppingCart className="w-16 h-16 text-green-300 mx-auto mb-4" />
                            <p className="text-lg text-green-600 italic">
                                Your cart is empty
                            </p>
                        </div>
                    ) : (
                        Object.entries(itemsByCategory).map(([category, categoryItems]) => (
                            <div key={category} className="bg-white/60 backdrop-blur-sm rounded-xl p-4 border border-green-200/50">
                                <h3 className="text-sm font-bold text-green-800 uppercase tracking-wider mb-3 border-b border-green-200 pb-2">
                                    {category}
                                </h3>
                                <div className="space-y-3">
                                    {categoryItems.map((item, index) => (
                                        <div key={`${item.id}-${index}`} className="flex justify-between items-start">
                                            <div className="flex-1">
                                                <div className="flex items-center gap-2">
                                                    <span className="text-base font-semibold text-green-900">{item.name}</span>
                                                </div>
                                                <div className="text-xs text-green-600 mt-1">
                                                    <span>₹{item.price.toFixed(2)} × {item.quantity}</span>
                                                    {item.notes && (
                                                        <span className="ml-2 italic">({item.notes})</span>
                                                    )}
                                                </div>
                                            </div>
                                            <div className="text-right">
                                                <span className="text-base font-bold text-green-900">₹{item.total.toFixed(2)}</span>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        ))
                    )}
                </div>

                {/* Total */}
                {items.length > 0 && (
                    <div className="bg-gradient-to-r from-green-600 to-emerald-600 text-white rounded-xl p-4 shadow-lg">
                        <div className="flex justify-between items-center">
                            <span className="text-lg font-semibold">Total</span>
                            <span className="text-2xl font-bold">₹{totalPrice.toFixed(2)}</span>
                        </div>
                        {totalPrice >= 299 && (
                            <p className="text-xs mt-2 text-green-100">
                                🎉 You qualify for FREE delivery!
                            </p>
                        )}
                        {totalPrice < 299 && (
                            <p className="text-xs mt-2 text-green-100">
                                Add ₹{(299 - totalPrice).toFixed(2)} more for FREE delivery
                            </p>
                        )}
                    </div>
                )}
            </div>
        </motion.div>
    );
}
