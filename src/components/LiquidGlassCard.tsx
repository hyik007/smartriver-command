import React, { useLayoutEffect, useRef, useState } from 'react';
import LiquidGlass from 'liquid-glass-react';

export type GlassTint = 'neutral' | 'emerald' | 'amber' | 'teal' | 'sky';

interface LiquidGlassCardProps {
  children: React.ReactNode;
  className?: string;
  contentClassName?: string;
  cornerRadius?: number;
  displacementScale?: number;
  blurAmount?: number;
  saturation?: number;
  aberrationIntensity?: number;
  elasticity?: number;
  mode?: 'standard' | 'polar' | 'prominent' | 'shader';
  tint?: GlassTint;
  mouseContainer?: React.RefObject<HTMLElement | null> | null;
  onClick?: () => void;
  testId?: string;
}

const TINT_OVERLAY: Record<GlassTint, string> = {
  neutral: 'bg-slate-950/32',
  emerald: 'bg-emerald-950/30 ring-1 ring-inset ring-emerald-400/25',
  amber: 'bg-amber-950/35 ring-1 ring-inset ring-amber-400/35',
  teal: 'bg-teal-950/32 ring-1 ring-inset ring-teal-400/30',
  sky: 'bg-sky-950/32 ring-1 ring-inset ring-sky-400/30',
};

let resizeSyncFrame: number | null = null;
function scheduleLiquidGlassResync() {
  if (typeof window === 'undefined') return;
  if (resizeSyncFrame !== null) return;
  resizeSyncFrame = window.requestAnimationFrame(() => {
    resizeSyncFrame = null;
    window.dispatchEvent(new Event('resize'));
  });
}

/**
 * Normal-flow responsive wrapper around `liquid-glass-react`.
 * Keeps the SVG displacement filter and specular border layers pixel-aligned
 * as dynamic content expands or resizes, without ever unmounting child inputs.
 */
export const LiquidGlassCard: React.FC<LiquidGlassCardProps> = ({
  children,
  className = '',
  contentClassName = 'p-5',
  cornerRadius = 28,
  displacementScale = 54,
  blurAmount = 0.11,
  saturation = 155,
  aberrationIntensity = 2.2,
  elasticity = 0.035,
  mode = 'standard',
  tint = 'neutral',
  mouseContainer = null,
  onClick,
  testId,
}) => {
  const outerRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const [boxWidth, setBoxWidth] = useState<number>(0);
  const [boxHeight, setBoxHeight] = useState<number>(0);

  useLayoutEffect(() => {
    const outer = outerRef.current;
    const inner = contentRef.current;
    if (!outer) return;

    const measure = () => {
      const nextW = Math.round(outer.clientWidth);
      const nextH = inner ? Math.ceil(inner.getBoundingClientRect().height) : 0;
      if (nextW > 0) {
        setBoxWidth((prev) => {
          if (prev !== nextW) scheduleLiquidGlassResync();
          return nextW;
        });
      }
      if (nextH > 0) {
        setBoxHeight((prev) => {
          if (prev !== nextH) scheduleLiquidGlassResync();
          return nextH;
        });
      }
    };

    measure();

    const ro = new ResizeObserver(() => measure());
    ro.observe(outer);
    if (inner) ro.observe(inner);

    const t1 = window.setTimeout(scheduleLiquidGlassResync, 60);
    const t2 = window.setTimeout(scheduleLiquidGlassResync, 240);

    return () => {
      ro.disconnect();
      window.clearTimeout(t1);
      window.clearTimeout(t2);
    };
  }, []);

  return (
    <div
      ref={outerRef}
      data-testid={testId}
      className={`relative w-full ${className}`}
      style={{ height: boxHeight > 0 ? `${boxHeight}px` : undefined }}
    >
      <LiquidGlass
        displacementScale={displacementScale}
        blurAmount={blurAmount}
        saturation={saturation}
        aberrationIntensity={aberrationIntensity}
        elasticity={elasticity}
        cornerRadius={cornerRadius}
        padding="0px"
        mode={mode}
        mouseContainer={mouseContainer}
        onClick={onClick}
        style={{
          position: 'absolute',
          top: '50%',
          left: '50%',
        }}
      >
        <div
          ref={contentRef}
          style={{
            width: boxWidth > 0 ? `${boxWidth}px` : '100%',
            borderRadius: `${cornerRadius}px`,
            fontFamily: 'inherit',
            textShadow: 'none',
          }}
          className={`font-sans text-sm leading-normal text-left text-slate-100 ${TINT_OVERLAY[tint]} ${contentClassName}`}
        >
          {children}
        </div>
      </LiquidGlass>
    </div>
  );
};

interface LiquidGlassPillProps {
  children: React.ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  className?: string;
  contentClassName?: string;
  mouseContainer?: React.RefObject<HTMLElement | null> | null;
  testId?: string;
  ariaLabel?: string;
  title?: string;
}

/**
 * Compact pill-sized interactive Liquid Glass button (for header actions / floating pills).
 */
export const LiquidGlassPill: React.FC<LiquidGlassPillProps> = ({
  children,
  onClick,
  disabled = false,
  className = '',
  contentClassName = 'px-3.5 py-2',
  mouseContainer = null,
  testId,
  ariaLabel,
  title,
}) => {
  const innerRef = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState<{ w: number; h: number }>({ w: 0, h: 0 });

  useLayoutEffect(() => {
    const inner = innerRef.current;
    if (!inner) return;
    const measure = () => {
      const r = inner.getBoundingClientRect();
      const nextW = Math.ceil(r.width);
      const nextH = Math.ceil(r.height);
      if (nextW > 0 && nextH > 0) {
        setSize((prev) => {
          if (prev.w !== nextW || prev.h !== nextH) {
            scheduleLiquidGlassResync();
            return { w: nextW, h: nextH };
          }
          return prev;
        });
      }
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(inner);
    return () => ro.disconnect();
  }, []);

  return (
    <div
      role="button"
      tabIndex={disabled ? -1 : 0}
      data-testid={testId}
      aria-label={ariaLabel}
      aria-disabled={disabled}
      title={title}
      onKeyDown={(e) => {
        if (!disabled && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          onClick?.();
        }
      }}
      className={`relative inline-block shrink-0 select-none focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-300/80 rounded-full ${
        disabled ? 'opacity-50 pointer-events-none' : 'cursor-pointer'
      } ${className}`}
      style={{
        width: size.w > 0 ? `${size.w}px` : undefined,
        height: size.h > 0 ? `${size.h}px` : undefined,
      }}
    >
      <LiquidGlass
        displacementScale={58}
        blurAmount={0.09}
        saturation={165}
        aberrationIntensity={2.5}
        elasticity={0.22}
        cornerRadius={999}
        padding="0px"
        mouseContainer={mouseContainer}
        onClick={disabled ? undefined : onClick}
        style={{
          position: 'absolute',
          top: '50%',
          left: '50%',
        }}
      >
        <div
          ref={innerRef}
          style={{ fontFamily: 'inherit', textShadow: 'none' }}
          className={`font-sans text-xs font-bold leading-none whitespace-nowrap flex items-center justify-center gap-1.5 text-white ${contentClassName}`}
        >
          {children}
        </div>
      </LiquidGlass>
    </div>
  );
};
