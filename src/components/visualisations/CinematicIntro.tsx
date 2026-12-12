import React, { useEffect, useMemo, useState } from 'react';
import { motion, useReducedMotion } from 'framer-motion';
import { ArrowRight, CheckCircle2, AlertTriangle, ScanLine } from 'lucide-react';

interface CinematicIntroProps {
  onComplete: () => void;
}

const BRAND_LETTERS = 'SMARTPACK'.split('');

export const CinematicIntro: React.FC<CinematicIntroProps> = ({ onComplete }) => {
  const prefersReduced = useReducedMotion();
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    if (prefersReduced) {
      const quick = window.setTimeout(onComplete, 2400);
      return () => window.clearTimeout(quick);
    }

    const start = performance.now();
    const interval = window.setInterval(() => {
      const sec = (performance.now() - start) / 1000;
      setElapsed(sec);
      if (sec >= 10.2) {
        window.clearInterval(interval);
        onComplete();
      }
    }, 50);

    return () => window.clearInterval(interval);
  }, [onComplete, prefersReduced]);

  const phase = useMemo(() => {
    if (prefersReduced) return 5;
    if (elapsed < 1.0) return 0; // Studio light sweep
    if (elapsed < 2.5) return 1; // Cookie packet enters & flips to back
    if (elapsed < 4.0) return 2; // Silver can & amber jar follow
    if (elapsed < 6.0) return 3; // Translucent inspection portal + amber scan lines
    if (elapsed < 8.0) return 4; // Verified / Review cards appear
    return 5; // Products exit; SMARTPACK letter-by-letter reveal
  }, [elapsed, prefersReduced]);

  const progressPct = prefersReduced ? 100 : Math.min(100, (elapsed / 10) * 100);

  return (
    <div
      className="fixed inset-0 z-50 flex flex-col justify-between overflow-hidden bg-ivory text-charcoal"
      role="region"
      aria-label="SmartPack Compliance Opening Showcase"
    >
      {/* Studio Backdrop + Slow Camera Push-In + Burnt Orange Rim Light */}
      <motion.div
        className="pointer-events-none absolute inset-0"
        initial={{ scale: 1 }}
        animate={{ scale: prefersReduced ? 1 : 1.07 }}
        transition={{ duration: 10, ease: 'easeOut' }}
      >
        <div
          className="absolute inset-0"
          style={{
            background:
              'radial-gradient(circle at 46% 38%, #FFFBF2 0%, #FFF0DA 54%, #E6D0B0 100%)',
          }}
        />
        {/* Rim lighting */}
        <motion.div
          className="absolute -right-24 -top-24 h-[520px] w-[520px] rounded-full blur-3xl"
          style={{
            background:
              'radial-gradient(circle, rgba(255,177,66,0.34) 0%, rgba(198,90,39,0.14) 48%, transparent 72%)',
          }}
          animate={
            prefersReduced
              ? undefined
              : { opacity: [0.35, 0.85, 0.65], x: [40, -15, 0] }
          }
          transition={{ duration: 6, ease: 'easeInOut' }}
        />
        {/* Studio tabletop plane */}
        <div
          className="absolute inset-x-0 bottom-0 h-[28%] border-t border-white/50"
          style={{
            background:
              'linear-gradient(180deg, #F3E1C4 0%, #E8D1AF 45%, #D9BD96 100%)',
          }}
        />
      </motion.div>

      {/* Light sweep 0-1s */}
      {!prefersReduced && (
        <motion.div
          className="pointer-events-none absolute inset-y-0 w-72 -skew-x-12 bg-gradient-to-r from-transparent via-white/45 to-transparent"
          initial={{ x: '-30vw', opacity: 0 }}
          animate={{ x: '130vw', opacity: [0, 0.85, 0] }}
          transition={{ duration: 1.35, ease: 'easeInOut' }}
        />
      )}

      {/* Top Controls */}
      <div className="relative z-20 flex items-center justify-between px-6 py-5 sm:px-10">
        <div className="flex items-center gap-2.5">
          <div className="h-2.5 w-2.5 rounded-full bg-burntOrange" />
          <span className="text-xs font-semibold uppercase tracking-[0.22em] text-mahogany/80">
            SmartPack Inspection Studio
          </span>
        </div>
      </div>

      {/* Main Studio Stage */}
      <div className="relative z-10 flex flex-1 items-center justify-center px-4">
        {/* Product Lineup Stage (phases 1..4) */}
        <motion.div
          className="relative flex w-full max-w-5xl items-end justify-center gap-4 sm:gap-10"
          animate={{
            opacity: phase >= 5 ? 0 : 1,
            y: phase >= 5 ? -24 : 0,
            scale: phase >= 5 ? 0.96 : 1,
          }}
          transition={{ duration: 0.75, ease: 'easeInOut' }}
        >
          {/* Optional Rice Pouch silhouette on far left (phase >= 2) */}
          <motion.div
            className="hidden md:block w-36 lg:w-44"
            initial={{ opacity: 0, x: -70 }}
            animate={{
              opacity: phase >= 2 && phase < 5 ? 0.92 : 0,
              x: phase >= 2 ? 0 : -70,
            }}
            transition={{ duration: 0.8, ease: 'easeOut' }}
          >
            <img
              src="/product-images/basmati-pouch-front.svg"
              alt="Aged Basmati Rice Pouch"
              className="w-full rounded-md border border-sand/60 shadow-elevated"
            />
          </motion.div>

          {/* Silver Metallic Food Can (phase >= 2) */}
          <motion.div
            className="w-28 sm:w-44 lg:w-52"
            initial={{ opacity: 0, x: 90 }}
            animate={{
              opacity: phase >= 2 && phase < 5 ? 1 : 0,
              x: phase >= 2 ? 0 : 90,
            }}
            transition={{ duration: 0.85, ease: 'easeOut' }}
          >
            <img
              src="/product-images/silver-can-front.svg"
              alt="Kisan Harvest Silver Food Can"
              className="w-full rounded-md border border-sand/60 shadow-elevated"
            />
          </motion.div>

          {/* Cocoa Crème Cookie Packet (enters 1-2.5s, rotates to back label!) */}
          <motion.div
            className="relative w-36 sm:w-52 lg:w-60"
            style={{ perspective: 1000 }}
            initial={{ opacity: 0, x: 160 }}
            animate={{
              opacity: phase >= 1 && phase < 5 ? 1 : 0,
              x: phase >= 1 ? 0 : 160,
            }}
            transition={{ duration: 0.8, ease: 'easeOut' }}
          >
            <motion.div
              className="relative w-full"
              animate={{
                rotateY: phase >= 2 && phase < 4 ? 180 : 0,
              }}
              transition={{ duration: 0.9, ease: 'easeInOut' }}
              style={{ transformStyle: 'preserve-3d' }}
            >
              <img
                src="/product-images/cocoa-creme-front.svg"
                alt="Cocoa Crème Sandwich Cookies Front"
                className="w-full rounded-md border border-sand shadow-elevated"
                style={{ backfaceVisibility: 'hidden' }}
              />
              <img
                src="/product-images/cocoa-creme-back.svg"
                alt="Cocoa Crème Back Regulatory Label"
                className="absolute inset-0 w-full rounded-md border border-sand shadow-elevated"
                style={{
                  backfaceVisibility: 'hidden',
                  transform: 'rotateY(180deg)',
                }}
              />
            </motion.div>
          </motion.div>

          {/* Amber Glass Jar (phase >= 2) */}
          <motion.div
            className="w-28 sm:w-44 lg:w-52"
            initial={{ opacity: 0, x: 110 }}
            animate={{
              opacity: phase >= 2 && phase < 5 ? 1 : 0,
              x: phase >= 2 ? 0 : 110,
            }}
            transition={{ duration: 0.95, delay: 0.15, ease: 'easeOut' }}
          >
            <img
              src="/product-images/amber-jar-front.svg"
              alt="Deccan Apiary Amber Glass Jar"
              className="w-full rounded-md border border-sand/60 shadow-elevated"
            />
          </motion.div>

          {/* Translucent Inspection Portal & Amber Scan Line (4-6s) */}
          {phase >= 3 && phase < 5 && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.45 }}
              className="pointer-events-none absolute -inset-4 rounded-lg border-2 border-amberGold/70 bg-amberGold/5 shadow-[0_0_40px_rgba(255,177,66,0.18)] backdrop-blur-[1px]"
            >
              <motion.div
                className="absolute inset-x-0 h-1 bg-gradient-to-r from-transparent via-amberGold to-transparent shadow-[0_0_18px_#FFB142]"
                animate={{ top: ['8%', '92%', '8%'] }}
                transition={{ duration: 1.8, repeat: Infinity, ease: 'easeInOut' }}
              />
              <div className="absolute left-3 top-3 inline-flex items-center gap-1.5 rounded bg-cocoa/85 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-amberGold">
                <ScanLine className="h-3.5 w-3.5" />
                <span>Label Declaration Scan</span>
              </div>
            </motion.div>
          )}

          {/* Small Inspection Verification Cards (6-8s) */}
          {phase === 4 && (
            <div className="pointer-events-none absolute inset-0 flex flex-wrap items-center justify-around gap-3 px-2">
              <motion.div
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-md border border-status-compliantBorder bg-cream/95 px-4 py-3 shadow-elevated"
              >
                <div className="flex items-center gap-2 text-xs font-bold text-status-compliant">
                  <CheckCircle2 className="h-4 w-4" />
                  <span>COMPLIANT</span>
                </div>
                <p className="mt-1 text-xs font-semibold text-mahogany">
                  Cocoa Crème • 150 g • ₹45
                </p>
                <p className="text-[11px] text-charcoal/70">
                  FSSAI 10019022008741 Verified
                </p>
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.15 }}
                className="rounded-md border border-status-warningBorder bg-cream/95 px-4 py-3 shadow-elevated"
              >
                <div className="flex items-center gap-2 text-xs font-bold text-status-warning">
                  <AlertTriangle className="h-4 w-4" />
                  <span>REVIEW</span>
                </div>
                <p className="mt-1 text-xs font-semibold text-mahogany">
                  Wild Forest Honey • 500 g
                </p>
                <p className="text-[11px] text-charcoal/70">
                  Verify curved-label Mfg Date stamp
                </p>
              </motion.div>
            </div>
          )}
        </motion.div>

        {/* Brand Finale Reveal (8-10s) */}
        {phase >= 5 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.6 }}
            className="absolute inset-0 flex flex-col items-center justify-center px-6 text-center"
          >
            <div className="flex items-center justify-center gap-1 sm:gap-2">
              {BRAND_LETTERS.map((letter, idx) => (
                <motion.span
                  key={`${letter}-${idx}`}
                  initial={prefersReduced ? { opacity: 1 } : { opacity: 0, y: 16 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{
                    duration: 0.35,
                    delay: prefersReduced ? 0 : idx * 0.08,
                  }}
                  className="font-serif text-4xl font-bold tracking-[0.14em] text-mahogany sm:text-6xl"
                >
                  {letter}
                </motion.span>
              ))}
            </div>

            <motion.button
              type="button"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: prefersReduced ? 0 : 1.25 }}
              onClick={onComplete}
              className="mt-7 inline-flex items-center gap-2 rounded bg-terracotta px-5 py-2.5 text-sm font-medium text-cream shadow-card transition-colors hover:bg-burntOrange"
            >
              <span>Enter Platform</span>
              <ArrowRight className="h-4 w-4" />
            </motion.button>
          </motion.div>
        )}
      </div>

      {/* Subtle Bottom Timeline Indicator */}
      <div className="relative z-20 px-6 pb-5 sm:px-10">
        <div className="mx-auto max-w-xl">
          <div className="h-1 w-full overflow-hidden rounded-full bg-sand">
            <div
              className="h-full bg-burntOrange transition-all duration-150"
              style={{ width: `${progressPct}%` }}
            />
          </div>
          <div className="mt-2 flex items-center justify-between text-[11px] font-medium text-mahogany/65">
            <span>Studio Inspection Showcase</span>
            <span>{Math.min(10, Math.floor(elapsed))}s / 10s</span>
          </div>
        </div>
      </div>
    </div>
  );
};
