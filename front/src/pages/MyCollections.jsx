import { PageHeader } from '../components/PageHeader';
import styles from './Learn.module.css';

const TABS = ['全部课程', '面试技巧', '算法基础'];
const ITEMS = [
  { title: 'BAT大厂真题解析系', progress: 0.4 },
];

export function MyCollections() {
  return (
    <div className={styles.page}>
      <PageHeader title="我的收藏" />
      <div className={styles.tabs} style={{ marginTop: 16 }}>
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
