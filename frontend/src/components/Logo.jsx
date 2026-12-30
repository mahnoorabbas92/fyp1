export function LogoMark({ size = 32 }) {
  return (
    <svg className="logo-mark" width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <rect width="48" height="48" rx="12" fill="#2441C4" />
      <path d="M9 37 Q27 37 39 11" fill="none" stroke="#FFFFFF" strokeWidth="3.4" strokeLinecap="round" />
      <path d="M12.5 41.77 L39.5 18.37" fill="none" stroke="#FFC83D" strokeWidth="2.6" strokeLinecap="round" />
      <circle cx="25.5" cy="30.5" r="3.6" fill="#FFFFFF" stroke="#FFC83D" strokeWidth="2.2" />
    </svg>
  )
}

export default function Logo({ size = 32 }) {
  return (
    <span className="logo">
      <LogoMark size={size} />
      <span className="logo-word">Mathlytic</span>
    </span>
  )
}
