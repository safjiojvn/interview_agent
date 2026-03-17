import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ROUTES } from '../config';
import styles from './My.module.css';

const MENUS = [
  { path: ROUTES.JOB_MANAGEMENT, label: '岗位管理', icon: '💼', iconBg: 'green' },
  { path: ROUTES.INTERVIEW_RECORDS, label: '面试记录', icon: '📊', iconBg: 'purple' },
  { path: ROUTES.MY_COLLECTIONS, label: '我的收藏', icon: '📦', iconBg: 'blue' },
];

export function My() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const displayName = user?.name || '职场追梦人';
  const displayId = user?.id || 'AI_20261125';

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div className={styles.avatar}>👤</div>
        <div className={styles.userInfo}>
          <span className={styles.name}>{displayName}</span>
          <span className={styles.id}>ID: {displayId}</span>
        </div>
        <button type="button" className={styles.settings} onClick={() => {}} aria-label="设置">⚙</button>
      </header>
      <div className={styles.stats}>
        <div className={styles.stat}>
          <span className={styles.statValue}>12</span>
          <span className={styles.statLabel}>面试次数</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>85</span>
          <span className={styles.statLabel}>最高得分</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>24h</span>
          <span className={styles.statLabel}>练习时长</span>
        </div>
      </div>
      <div className={styles.menu}>
        {MENUS.map((m) => (
          <button
            key={m.path}
            type="button"
            className={styles.menuItem}
            onClick={() => navigate(m.path)}
          >
            <span className={`${styles.menuIcon} ${styles[m.iconBg]}`}>{m.icon}</span>
            <span className={styles.menuLabel}>{m.label}</span>
            <span className={styles.menuArrow}>›</span>
          </button>
        ))}
      </div>
    </div>
  );
}
