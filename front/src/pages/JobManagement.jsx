import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '../components/PageHeader';
import { ROUTES } from '../config';
import styles from './JobManagement.module.css';

// 本地状态模拟，后续可改为接口数据
const INITIAL_JOBS = [
  {
    id: '1',
    title: '高级前端开发工程师',
    desc: '负责AI中台前端架构设计与性能优化,需熟练掌握现代框架。',
    hasResume: true,
  },
  {
    id: '2',
    title: '产品经理(AI方向)',
    desc: '定义AI产品功能边界,编写高质量PRD并跟进算法落地。',
    hasResume: false,
  },
  {
    id: '3',
    title: 'UI/UX 设计师',
    desc: '打造极致的B端体验,包括复杂数据可视化和交互链路重构。',
    hasResume: false,
  },
];

export function JobManagement() {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState(INITIAL_JOBS);

  const handleAdd = () => {
    navigate(ROUTES.EDIT_JOB);
  };

  const handleEdit = (id) => {
    navigate(ROUTES.EDIT_JOB.replace(':id', id));
  };

  return (
    <div className={styles.page}>
      <PageHeader title="岗位管理" />
      <div className={styles.list}>
        {jobs.map((job) => (
          <button
            key={job.id}
            type="button"
            className={styles.card}
            onClick={() => handleEdit(job.id)}
          >
            <div className={styles.cardHead}>
              <span className={styles.cardTitle}>{job.title}</span>
              <span className={job.hasResume ? styles.tagDone : styles.tagTodo}>
                {job.hasResume ? '已上传简历' : '未上传简历'}
              </span>
            </div>
            <p className={styles.cardDesc}>{job.desc}</p>
          </button>
        ))}
      </div>
      <button type="button" className={styles.addMore} onClick={handleAdd}>
        <span className={styles.addIcon}>+</span>
        添加更多岗位
      </button>
    </div>
  );
}
