import { useState } from 'react';
import styles from './Learn.module.css';

const TABS = ['全部课程', '面试技巧', '算法基础', '系统设计'];

const FEATURED = [
  {
    key: 'f1',
    tag: '热门',
    tagLight: false,
    bg: 'dark1',
    title: '面试官心理学：建立第一印象',
    count: '2,450 人已学习',
  },
  {
    key: 'f2',
    tag: '算法',
    tagLight: false,
    bg: 'dark2',
    title: '算法与数据结构精讲',
    count: '1,820 人已学习',
  },
  {
    key: 'f3',
    tag: '前端',
    tagLight: true,
    bg: 'light',
    title: '前端工程化与性能优化',
    count: '980 人已学习',
  },
];

const COURSES = [
  {
    key: 'c1',
    title: '面试官心理学：如何建立第一印象',
    progress: '已学 3/8 节',
    progPct: 37,
    tag: '热门',
    tagType: 'hot',
    icon: 'check',
  },
  {
    key: 'c2',
    title: '算法与数据结构精讲',
    progress: '已学 1/12 节',
    progPct: 8,
    tag: '进行中',
    tagType: 'new',
    icon: 'chart',
  },
];

const TIPS = [
  {
    num: '01',
    title: 'STAR 法则：让你的回答有逻辑有故事',
    desc: '用情境、任务、行动、结果四个维度组织答案，让面试官听得清晰又印象深刻。',
    tag: '行为面试',
    read: '3,210 人已读',
  },
  {
    num: '02',
    title: '如何回答「你的缺点是什么」',
    desc: '避开雷区，用真实但可控的缺点展示自我认知与成长意愿。',
    tag: '常见问题',
    read: '2,780 人已读',
  },
  {
    num: '03',
    title: '薪资谈判：如何不让自己吃亏',
    desc: '掌握报价时机与话术，在不破坏关系的前提下争取最优 offer。',
    tag: 'offer 阶段',
    read: '1,940 人已读',
  },
  {
    num: '04',
    title: '反问环节：问什么让你显得专业',
    desc: '面试最后的反问是加分项，这里有 5 个高质量问题模板。',
    tag: '面试礼仪',
    read: '1,560 人已读',
  },
];

const ALGOS = [
  { kind: 'link', name: '链表', count: '12 题 · 已完成 4', pct: 33 },
  { kind: 'tree', name: '二叉树', count: '18 题 · 已完成 2', pct: 11 },
  { kind: 'grid', name: '动态规划', count: '20 题 · 未开始', pct: 0 },
  { kind: 'search', name: '二分查找', count: '10 题 · 已完成 8', pct: 80 },
  { kind: 'stack', name: '栈与队列', count: '8 题 · 已完成 8', pct: 100 },
  { kind: 'graph', name: '图论', count: '14 题 · 未开始', pct: 0 },
];

const DESIGNS = [
  {
    key: 'd1',
    variant: 'dark',
    tag: '必学',
    title: '如何设计一个短链接系统',
    desc: '从需求分析到数据库选型，完整拆解 TinyURL 的设计思路与权衡。',
    count: '1,230 人已学',
  },
  {
    key: 'd2',
    variant: 'light',
    tag: '热门',
    title: '设计一个消息推送系统',
    desc: '覆盖 Push/Pull 模型、消息队列选型与高可用方案。',
    count: '980 人已学',
  },
  {
    key: 'd3',
    variant: 'darkAlt',
    tag: '进阶',
    title: '分布式限流与熔断设计',
    desc: '令牌桶、漏桶算法对比，以及 Sentinel、Hystrix 的实战应用。',
    count: '760 人已学',
  },
];

