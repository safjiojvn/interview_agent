import styles from './Learn.module.css';

const TABS = ['全部课程', '面试技巧', '算法基础'];
const ONGOING = {
  title: 'BAT大厂真题解析系',
  progress: 0.4,
};
const FEATURED = [
  { title: '面试官心理学: 如何建立第一印象', count: '2,450 人已参加', color: 'teal' },
  { title: '算法与数据结构精讲', count: '1,820 人已参加', color: 'purple' },
];

export function Learn() {
  return (
    <div className={styles.page}>
      <h1 className={styles.title}>学习中心</h1>
      <div className={styles.tabs}>
        {TABS.map((t, i) => (
          <button key={t} type="button" className={i === 0 ? styles.tabActive : styles.tab}>
            {t}
          </button>
        ))}
        <span className={styles.more}>⋯</span>
      </div>
      <section className={styles.section}>
        <div className={styles.sectionHead}>
          <h2 className={styles.sectionTitle}>最近在学</h2>
          <span className={styles.badge}>正在进行</span>
        </div>
        <div className={styles.card}>
          <div className={styles.cardIcon}>📂</div>
          <div className={styles.cardContent}>
            <div className={styles.cardTitle}>{ONGOING.title}</div>
            <div className={styles.progressBar}>
              <div className={styles.progressFill} style={{ width: `${ONGOING.progress * 100}%` }} />
            </div>
          </div>
        </div>
      </section>
      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>精选推荐</h2>
        {FEATURED.map((item, i) => (
          <div key={i} className={styles.featuredCard}>
            <div className={`${styles.featuredImg} ${styles[item.color]}`}>Course</div>
            <div className={styles.featuredInfo}>
              <div className={styles.featuredTitle}>{item.title}</div>
              <div className={styles.featuredCount}>{item.count}</div>
            </div>
          </div>
        ))}
      </section>
    </div>
  );
}
