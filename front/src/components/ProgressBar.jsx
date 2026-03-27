import styles from './ProgressBar.module.css';

/**
 * 多步骤进度条
 *
 * @param {{
 *   steps: Array<{ label: string, sub?: string }>,
 *   current: number,       // 0-based，当前进行到哪一步
 *   done?: boolean,        // true 表示全部完成
 *   className?: string,
 * }} props
 *
 * 示例：
 *   <ProgressBar
 *     steps={[
 *       { label: '解析简历', sub: '提取关键信息' },
 *       { label: '创建会话', sub: 'AI 准备问题' },
 *       { label: '生成报告', sub: '综合能力分析' },
 *     ]}
 *     current={1}
 *   />
 */
export function ProgressBar({ steps, current, done = false, className = '' }) {
  const total = steps.length;
  const fillPct = done ? 100 : Math.round((current / total) * 100);

  return (
    <div className={`${styles.wrap} ${className}`}>
      {/* 顶部：当前步骤文字 */}
      <div className={styles.header}>
        <span className={styles.stepLabel}>
          {done ? '✓' : `${current + 1}/${total}`}&nbsp;
          {steps[current]?.label ?? steps[0]?.label}
        </span>
        <span className={styles.percent}>{done ? '完成' : fillPct + '%'}</span>
      </div>

      {/* 进度条轨道 */}
      <div className={styles.track}>
        <div
          className={`${styles.fill} ${done ? styles.fillDone : ''}`}
          style={{ width: `${fillPct}%` }}
        />
      </div>

      {/* 步骤圆点 + 标签 */}
      <div className={styles.steps}>
        {steps.map((step, i) => {
          const isPast = i < current || done;
          const isCurrent = i === current && !done;
          return (
            <div key={i} className={styles.stepItem}>
              <div
                className={`${styles.dot} ${isPast ? styles.dotPast : ''} ${isCurrent ? styles.dotCurrent : ''}`}
              >
                {isPast ? '✓' : i + 1}
              </div>
              <span className={`${styles.stepTitle} ${isCurrent ? styles.stepTitleCurrent : ''}`}>
                {step.label}
              </span>
              {step.sub && (
                <span className={styles.stepSub}>{step.sub}</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
