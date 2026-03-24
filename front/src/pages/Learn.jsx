import { useState } from 'react';
import styles from './Learn.module.css';

const TABS = ['全部课程', '面试技巧', '算法基础'];

const FEATURED = [
  {
    title: '面试官心理学：如何建立第一印象',
    count: '2,450 人已学习',
    color: 'purple',
  },
  {
    title: '算法与数据结构精讲',
    count: '1,820 人已学习',
    color: 'teal',
  },
  {
    title: '前端工程化与性能优化',
    count: '980 人已学习',
    color: 'blue',
  },
];

export function Learn() {
  const [activeTab, setActiveTab] = useState(0);

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>学习</h1>
      </header>

      {/* 标签切换 */}
      <div className={styles.tabs}>
        {TABS.map((t, i) => (
          <button
            key={t}
            type="button"
            className={activeTab === i ? styles.tabActive : styles.tab}
            onClick={() => setActiveTab(i)}
          >
            {t}
          </button>
        ))}
      </div>

      {/* 内容区域 */}
      <section className={styles.section}>
        <h2 className={styles.sectionTitle}>精选推荐</h2>
        <div className={styles.courseList}>
          {FEATURED.map((item, i) => (
            <div key={i} className={styles.courseCard}>
              <div className={`${styles.courseCover} ${styles[item.color]}`}>
                <span className={styles.courseCoverText}>课程</span>
              </div>
              <div className={styles.courseInfo}>
                <span className={styles.courseTitle}>{item.title}</span>
                <span className={styles.courseCount}>{item.count}</span>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
