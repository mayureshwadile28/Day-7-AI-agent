import React from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { X, CheckCircle2, Clock, Package, Truck, Home } from 'lucide-react';

interface ReceiptProps {
    order: any;
    open: boolean;
    onClose: () => void;
}

const statusIcons = {
    received: Clock,
    confirmed: CheckCircle2,
    being_prepared: Package,
    out_for_delivery: Truck,
    delivered: Home,
};

const statusColors = {
    received: 'text-yellow-600 bg-yellow-50',
    confirmed: 'text-blue-600 bg-blue-50',
    being_prepared: 'text-orange-600 bg-orange-50',
    out_for_delivery: 'text-purple-600 bg-purple-50',
    delivered: 'text-green-600 bg-green-50',
};

const statusMessages = {
    received: 'Order Received',
    confirmed: 'Order Confirmed',
    being_prepared: 'Being Prepared',
    out_for_delivery: 'Out for Delivery',
    delivered: 'Delivered!',
};

export function Receipt({ order, open, onClose }: ReceiptProps) {
    if (!order) return null;

    const StatusIcon = statusIcons[order.status as keyof typeof statusIcons] || Clock;
    const statusColor = statusColors[order.status as keyof typeof statusColors] || 'text-gray-600 bg-gray-50';
    const statusMessage = statusMessages[order.status as keyof typeof statusMessages] || order.status;

    const items = order.cart?.items || [];
    const totalPrice = order.cart?.total_price || 0;
    const freeDelivery = totalPrice >= 299;

    // Group items by category
    const itemsByCategory = items.reduce((acc: any, item: any) => {
        const category = item.category || 'Other';
        if (!acc[category]) {
            acc[category] = [];
        }
        acc[category].push(item);
        return acc;
    }, {});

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
                        className="fixed inset-y-0 right-0 z-50 w-full max-w-md border-l border-green-200 bg-white/90 backdrop-blur-xl shadow-2xl sm:w-[450px]"
                    >
                        <div className="flex h-full flex-col">
                            {/* Header */}
                            <div className="flex items-center justify-between border-b border-green-100 p-6 bg-gradient-to-r from-green-50 to-emerald-50">
                                <div className="flex-1">
                                    <h2 className="text-2xl font-black text-green-800">Order Receipt</h2>
                                    <p className="text-sm text-green-600 font-medium mt-1">
                                        #{order.order_id}
                                    </p>
                                </div>
                                <button
                                    onClick={onClose}
                                    className="rounded-full p-2 hover:bg-green-100 text-green-800 transition-colors"
                                >
                                    <X className="h-5 w-5" />
                                </button>
                            </div>

                            {/* Status Badge */}
                            <div className="p-6 border-b border-green-100">
                                <div className={`flex items-center gap-3 p-4 rounded-xl ${statusColor}`}>
                                    <StatusIcon className="h-8 w-8" />
                                    <div className="flex-1">
                                        <p className="text-sm font-medium opacity-75">Status</p>
                                        <p className="text-lg font-bold">{statusMessage}</p>
                                    </div>
                                </div>
                            </div>

                            {/* Customer & Order Info */}
                            <div className="p-6 border-b border-green-100 bg-white/60">
                                <div className="grid grid-cols-2 gap-4 text-sm">
                                    <div>
                                        <p className="text-green-600 font-medium">Customer</p>
                                        <p className="text-green-900 font-semibold">{order.customer_name}</p>
                                    </div>
                                    <div>
                                        <p className="text-green-600 font-medium">Order Type</p>
                                        <p className="text-green-900 font-semibold capitalize">
                                            {order.order_type?.replace('_', ' ') || 'Standard'}
                                        </p>
                                    </div>
                                </div>
                            </div>

                            {/* Items */}
                            <div className="flex-1 overflow-y-auto p-6 space-y-4">
                                <h3 className="text-sm font-bold text-green-800 uppercase tracking-wide">Order Items</h3>

                                {Object.entries(itemsByCategory).map(([category, categoryItems]: [string, any]) => (
                                    <div key={category} className="bg-white/60 backdrop-blur-sm rounded-xl p-4 border border-green-200/50">
                                        <h4 className="text-xs font-bold text-green-700 uppercase tracking-wider mb-3 border-b border-green-200 pb-2">
                                            {category}
                                        </h4>
                                        <div className="space-y-3">
                                            {categoryItems.map((item: any, index: number) => (
                                                <div key={`${item.id}-${index}`} className="flex justify-between items-start">
                                                    <div className="flex-1">
                                                        <p className="text-sm font-semibold text-green-900">{item.name}</p>
                                                        <p className="text-xs text-green-600">
                                                            ₹{item.price.toFixed(2)} × {item.quantity}
                                                        </p>
                                                    </div>
                                                    <p className="text-sm font-bold text-green-900">₹{item.total.toFixed(2)}</p>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                ))}
                            </div>

                            {/* Total & Delivery */}
                            <div className="border-t border-green-100 p-6 bg-gradient-to-r from-green-600 to-emerald-600 text-white space-y-3">
                                <div className="flex justify-between items-center">
                                    <span className="text-lg font-semibold">Total</span>
                                    <span className="text-3xl font-bold">₹{totalPrice.toFixed(2)}</span>
                                </div>
                                {freeDelivery ? (
                                    <div className="bg-white/20 backdrop-blur-sm rounded-lg p-3 text-center">
                                        <p className="text-sm font-bold">🎉 FREE Delivery!</p>
                                    </div>
                                ) : (
                                    <div className="bg-white/10 backdrop-blur-sm rounded-lg p-3 text-center">
                                        <p className="text-xs">Delivery charges may apply</p>
                                    </div>
                                )}
                                <div className="text-center pt-2">
                                    <p className="text-xs opacity-75">
                                        {new Date(order.timestamp).toLocaleString()}
                                    </p>
                                </div>
                            </div>
                        </div>
                    </motion.div>
                </>
            )}
        </AnimatePresence>
    );
}