/** 算法专题：米色界面线型图标，与课程列表图标气质一致 */
function AlgoGlyph({ kind }) {
  const stroke = 'currentColor';
  const common = { width: 22, height: 22, viewBox: '0 0 24 24', fill: 'none', 'aria-hidden': true };
  switch (kind) {
    case 'link':
      return (
        <svg {...common}>
          <circle cx="6" cy="12" r="2.5" stroke={stroke} strokeWidth="1.6" />
          <circle cx="12" cy="12" r="2.5" stroke={stroke} strokeWidth="1.6" />
          <circle cx="18" cy="12" r="2.5" stroke={stroke} strokeWidth="1.6" />
          <path d="M8.5 12h3M14.5 12h3" stroke={stroke} strokeWidth="1.6" strokeLinecap="round" />
        </svg>
      );
    case 'tree':
      return (
        <svg {...common}>
          <circle cx="12" cy="6" r="2.2" stroke={stroke} strokeWidth="1.6" fill="none" />
          <circle cx="7" cy="17" r="2.2" stroke={stroke} strokeWidth="1.6" fill="none" />
          <circle cx="17" cy="17" r="2.2" stroke={stroke} strokeWidth="1.6" fill="none" />
          <path
            d="M12 8.3 L7.8 14.8 M12 8.3 L16.2 14.8"
            stroke={stroke}
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      );
    case 'grid':
      return (
        <svg {...common}>
          <rect x="5" y="5" width="6" height="6" rx="1" stroke={stroke} strokeWidth="1.5" />
          <rect x="13" y="5" width="6" height="6" rx="1" stroke={stroke} strokeWidth="1.5" />
          <rect x="5" y="13" width="6" height="6" rx="1" stroke={stroke} strokeWidth="1.5" />
          <rect x="13" y="13" width="6" height="6" rx="1" stroke={stroke} strokeWidth="1.5" />
        </svg>
      );
    case 'search':
      return (
        <svg {...common}>
          <circle cx="10.5" cy="10.5" r="5.5" stroke={stroke} strokeWidth="1.6" />
          <path d="M14.5 14.5L19 19" stroke={stroke} strokeWidth="1.6" strokeLinecap="round" />
          <path d="M8 10.5h5" stroke={stroke} strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      );
    case 'stack':
      return (
        <svg {...common}>
          <rect x="6" y="6" width="12" height="3.5" rx="0.8" stroke={stroke} strokeWidth="1.5" />
          <rect x="6" y="11" width="12" height="3.5" rx="0.8" stroke={stroke} strokeWidth="1.5" />
          <rect x="6" y="16" width="12" height="3.5" rx="0.8" stroke={stroke} strokeWidth="1.5" />
        </svg>
      );
    case 'graph':
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="2" stroke={stroke} strokeWidth="1.6" />
          <circle cx="16" cy="8" r="2" stroke={stroke} strokeWidth="1.6" />
          <circle cx="12" cy="16" r="2" stroke={stroke} strokeWidth="1.6" />
          <path d="M9.4 9.4l1.2 4.2M14.6 9.4l-1.2 4.2M10 8h4" stroke={stroke} strokeWidth="1.4" strokeLinecap="round" />
        </svg>
      );
    default:
      return null;
  }
}

