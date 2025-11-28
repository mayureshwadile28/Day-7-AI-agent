import { Background } from '@/components/app/background';
import { Button } from '@/components/livekit/button';
import { ShoppingBag } from 'lucide-react';

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

export const WelcomeView = ({
  startButtonText,
  onStartCall,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  return (
    <div className="relative flex h-full w-full flex-col items-center justify-center overflow-hidden">
      <Background />
      <div className="relative z-10 flex flex-col items-center gap-8 p-6">
        {/* Animated Logo */}
        <div className="relative group">
          <div className="absolute -inset-8 bg-yellow-400/30 blur-2xl rounded-full animate-pulse" />
          <div className="relative bg-white border-4 border-yellow-400 p-8 rounded-full shadow-2xl transform transition-transform duration-500 hover:scale-110 hover:rotate-3">
            <ShoppingBag className="w-24 h-24 text-green-600 animate-bounce-slow" />
          </div>
          {/* Decorative Elements */}
          <div className="absolute -top-2 -right-2 w-6 h-6 bg-green-500 rounded-full animate-ping" />
          <div className="absolute -bottom-2 -left-2 w-4 h-4 bg-yellow-400 rounded-full animate-bounce" />
        </div>

        {/* Brand Name */}
        <div className="text-center space-y-2">
          <h1 className="text-6xl md:text-8xl font-black tracking-tighter text-transparent bg-clip-text bg-gradient-to-r from-yellow-400 to-green-600 drop-shadow-sm">
            Blinkit
          </h1>
          <p className="text-green-800 text-xl md:text-2xl font-medium tracking-wide">
            Grocery in Minutes
          </p>
        </div>

        {/* Start Button */}
        <Button
          variant="primary"
          size="lg"
          onClick={onStartCall}
          className="h-16 px-12 text-xl font-bold rounded-full bg-green-600 hover:bg-green-700 text-white shadow-[0_10px_40px_-10px_rgba(22,163,74,0.5)] border-none transition-all duration-300 hover:scale-105 hover:shadow-[0_20px_60px_-15px_rgba(22,163,74,0.6)]"
        >
          {startButtonText}
        </Button>
      </div>

      {/* Footer */}
      <div className="fixed bottom-8 text-xs font-semibold text-green-800/40 uppercase tracking-widest">
        Powered by LiveKit Agents
      </div>
    </div>
  );
};
