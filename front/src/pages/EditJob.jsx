import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { PageHeader } from '../components/PageHeader';
import { ROUTES } from '../config';
import { Button } from '../components/Button';
import { Input, TextArea } from '../components/Input';
import { parseResume } from '../api/interview';
import styles from './EditJob.module.css';

const DEFAULT_JD = `1. 精通React/Vue生态
2. 5年以上前端开发经验
3. 熟悉大规模前端架构设计
4. 有AI大模型集成经验优先`;

export function EditJob() {
  const navigate = useNavigate();
  const { id } = useParams();
  const isEdit = !!id;
  const [title, setTitle] = useState(isEdit ? '高级前端开发工程师' : '');
  const [company, setCompany] = useState('无');
  const [jd, setJd] = useState(DEFAULT_JD);
  const [resumeFile, setResumeFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.type !== 'application/pdf') {
      setError('目前仅支持 PDF 格式简历');
      return;
    }
    setError('');
    setResumeFile(file);
  };

  const handleSave = async () => {
    setError('');
    if (!title.trim()) {
      setError('请填写期望职位名称');
      return;
    }
    if (resumeFile) {
      setUploading(true);
      try {
        await parseResume(resumeFile);
        // 解析成功后可把结果用于 create-session 的 resume 字段
      } catch (err) {
        setError(err.message || '简历解析失败，请检查后端服务');
        setUploading(false);
        return;
      }
      setUploading(false);
    }
    navigate(ROUTES.JOB_MANAGEMENT);
  };

  return (
    <div className={styles.page}>
      <PageHeader
        title="编辑岗位"
        right={<button type="button" onClick={handleSave}>保存</button>}
      />
      <div className={styles.form}>
        <Input
          label="期望职位名称"
          placeholder="高级前端开发工程师"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <div className={styles.field}>
          <label className={styles.label}>目标公司 (可选)</label>
          <div className={styles.select}>无 ▼</div>
        </div>
        <TextArea
          label="岗位描述"
          placeholder="请输入岗位要求..."
          value={jd}
          onChange={(e) => setJd(e.target.value)}
          rows={6}
        />
        <div className={styles.field}>
          <label className={styles.label}>简历上传</label>
          <label className={styles.uploadBtn}>
            <input type="file" accept=".pdf,application/pdf" onChange={handleFileChange} className={styles.hidden} />
            <span className={styles.uploadIcon}>+</span>
            {resumeFile ? resumeFile.name : '点击上传 PDF'}
          </label>
        </div>
        {error && <p className={styles.error}>{error}</p>}
        {uploading && <p className={styles.loading}>正在解析简历...</p>}
      </div>
    </div>
  );
}