function CourseIcon({ type }) {
  if (type === 'check') {
    return (
      <svg width="22" height="22" viewBox="0 0 22 22" fill="none" aria-hidden>
        <rect x="2" y="2" width="18" height="18" rx="4" stroke="#1a1a1a" strokeWidth="1.8" fill="none" />
        <path d="M7 11 L10 14 L15 8" stroke="#1a1a1a" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  return (
    <svg width="22" height="22" viewBox="0 0 22 22" fill="none" aria-hidden>
      <polyline
        points="3,16 8,11 12,15 19,6"
        stroke="#1a1a1a"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
    </svg>
  );
}

export function Learn() {
  const [activeTab, setActiveTab] = useState(0);

  return (
    <div className={styles.page}>
      <div className={styles.pageBody}>
        <div className={styles.tabsShell}>
          <div className={styles.tabs} role="tablist" aria-label="学习分类">
            {TABS.map((t, i) => (
              <button
                key={t}
                type="button"
                role="tab"
                aria-selected={activeTab === i}
                className={activeTab === i ? styles.tabActive : styles.tab}
                onClick={() => setActiveTab(i)}
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        {/* Tab 0：全部课程 */}
        {activeTab === 0 && (
          <div className={styles.tabPanel}>
            <div className={styles.sectionTitle}>精选推荐</div>
            <div className={styles.featuredScroll}>
              {FEATURED.map((f) => (
                <button
                  key={f.key}
                  type="button"
                  className={`${styles.featCard} ${styles[`featBg_${f.bg}`]}`}
                >
                  <span
                    className={`${styles.fcTag} ${f.tagLight ? styles.fcTagLight : styles.fcTagDark}`}
                  >
                    {f.tag}
                  </span>
                  <div className={`${styles.fcTitle} ${f.bg === 'light' ? styles.fcTitleOnLight : ''}`}>
                    {f.title}
                  </div>
                  <div className={styles.fcMeta}>
                    <span
                      className={`${styles.fcCount} ${f.bg === 'light' ? styles.fcCountLight : ''}`}
                    >
                      {f.count}
                    </span>
                    <div
                      className={`${styles.fcBtn} ${f.bg === 'light' ? styles.fcBtnOnLight : ''}`}
                      aria-hidden
                    >
                      ›
                    </div>
                  </div>
                </button>
              ))}
            </div>

            <div className={styles.sectionTitle}>继续学习</div>
            <div className={styles.courseList}>
              {COURSES.map((c) => (
                <button key={c.key} type="button" className={styles.courseCard}>
                  <div className={styles.courseIcon}>
                    <CourseIcon type={c.icon} />
                  </div>
                  <div className={styles.courseInfo}>
                    <div className={styles.courseTitle}>{c.title}</div>
                    <div className={styles.courseMeta}>
                      <span className={styles.courseCount}>{c.progress}</span>
                      <span
                        className={`${styles.ctag} ${
                          c.tagType === 'hot' ? styles.ctagHot : styles.ctagNew
                        }`}
                      >
                        {c.tag}
                      </span>
                    </div>
                    <div className={styles.progWrap}>
                      <div className={styles.prog} style={{ width: `${c.progPct}%` }} />
                    </div>
                  </div>
                  <span className={styles.courseArrow}>›</span>
                </button>
              ))}
            </div>

            <div className={styles.dailyCard}>
              <div className={styles.dailyHeader}>
                <span className={styles.dailyTitle}>每日一题</span>
              </div>
              <div className={styles.dailyQ}>
                请描述 Redis 和 Memcached 的主要区别，以及在什么场景下你会选择使用 Redis？
              </div>
              <div className={styles.dailyFooter}>
                <span className={styles.dailyDiff}>难度：中等 · 后端方向</span>
                <button type="button" className={styles.dailyBtn}>
                  开始作答 →
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Tab 1：面试技巧 */}
        {activeTab === 1 && (
          <div className={styles.tabPanel}>
            <div className={styles.sectionTitle}>高频技巧</div>
            <div className={styles.tipList}>
              {TIPS.map((tip) => (
                <button key={tip.num} type="button" className={styles.tipCard}>
                  <div className={styles.tipTop}>
                    <div className={styles.tipTitle}>{tip.title}</div>
                    <div className={styles.tipNum}>{tip.num}</div>
                  </div>
                  <div className={styles.tipDesc}>{tip.desc}</div>
                  <div className={styles.tipFooter}>
                    <span className={styles.tipTag}>{tip.tag}</span>
                    <span className={styles.tipRead}>{tip.read}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Tab 2：算法基础 */}
        {activeTab === 2 && (
          <div className={styles.tabPanel}>
            <div className={styles.sectionTitle}>专题训练</div>
            <div className={styles.algoGrid}>
              {ALGOS.map((a) => (
                <button key={a.name} type="button" className={styles.algoCard}>
                  <div className={styles.algoIcon}>
                    <AlgoGlyph kind={a.kind} />
                  </div>
                  <div className={styles.algoName}>{a.name}</div>
                  <div className={styles.algoCount}>{a.count}</div>
                  <div className={styles.algoProgWrap}>
                    <div className={styles.algoProg} style={{ width: `${a.pct}%` }} />
                  </div>
                </button>
              ))}
            </div>

            <div className={styles.dailyCard}>
              <div className={styles.dailyHeader}>
                <span className={styles.dailyTitle}>今日算法题</span>
                <span className={styles.dailyBadge}>中等难度</span>
              </div>
              <div className={styles.dailyQ}>给定一个链表，判断链表中是否有环。如果有环，返回环的入口节点。</div>
              <div className={styles.dailyFooter}>
                <span className={styles.dailyDiff}>链表 · 双指针</span>
                <button type="button" className={styles.dailyBtn}>
                  开始作答 →
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Tab 3：系统设计 */}
        {activeTab === 3 && (
          <div className={styles.tabPanel}>
            <div className={styles.sectionTitle}>核心专题</div>
            {DESIGNS.map((d) => (
              <button
                key={d.key}
                type="button"
                className={`${styles.designCard} ${
                  d.variant === 'light' ? styles.designCardLight : ''
                } ${d.variant === 'darkAlt' ? styles.designCardDarkAlt : ''}`}
              >
                <span className={styles.designTag}>{d.tag}</span>
                <div className={styles.designTitle}>{d.title}</div>
                <div className={styles.designDesc}>{d.desc}</div>
                <div className={styles.designFooter}>
                  <span className={styles.designCount}>{d.count}</span>
                  <span className={styles.designBtn}>开始学习</span>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
