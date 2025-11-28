'use client';

export function Background() {
    return (
        <div className="fixed inset-0 -z-10 overflow-hidden bg-gradient-to-br from-yellow-50 via-white to-green-50">
            {/* Static gradient blobs - no animations to prevent performance issues */}
            <div className="absolute -top-[20%] -left-[10%] h-[900px] w-[900px] rounded-full bg-gradient-to-br from-yellow-200/30 to-yellow-100/20 blur-[100px]" />
            <div className="absolute top-[10%] -right-[10%] h-[800px] w-[800px] rounded-full bg-gradient-to-bl from-green-200/30 to-green-100/20 blur-[90px]" />
            <div className="absolute -bottom-[30%] left-[20%] h-[1000px] w-[1000px] rounded-full bg-gradient-to-t from-yellow-100/40 to-green-100/30 blur-[110px]" />

            {/* Subtle texture overlay */}
            <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-[0.03] bg-[length:40px_40px]" />
        </div>
    );
}
