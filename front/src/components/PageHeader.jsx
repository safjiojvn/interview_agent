import { useNavigate } from 'react-router-dom';
import styles from './PageHeader.module.css';

/**
 * 通用页面头：返回箭头 + 标题 + 可选右侧操作
 */
export function PageHeader({ title, onBack, right, className }) {
  const navigate = useNavigate();
  const handleBack = () => (onBack ? onBack() : navigate(-1));

  return (
    <header className={[styles.header, className].filter(Boolean).join(' ')}>
      <button type="button" className={styles.back} onClick={handleBack} aria-label="返回">
        ‹
      </button>
      <h1 className={styles.title}>{title}</h1>
      <div className={styles.right}>{right || null}</div>
    </header>
  );
}
