import { ShoppingCart } from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';

interface CartButtonProps {
    itemCount: number;
    totalPrice: number;
    onClick?: () => void;
}

export function CartButton({ itemCount, totalPrice, onClick }: CartButtonProps) {
    return (
        <AnimatePresence>
            {itemCount > 0 && (
                <motion.button
                    initial={{ opacity: 0, scale: 0.5, y: -20 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.5, y: -20 }}
                    onClick={onClick}
                    className="absolute top-6 left-6 z-50 flex items-center gap-3 rounded-full bg-green-600 pl-4 pr-6 py-3 text-white shadow-xl transition-transform hover:scale-105 hover:bg-green-700 active:scale-95"
                >
                    <div className="relative">
                        <ShoppingCart className="h-6 w-6" />
                        <span className="absolute -top-2 -right-2 flex h-5 w-5 items-center justify-center rounded-full bg-yellow-400 text-[10px] font-bold text-green-900 shadow-sm">
                            {itemCount}
                        </span>
                    </div>
                    <div className="flex flex-col items-start leading-none">
                        <span className="text-xs font-medium text-green-100">Total</span>
                        <span className="font-bold">₹{totalPrice.toFixed(2)}</span>
                    </div>
                </motion.button>
            )}
        </AnimatePresence>
    );
}
