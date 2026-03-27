import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '../components/PageHeader';
import { ROUTES } from '../config';
import { getAllJobs, deleteCustomJob } from '../utils/jobStorage';
import { getResumeByJobId } from '../utils/resumeStorage';
import styles from './JobManagement.module.css';

export function JobManagement() {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);

  useEffect(() => {
    setJobs(getAllJobs());
  }, []);

  const handleAdd = () => {
    navigate(ROUTES.EDIT_JOB);
  };

  const handleEdit = (id) => {
    navigate(`/my/jobs/edit/${id}`);
  };

  const handleDelete = (e, jobId) => {
    e.stopPropagation();
    const job = jobs.find(j => j.id === jobId);
    if (!job) return;

    const isCustom =
      job.isCustom ||
      job.id.startsWith('preset_') ||
      job.id.startsWith('custom_');

    if (!isCustom) return; // 预设岗位不可删除

    if (!window.confirm(`确定删除岗位「${job.name}」吗？`)) return;

    deleteCustomJob(jobId);
    setJobs(getAllJobs());
  };

  const canDelete = (job) => {
    return job.isCustom || job.id.startsWith('custom_') || job.id.startsWith('preset_');
  };

  return (
    <div className={styles.page}>
      <PageHeader title="岗位管理" />
      <div className={styles.list}>
        {jobs.map((job) => {
          const resume = getResumeByJobId(job.id);
          const hasResume = !!resume;
          return (
            <div
              key={job.id}
              className={styles.card}
              onClick={() => handleEdit(job.id)}
              onKeyDown={(e) => e.key === 'Enter' && handleEdit(job.id)}
              role="button"
              tabIndex={0}
            >
              <div className={styles.cardMain}>
                <div className={styles.cardHead}>
                  <span className={styles.cardTitle}>{job.name}</span>
                  <span className={hasResume ? styles.tagDone : styles.tagTodo}>
                    {hasResume ? '已上传简历' : '未上传简历'}
                  </span>
                </div>
                {job.description && (
                  <p className={styles.cardDesc}>
                    {job.description.split('\n').slice(0, 2).join(' ')}
                  </p>
                )}
              </div>
              {canDelete(job) && (
                <button
                  type="button"
                  className={styles.deleteBtn}
                  onClick={(e) => handleDelete(e, job.id)}
                  title="删除岗位"
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                    <path d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </button>
              )}
            </div>
          );
        })}
      </div>
      <button type="button" className={styles.addMore} onClick={handleAdd}>
        + 添加更多岗位
      </button>
    </div>
  );
}
