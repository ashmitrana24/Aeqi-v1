import React from "react";

export function ExternalLinkIcon({ className = "size-3" }: { className?: string }) {
  return (
    <svg
      height="12"
      width="12"
      viewBox="0 0 12 12"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M4.37255 2.875H9.125M9.125 2.875V8.12291M9.125 2.875L3.25 8.75"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.5"
      />
    </svg>
  );
}

export function ChevronDownIcon({ className = "size-3" }: { className?: string }) {
  return (
    <svg
      height="24"
      width="24"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M6 9l6 6 6-6"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="2"
      />
    </svg>
  );
}

export function CopyIcon({ className = "size-3.5" }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <rect width="14" height="14" x="8" y="8" rx="2" ry="2" />
      <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
    </svg>
  );
}

export function CheckIcon({ className = "size-3.5" }: { className?: string }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

export function ForkIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M4.33333 8H3.70833V8.625H4.33333V8ZM11.6667 8V8.625C12.0118 8.625 12.2917 8.34522 12.2917 8H11.6667ZM8 8H7.375V10.6667H8H8.625V8H8ZM8 8V7.375H4.33333V8V8.625H8V8ZM4.33333 8H4.95833V5.33333H4.33333H3.70833V8H4.33333ZM8 8V8.625H11.6667V8V7.375H8V8ZM11.6667 8H12.2917V5.33333H11.6667H11.0417V8H11.6667Z"
        fill="currentColor"
      />
      <circle cx="4.33" cy="3.67" r="1.5" stroke="currentColor" strokeWidth="1.2" />
      <circle cx="11.67" cy="3.67" r="1.5" stroke="currentColor" strokeWidth="1.2" />
      <circle cx="8" cy="12.33" r="1.5" stroke="currentColor" strokeWidth="1.2" />
    </svg>
  );
}

export function SpeedGaugeIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M8.5 7.745V3.667L14.167 8 8.5 12.334V8.255M8.5 7.745L3.167 3.667V12.334L8.5 8.255M8.5 7.745V8.255"
        stroke="currentColor"
        strokeLinecap="square"
        strokeWidth="1.25"
      />
    </svg>
  );
}

export function LayersIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M2 5.5L8 2.5L14 5.5L8 8.5L2 5.5Z"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
      <path
        d="M2 8.5L8 11.5L14 8.5"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
      <path
        d="M2 11.5L8 14.5L14 11.5"
        stroke="currentColor"
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function TargetIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <rect x="2.5" y="2.5" width="11" height="11" rx="1.5" stroke="currentColor" strokeWidth="1.2" />
      <path d="M5.5 8H10.5M8 5.5V10.5" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" />
    </svg>
  );
}

