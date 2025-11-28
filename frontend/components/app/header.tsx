import { ShoppingBag } from 'lucide-react';

export function Header() {
    return (
        <div className="absolute top-0 left-0 w-full z-40 p-6 flex justify-center items-center pointer-events-none">
            <div className="bg-white/90 backdrop-blur-xl px-6 py-3 rounded-full shadow-lg border border-yellow-200 flex items-center gap-3">
                <div className="bg-yellow-400 p-2 rounded-full text-green-900">
                    <ShoppingBag className="w-5 h-5" />
                </div>
                <h1 className="text-xl font-black text-green-700 tracking-tight">Blinkit</h1>
            </div>
        </div>
    );
}
