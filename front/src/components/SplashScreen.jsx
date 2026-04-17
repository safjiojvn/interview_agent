import { useEffect, useRef, useState } from 'react';
import logoUrl from '../assets/logo.png';
import styles from './SplashScreen.module.css';

const PARTICLE_COUNT = 28;

function initParticles() {
  return Array.from({ length: PARTICLE_COUNT }, () => ({
    x: Math.random() * 100,
    y: Math.random() * 100,
    vx: (Math.random() - 0.5) * 0.025,
    vy: (Math.random() - 0.5) * 0.025,
    r: Math.random() * 2 + 1.5,
  }));
}

export function SplashScreen({ onComplete }) {
  const canvasRef = useRef(null);
  const particlesRef = useRef(initParticles());
  const animRef = useRef(null);
  const [fading, setFading] = useState(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let running = true;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resize();
    window.addEventListener('resize', resize);

    const draw = () => {
      if (!running) return;
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const w = canvas.width;
      const h = canvas.height;
      const pts = particlesRef.current;

      pts.forEach((p) => {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < 0 || p.x > 100) p.vx *= -1;
        if (p.y < 0 || p.y > 100) p.vy *= -1;
      });

      for (let i = 0; i < pts.length; i++) {
        for (let j = i + 1; j < pts.length; j++) {
          const dx = (pts[j].x - pts[i].x) * w / 100;
          const dy = (pts[j].y - pts[i].y) * h / 100;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < 130) {
            ctx.beginPath();
            ctx.moveTo(pts[i].x * w / 100, pts[i].y * h / 100);
            ctx.lineTo(pts[j].x * w / 100, pts[j].y * h / 100);
            ctx.strokeStyle = `rgba(26, 26, 26, ${0.09 * (1 - dist / 130)})`;
            ctx.lineWidth = 1;
            ctx.stroke();
          }
        }
      }

      pts.forEach((p) => {
        ctx.beginPath();
        ctx.arc(p.x * w / 100, p.y * h / 100, p.r, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(26, 26, 26, 0.13)';
        ctx.fill();
      });

      animRef.current = requestAnimationFrame(draw);
    };

    draw();

    const timer = setTimeout(() => setFading(true), 2900);
    const complete = setTimeout(() => onComplete?.(), 3300);

    return () => {
      running = false;
      cancelAnimationFrame(animRef.current);
      window.removeEventListener('resize', resize);
      clearTimeout(timer);
      clearTimeout(complete);
    };
  }, [onComplete]);

  return (
    <div className={`${styles.splash} ${fading ? styles.fading : ''}`}>
      <canvas ref={canvasRef} className={styles.canvas} />

      <div className={styles.content}>
        <div className={styles.logoWrap}>
          <img
            src={logoUrl}
            alt="Offer++"
            className={styles.logo}
          />
        </div>
        <h1 className={styles.wordmark}>Offer++</h1>
        <p className={styles.tagline}>AI 驱动，精准备战，赢得 Offer</p>
      </div>

      <div className={styles.progressTrack}>
        <div className={styles.progressBar} />
      </div>

      <span className={styles.version}>v1.0.0</span>
    </div>
  );
}