export function ExtendLogo({ className = "h-6 w-auto text-black" }: { className?: string }) {
  return (
    <svg
      height="24"
      viewBox="0 0 129 24"
      width="129"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      className={className}
    >
      <path
        d="M120.823 20.6278C117.084 20.6278 114.803 17.5217 114.803 13.4812C114.803 9.41308 117.194 6.33454 120.96 6.33454C122.884 6.33454 124.423 7.35156 125.028 8.42355V1.11202H128.189V20.3529H125.028V18.5113C124.423 19.5833 122.774 20.6278 120.823 20.6278ZM121.592 18.044C123.379 18.044 125.028 16.3948 125.028 13.4812C125.028 10.5675 123.379 8.91832 121.592 8.91832H121.372C119.448 8.91832 117.964 10.5675 117.964 13.4537C117.964 16.3673 119.448 18.044 121.372 18.044H121.592Z"
        fill="currentColor"
      />
      <path
        d="M99.6018 20.3529V6.60941H102.763V8.61596C103.587 7.2691 105.072 6.33454 107.023 6.33454C110.267 6.33454 111.888 8.42355 111.888 11.3921V20.3529H108.727V11.8594C108.727 10.0178 107.903 8.91832 106.281 8.91832H106.061C104.302 8.91832 102.763 10.4576 102.763 12.684V20.3529H99.6018Z"
        fill="currentColor"
      />
      <path
        d="M90.422 20.6278C86.9861 20.6278 83.9075 18.1264 83.9075 13.4812C83.9075 9.08324 86.6288 6.33454 90.367 6.33454C94.2701 6.33454 96.4691 9.11073 96.4691 12.9039C96.4691 13.3712 96.4416 13.811 96.4141 14.3058H87.0411C87.151 16.7246 88.8552 18.044 90.422 18.044H90.6419C91.9887 18.044 93.0057 17.3018 93.2806 16.1199H96.4141C95.8369 18.8411 93.583 20.6278 90.422 20.6278ZM87.1235 11.8594H93.3631C93.2806 9.90785 91.9337 8.91832 90.422 8.91832H90.2021C88.6903 8.91832 87.3159 9.85287 87.1235 11.8594Z"
        fill="currentColor"
      />
      <path
        d="M78.6423 20.3529C76.4983 20.3529 75.3164 19.171 75.3164 17.027V9.22067H72.4028V6.60941H75.3164V2.15652H78.4774V6.60941H81.6384V9.22067H78.4774V16.2848C78.4774 17.3568 78.7522 17.6317 79.8242 17.6317H82.0507V20.3529H78.6423Z"
        fill="currentColor"
      />
      <path
        d="M58.0125 20.3529L63.0426 13.4262L58.1499 6.60941H61.7232L64.8292 10.9249L67.9628 6.60941H71.4536L66.5884 13.3437L71.591 20.3529H68.0177L64.7743 15.845L61.5033 20.3529H58.0125Z"
        fill="currentColor"
      />
      <path
        d="M50.9363 20.6278C47.5004 20.6278 44.4219 18.1264 44.4219 13.4812C44.4219 9.08324 47.1431 6.33454 50.8813 6.33454C54.7845 6.33454 56.9834 9.11073 56.9834 12.9039C56.9834 13.3712 56.9559 13.811 56.9285 14.3058H47.5554C47.6654 16.7246 49.3695 18.044 50.9363 18.044H51.1562C52.5031 18.044 53.5201 17.3018 53.7949 16.1199H56.9285C56.3512 18.8411 54.0973 20.6278 50.9363 20.6278ZM47.6379 11.8594H53.8774C53.7949 9.90785 52.4481 8.91832 50.9363 8.91832H50.7164C49.2046 8.91832 47.8303 9.85287 47.6379 11.8594Z"
        fill="currentColor"
      />
      <path
        d="M6.3782 13.7746L4.28874 14.8056C4.11382 14.8899 4.11382 15.1367 4.28874 15.2211L15.8924 20.9462C16.1423 21.068 16.433 21.068 16.6797 20.9462L28.2864 15.2211C28.4582 15.1367 28.4582 14.8899 28.2864 14.8056L26.2 13.7746C27.3838 13.1937 28.5145 12.6378 29.4578 12.1787C30.2605 12.5722 31.0666 12.9689 31.8693 13.3625C32.3003 13.5749 32.5721 14.0123 32.5721 14.4932V15.5426C32.5721 16.0204 32.3003 16.4609 31.8693 16.6733C31.8693 16.6733 19.5816 22.7016 17.5542 23.6887C16.7296 24.0916 15.8955 24.1103 15.0615 23.7043C12.8123 22.6078 1.9646 17.2857 0.705842 16.6672C0.274806 16.4579 0 16.0174 0 15.5395V14.4899C4.1552e-05 14.012 0.271779 13.5715 0.702792 13.3591C1.43993 12.9968 2.2584 12.5973 3.12047 12.1756C4.06685 12.641 5.19446 13.1937 6.3782 13.7746Z"
        fill="currentColor"
      />
      <path
        d="M15.1021 6.30652C15.9017 5.92234 16.717 5.9348 17.5103 6.32207C20.1715 7.62145 22.8297 8.92398 25.4878 10.2265L22.249 11.8257L16.6797 9.07681C16.433 8.955 16.1423 8.955 15.8924 9.07681L10.3262 11.8257L7.0874 10.2265C11.2142 8.20664 15.0743 6.3201 15.1021 6.30652Z"
        fill="currentColor"
      />
      <path
        clipRule="evenodd"
        d="M16.2893 0C16.6984 1.91708e-05 17.1074 0.0970011 17.5103 0.293745C22.3018 2.63326 27.0841 4.98521 31.8693 7.33722C32.3003 7.54649 32.5721 7.9868 32.5721 8.46461V9.51422C32.5721 9.99522 32.3004 10.4357 31.8693 10.645C31.8693 10.645 19.5816 16.6732 17.5542 17.6634C17.1357 17.8696 16.692 17.9727 16.2859 17.9727C15.8799 17.9727 15.4707 17.8758 15.0615 17.6759C12.8124 16.5795 1.9646 11.2604 0.705842 10.6419C0.274826 10.4295 2.31482e-05 9.99216 0 9.51117V8.46461C4.59913e-05 7.98366 0.271816 7.54656 0.702792 7.33417C5.8977 4.7819 15.0599 0.301869 15.1021 0.281239C15.4957 0.0938275 15.8801 0 16.2893 0ZM16.2859 2.96124C16.1516 2.96126 16.0173 2.98909 15.8924 3.05153L4.28874 8.77696C4.11382 8.86442 4.11382 9.10831 4.28874 9.19577L15.8924 14.9209C16.0173 14.9802 16.1516 15.0115 16.2859 15.0115C16.4202 15.0115 16.5548 14.9802 16.6797 14.9209L28.2864 9.19577C28.4582 9.10831 28.4582 8.86442 28.2864 8.77696L16.6797 3.05153C16.5548 2.98906 16.4202 2.96124 16.2859 2.96124Z"
        fill="currentColor"
        fillRule="evenodd"
      />
    </svg>
  );
}

