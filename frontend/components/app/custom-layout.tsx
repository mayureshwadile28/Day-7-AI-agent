import React, { useMemo } from 'react';
import { Track } from 'livekit-client';
import { AnimatePresence, motion } from 'motion/react';
import {
    BarVisualizer,
    type TrackReference,
    VideoTrack,
    useLocalParticipant,
    useTracks,
    useVoiceAssistant,
} from '@livekit/components-react';
import { cn } from '@/lib/utils';
import { Coffee } from 'lucide-react';

const MotionContainer = motion.create('div');

export function useLocalTrackRef(source: Track.Source) {
    const { localParticipant } = useLocalParticipant();
    const publication = localParticipant.getTrackPublication(source);
    const trackRef = useMemo<TrackReference | undefined>(
        () => (publication ? { source, participant: localParticipant, publication } : undefined),
        [source, publication, localParticipant]
    );
    return trackRef;
}

interface CustomLayoutProps {
    chatOpen: boolean;
}

export function CustomLayout({ chatOpen }: CustomLayoutProps) {
    const {
        state: agentState,
        audioTrack: agentAudioTrack,
        videoTrack: agentVideoTrack,
    } = useVoiceAssistant();
    const [screenShareTrack] = useTracks([Track.Source.ScreenShare]);
    const cameraTrack: TrackReference | undefined = useLocalTrackRef(Track.Source.Camera);

    const isCameraEnabled = cameraTrack && !cameraTrack.publication.isMuted;
    const isScreenShareEnabled = screenShareTrack && !screenShareTrack.publication.isMuted;

    const isAvatar = agentVideoTrack !== undefined;

    return (
        <div className="pointer-events-none fixed inset-0 z-30 flex items-center justify-center">
            {/* Main Agent Container */}
            <motion.div
                layout
                className="relative flex flex-col items-center gap-6"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
            >
                {/* Agent Visualizer Card */}
                <div className="relative group">
                    {/* Glow Effect */}
                    <div className="absolute -inset-1 bg-gradient-to-r from-yellow-400 to-green-500 rounded-full blur-xl opacity-20 group-hover:opacity-40 transition-opacity duration-500" />

                    <div className="relative h-72 w-72 rounded-full bg-white/40 backdrop-blur-3xl border border-white/50 shadow-[0_0_60px_-15px_rgba(250,204,21,0.3)] flex items-center justify-center overflow-hidden">
                        {!isAvatar && (
                            <BarVisualizer
                                barCount={7}
                                state={agentState}
                                options={{ minHeight: 20, maxHeight: 60 }}
                                trackRef={agentAudioTrack}
                                className="flex h-full w-full items-center justify-center gap-2"
                            >
                                <span className="w-4 bg-green-500 rounded-full transition-all duration-200 ease-in-out data-[lk-highlighted=true]:h-32 data-[lk-highlighted=true]:bg-yellow-400 data-[lk-muted=true]:h-4 data-[lk-muted=true]:bg-green-200" />
                            </BarVisualizer>
                        )}

                        {isAvatar && (
                            <VideoTrack
                                trackRef={agentVideoTrack}
                                className="h-full w-full object-cover"
                            />
                        )}
                    </div>

                    {/* Status Badge */}
                    <div className="absolute -bottom-5 left-1/2 -translate-x-1/2 bg-white/95 backdrop-blur px-5 py-2 rounded-full shadow-xl border border-yellow-100 flex items-center gap-2">
                        <div className={cn(
                            "w-2.5 h-2.5 rounded-full animate-pulse",
                            agentState === 'speaking' ? "bg-green-500" : "bg-yellow-400"
                        )} />
                        <span className="text-xs font-bold text-green-800 uppercase tracking-widest">
                            {agentState === 'speaking' ? 'Speaking' : 'Listening'}
                        </span>
                    </div>
                </div>

                {/* User Camera (Floating) */}
                <AnimatePresence>
                    {(isCameraEnabled || isScreenShareEnabled) && (
                        <motion.div
                            initial={{ opacity: 0, scale: 0.8 }}
                            animate={{ opacity: 1, scale: 1 }}
                            exit={{ opacity: 0, scale: 0.8 }}
                            className="absolute -right-36 top-0 h-36 w-36 rounded-2xl overflow-hidden border-4 border-white shadow-2xl rotate-6"
                        >
                            <VideoTrack
                                trackRef={cameraTrack || screenShareTrack}
                                className="h-full w-full object-cover bg-zinc-100"
                            />
                        </motion.div>
                    )}
                </AnimatePresence>
            </motion.div>
        </div>
    );
}
