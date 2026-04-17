import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import styles from './MyCollections.module.css';

const TABS = ['全部课程', '面试技巧', '算法基础'];
const ITEMS = [
  { title: 'BAT大厂真题解析系', progress: 0.4 },
];

export function MyCollections() {
  const navigate = useNavigate();

  return (
    <div className={styles.page}>
      <header className={styles.subTopbar}>
        <button type="button" className={styles.backBtn} onClick={() => navigate(ROUTES.MY)}>
          <span className={styles.backArrow}>‹</span>
          <span className={styles.backText}>返回</span>
        </button>
        <h1 className={styles.subTitle}>我的收藏</h1>
        <span className={styles.topSpacer} aria-hidden />
      </header>

      <div className={styles.tabs}>
        {TABS.map((t, i) => (
          <button key={t} type="button" className={i === 0 ? styles.tabActive : styles.tab}>
            {t}
          </button>
        ))}
        <span className={styles.more}>⋯</span>
      </div>

      <section className={styles.section}>
        {ITEMS.map((item, i) => (
          <div key={i} className={styles.card}>
            <div className={styles.cardIcon}>📂</div>
            <div className={styles.cardContent}>
              <div className={styles.cardTitle}>{item.title}</div>
              <div className={styles.progressBar}>
                <div className={styles.progressFill} style={{ width: `${item.progress * 100}%` }} />
              </div>
            </div>
          </div>
        ))}
      </section>
    </div>
  );
}