export function GeminiIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M12 0C12 6.627 6.627 12 0 12C6.627 12 12 17.373 12 24C12 17.373 17.373 12 24 12C17.373 12 12 6.627 12 0Z" />
    </svg>
  );
}

export function AzureIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M13.05 2.25L4.5 17.75H10.85L13.05 2.25Z" />
      <path d="M13.6 5.5L9.35 13.85L15.35 19.5H20.5L13.6 5.5Z" />
    </svg>
  );
}

export function AwsIcon({ className = "size-5" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M6.2 10.5C6.2 9.5 7 8.8 8.1 8.8C8.9 8.8 9.6 9.2 9.9 9.8L11.2 8.7C10.5 7.7 9.4 7.2 8.1 7.2C5.9 7.2 4.4 8.7 4.4 10.7C4.4 12.8 5.9 14.2 8.1 14.2C9.4 14.2 10.5 13.7 11.2 12.7L9.9 11.6C9.6 12.2 8.9 12.6 8.1 12.6C7 12.6 6.2 11.9 6.2 10.5ZM13 7.5H14.8V14H13V7.5ZM16.5 14H18.3V10.1C18.3 9.3 18.9 8.8 19.6 8.8C20.4 8.8 20.9 9.3 20.9 10.1V14H22.7V9.9C22.7 8.3 21.6 7.3 20.2 7.3C19.2 7.3 18.4 7.8 18 8.6V7.5H16.5V14Z" />
      <path d="M3.5 17.5C7.2 20.2 12.2 20.5 16.5 18.5C17 18.3 16.8 17.5 16.2 17.7C12.3 19.5 7.8 19.2 4.3 16.8C3.8 16.5 3.1 17.2 3.5 17.5Z" />
      <path d="M17.5 16.8L18.8 18.2L17.2 19.5L18.5 19.9L20.8 18L18.7 15.5L17.5 16.8Z" />
    </svg>
  );
}

export function ShieldCheckIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className={className}>
      <path d="M9.25 11.5L11 13.25L14.75 9.5M12 2.75L20.25 5.5V11.9123C20.25 16.8848 16 19.25 12 21.4079C8 19.25 3.75 16.8848 3.75 11.9123V5.5L12 2.75Z" strokeLinecap="square" />
    </svg>
  );
}

export function FastForwardIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.25" className={className}>
      <path d="M8.5 7.745V3.667L14.167 8 8.5 12.334V8.255M8.5 7.745L3.167 3.667V12.334L8.5 8.255M8.5 7.745V8.255" strokeLinecap="square" />
    </svg>
  );
}

export function SparklesIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.25" className={className}>
      <path d="M2.5 12.167H4.833M2.5 8H6.167M2.5 3.833H13.5M11.333 7L12.333 9L14.333 10L12.333 11L11.333 13L10.333 11L8.333 10L10.333 9L11.333 7Z" strokeLinecap="square" />
    </svg>
  );
}

