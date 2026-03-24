/**
 * 虚拟面试官形象（原创 SVG，豆包式：科技、友好、耳机与眼镜）
 */
import styles from './VirtualInterviewer.module.css';

export function VirtualInterviewer({ speaking }) {
  return (
    <div className={`${styles.wrap} ${speaking ? styles.speaking : ''}`} aria-hidden>
      <div className={styles.glow} />
      <svg
        className={styles.svg}
        viewBox="0 0 200 240"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label="AI 面试官"
      >
        <defs>
          <linearGradient id="skin" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#f5d4c4" />
            <stop offset="100%" stopColor="#e8b8a0" />
          </linearGradient>
          <linearGradient id="hair" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#2d3142" />
            <stop offset="100%" stopColor="#1a1d28" />
          </linearGradient>
          <linearGradient id="headset" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#5ee7df" />
            <stop offset="100%" stopColor="#4facfe" />
          </linearGradient>
          <linearGradient id="neckTech" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#3d4a5c" />
            <stop offset="100%" stopColor="#1e2633" />
          </linearGradient>
        </defs>
        {/* 耳机头梁 */}
        <path
          d="M 40 95 Q 100 35 160 95"
          fill="none"
          stroke="url(#headset)"
          strokeWidth="8"
          strokeLinecap="round"
        />
        <ellipse cx="38" cy="108" rx="14" ry="22" fill="url(#headset)" opacity="0.95" />
        <ellipse cx="162" cy="108" rx="14" ry="22" fill="url(#headset)" opacity="0.95" />
        {/* 头发 */}
        <path
          d="M 55 88 Q 100 42 145 88 L 150 100 Q 100 75 50 100 Z"
          fill="url(#hair)"
        />
        {/* 脸 */}
        <ellipse cx="100" cy="105" rx="48" ry="52" fill="url(#skin)" />
        {/* 眼镜 */}
        <g stroke="#2d3142" strokeWidth="2.5" fill="none">
          <rect x="62" y="92" width="34" height="26" rx="6" />
          <rect x="104" y="92" width="34" height="26" rx="6" />
          <line x1="96" y1="105" x2="104" y2="105" />
        </g>
        <circle cx="79" cy="105" r="4" fill="#1a1d28" />
        <circle cx="121" cy="105" r="4" fill="#1a1d28" />
        {/* 微笑 */}
        <path d="M 82 128 Q 100 138 118 128" fill="none" stroke="#c97b6b" strokeWidth="2.5" strokeLinecap="round" />
        {/* 机械颈 */}
        <rect x="78" y="152" width="44" height="36" rx="8" fill="url(#neckTech)" />
        <rect x="84" y="158" width="8" height="24" rx="2" fill="#4facfe" opacity="0.6" />
        <rect x="96" y="158" width="8" height="24" rx="2" fill="#5ee7df" opacity="0.5" />
        <rect x="108" y="158" width="8" height="24" rx="2" fill="#4facfe" opacity="0.6" />
        {/* 肩 */}
        <ellipse cx="100" cy="198" rx="62" ry="18" fill="#252a38" />
      </svg>
    </div>
  );
}