export function WorkflowIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.25" className={className}>
      <path d="M3 4a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zm10 0a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zm-5 8a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM3 4v3a2 2 0 0 0 2 2h3m5-5v3a2 2 0 0 1-2 2H8m0 0v-2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function AnalyticsIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.25" className={className}>
      <path d="M2 13h12M4 10V6M8 10V3M12 10V8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function CornerDots({ dotClassName = "bg-[var(--hue-line,#d6d3d1)]" }: { dotClassName?: string } = {}) {
  return (
    <>
      <div
        aria-hidden="true"
        className={`size-1.5 rounded-full ${dotClassName} absolute top-2.5 left-2.5 pointer-events-none`}
      />
      <div
        aria-hidden="true"
        className={`size-1.5 rounded-full ${dotClassName} absolute top-2.5 right-2.5 pointer-events-none`}
      />
      <div
        aria-hidden="true"
        className={`size-1.5 rounded-full ${dotClassName} absolute bottom-2.5 left-2.5 pointer-events-none`}
      />
      <div
        aria-hidden="true"
        className={`size-1.5 rounded-full ${dotClassName} absolute bottom-2.5 right-2.5 pointer-events-none`}
      />
    </>
  );
}

// Brand geometry from the Aeqi stack logo kit. Paths use currentColor so the
// mark follows the surrounding text color in light and dark mode.
const STACK_LAYER_LOW = "M4,66 L50,90 L96,66";
const STACK_LAYER_MID = "M4,48 L50,72 L96,48";
const STACK_PLATE = "M50,6 L96,30 L50,54 L4,30 Z";

function StackMarkPaths({ animated = false }: { animated?: boolean }) {
  return (
    <>
      <g fill="none" stroke="currentColor" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round">
        <path className={animated ? "aeqi-l1" : undefined} d={STACK_LAYER_LOW} opacity="0.32" />
        <path className={animated ? "aeqi-l2" : undefined} d={STACK_LAYER_MID} opacity="0.62" />
        {animated && <path className="aeqi-l3" d={STACK_PLATE} />}
      </g>
      <path
        className={animated ? "aeqi-plate" : undefined}
        d={STACK_PLATE}
        fill="currentColor"
        stroke="currentColor"
        strokeWidth="8"
        strokeLinejoin="round"
      />
    </>
  );
}

/** The Aeqi stack mark on its own: a solid plate over two receding layers. */
export function AeqiMark({ className = "size-6 text-current" }: { className?: string }) {
  return (
    <svg viewBox="-2 0 104 96" fill="none" xmlns="http://www.w3.org/2000/svg" className={className} aria-hidden="true">
      <StackMarkPaths />
    </svg>
  );
}

// Alias ClauseMark to AeqiMark for backward compatibility
export const ClauseMark = AeqiMark;

/**
 * Full Aeqi lockup: stack mark plus the drawn lowercase wordmark.
 * Size it with `logoClassName` (set a height; width follows the 331:96 ratio)
 * and color it with `className`. `animated` plays the kit's draw-in sequence
 * once on mount; it is skipped under prefers-reduced-motion.
 */
export function AeqiLogo({
  className = "text-stone-900",
  logoClassName = "h-8 w-auto",
  title = "Aeqi",
  animated = false,
  decorative = false,
}: {
  className?: string;
  logoClassName?: string;
  title?: string;
  animated?: boolean;
  /** Set when the logo sits inside an element that already has an accessible name, such as a labelled link. */
  decorative?: boolean;
}) {
  return (
    <span className={`inline-flex items-center leading-none ${animated ? "aeqi-logo-animated " : ""}${className}`}>
      <svg
        viewBox="-6 0 331 96"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className={`${logoClassName} aspect-[331/96] shrink-0`}
        role={decorative ? undefined : "img"}
        aria-label={decorative ? undefined : title}
        aria-hidden={decorative ? true : undefined}
      >
        <StackMarkPaths animated={animated} />
        <g className={animated ? "aeqi-word" : undefined} transform="translate(134,25) scale(0.46)">
          <g fill="none" stroke="currentColor" strokeWidth="9" strokeLinecap="round">
            <path d="M92,50 A42,42 0 1,1 8,50 A42,42 0 1,1 92,50" />
            <path d="M92,8 L92,92" />
            <path d="M138,50 L222,50" />
            <path d="M222,50 A42,42 0 1,0 211.21,78.10" />
            <path d="M352,50 A42,42 0 1,1 268,50 A42,42 0 1,1 352,50" />
            <path d="M352,8 L352,150" />
            <path d="M398,8 L398,92" />
          </g>
          <circle cx="398" cy="-28" r="7" fill="currentColor" />
        </g>
      </svg>
    </span>
  );
}

export function XTwitterIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
  );
}

export function LinkedInIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M19 0h-14c-2.761 0-5 2.239-5 5v14c0 2.761 2.239 5 5 5h14c2.762 0 5-2.239 5-5v-14c0-2.761-2.238-5-5-5zm-11 19h-3v-11h3v11zm-1.5-12.268c-.966 0-1.75-.79-1.75-1.764s.784-1.764 1.75-1.764 1.75.79 1.75 1.764-.783 1.764-1.75 1.764zm13.5 12.268h-3v-5.604c0-3.368-4-3.113-4 0v5.604h-3v-11h3v1.765c1.396-2.586 7-2.777 7 2.476v6.759z" />
    </svg>
  );
}

export function GithubIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" />
    </svg>
  );
}

export function DiscordIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.874-1.295 1.226-1.994.021-.041.001-.09-.041-.106a13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128 10.2 10.2 0 0 0 .372-.292.074.074 0 0 1 .077-.01c3.929 1.793 8.18 1.793 12.061 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127 12.299 12.299 0 0 1-1.873.894.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028 19.839 19.839 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.028zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.956-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.956 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z" />
    </svg>
  );
}

export function YouTubeIcon({ className = "size-4" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className}>
      <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z" />
    </svg>
  );
}

