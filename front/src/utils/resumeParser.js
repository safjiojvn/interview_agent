/**
 * 本地简历解析（不依赖后端）
 * 支持 PDF 和 Word (.docx) 格式
 */
import * as pdfjsLib from 'pdfjs-dist';
import mammoth from 'mammoth';

// 修复 pdfjs-dist 的 Promise.try 兼容性问题
if (typeof Promise.try === 'undefined') {
  Promise.try = function(fn) {
    return new Promise((resolve, reject) => {
      try {
        resolve(fn());
      } catch (e) {
        reject(e);
      }
    });
  };
}

// PDF.js worker 必须单独指定
pdfjsLib.GlobalWorkerOptions.workerSrc = new URL(
  'pdfjs-dist/build/pdf.worker.min.mjs',
  import.meta.url
).href;

/**
 * 从文本中提取结构化信息（姓名、邮箱、手机、学历等）
 * @param {string} text - 原始文本
 * @returns {object} 解析后的结构化数据
 */
function parseResumeText(text) {
  const lines = text.split(/\r?\n/).map(l => l.trim()).filter(Boolean);
  const fullText = lines.join('\n');

  // PDF.js 提取中文时每个字符之间有空格，需合并
  // 例如 "林 泽 宇" → "林泽宇"
  const merged = fullText.replace(/\s+([\u4e00-\u9fa5])/g, '$1');

  // 姓名：优先查找 "姓  名：" 后面的值，其次行首中文名
  const name = (() => {
    const match = merged.match(/姓\s*名[：:]\s*([\u4e00-\u9fa5]{2,4})/);
    if (match) return match[1];
    for (let i = 0; i < Math.min(5, lines.length); i++) {
      const lm = lines[i].replace(/\s+/g, '').match(/^([\u4e00-\u9fa5]{2,4})$/);
      if (lm) return lm[1];
    }
    return '';
  })();

  // 手机号：11位手机
  const phone = (() => {
    const match = merged.match(/1[3-9]\d{9}/);
    return match ? match[0] : '';
  })();

  // 邮箱
  const email = (() => {
    const match = merged.match(/[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}/);
    return match ? match[0] : '';
  })();

  // 学历：优先 "学  历：" 后面的值，其次关键词
  const education = (() => {
    const m = merged.match(/学\s*历[：:]\s*([^\s]{2,10})/);
    if (m) return m[1];
    const keywords = ['博士', '硕士', '研究生', '本科', '学士', '大专', '高中', '中专'];
    return keywords.find(k => merged.includes(k)) || '';
  })();

  // 工作年限：优先 "工作年限" 后面的值
  const experienceYears = (() => {
    const match = merged.match(/(?:工作年限|工作年限)[：:\s]*(\d+)\s*年/);
    if (match) return match[1] + '年';
    const m2 = merged.match(/(\d+)\s*年/);
    return m2 ? m2[1] + '年' : '';
  })();

  // 求职意向 / 目标岗位
  const targetPosition = (() => {
    const match = merged.match(/(?:求职意向|应聘岗位|期望职位|目标岗位)[：:]\s*(.+?)(?:\s{2,}|$)/);
    return match ? match[1].trim() : '';
  })();

  // 技能列表（关键词匹配）
  const skills = [];
  const skillKeywords = [
    'JavaScript', 'TypeScript', 'React', 'Vue', 'Angular', 'Node.js',
    'Python', 'Java', 'Go', 'C++', 'C#', 'PHP', 'Ruby', 'Rust',
    'HTML', 'CSS', 'Sass', 'Less',
    'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', 'Redis',
    'Git', 'Docker', 'Kubernetes', 'AWS', 'Azure', 'GCP',
    'Linux', 'Nginx', 'Apache',
    'Spring', 'Django', 'Flask', 'FastAPI',
    'TensorFlow', 'PyTorch', '机器学习', '深度学习', 'NLP',
    'Figma', 'Sketch', 'Adobe', 'Photoshop', 'Illustrator',
    'Axure', '墨刀', 'PRD', '需求分析', '产品设计',
    '项目管理', '敏捷开发', 'Scrum', 'JIRA',
  ];
  for (const s of skillKeywords) {
    if (merged.includes(s)) skills.push(s);
  }

  return {
    name,
    phone,
    email,
    education,
    experienceYears,
    targetPosition,
    skills,
    rawText: merged,
  };
}

/**
 * 解析 PDF 文件
 * @param {File} file
 * @returns {Promise<{parsedText: string, parsedData: object}>}
 */
export async function parsePDF(file) {
  const arrayBuffer = await file.arrayBuffer();
  const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
  const lines = [];

  for (let i = 1; i <= pdf.numPages; i++) {
    const page = await pdf.getPage(i);
    const content = await page.getTextContent();
    const pageText = content.items.map(item => item.str).join(' ');
    lines.push(pageText);
  }

  const fullText = lines.join('\n');
  console.log('[parsePDF] 提取文本长度:', fullText.length);
  return {
    parsedText: fullText,
    parsedData: parseResumeText(fullText),
  };
}

/**
 * 解析 Word (.docx) 文件
 * @param {File} file
 * @returns {Promise<{parsedText: string, parsedData: object}>}
 */
export async function parseDOCX(file) {
  const arrayBuffer = await file.arrayBuffer();
  const result = await mammoth.extractRawText({ arrayBuffer });
  const fullText = result.value;
  console.log('[parseDOCX] 提取文本长度:', fullText.length);
  return {
    parsedText: fullText,
    parsedData: parseResumeText(fullText),
  };
}

/**
 * 解析图片简历（OCR 预留接口，暂用占位）
 * @param {File} file
 */
export async function parseImage(file) {
  // TODO: 可接入 Tesseract.js OCR 或后端服务
  console.warn('[parseImage] 图片简历暂不支持解析，仅存储文件信息');
  return {
    parsedText: `[图片简历] ${file.name}（${(file.size / 1024).toFixed(1)} KB）`,
    parsedData: {
      name: '',
      phone: '',
      email: '',
      education: '',
      experienceYears: '',
      targetPosition: '',
      skills: [],
      rawText: '',
      note: '图片格式暂不支持文字解析',
    },
  };
}

/**
 * 根据文件类型自动解析
 * @param {File} file
 * @returns {Promise<{parsedText: string, parsedData: object}>}
 */
export async function parseResume(file) {
  const type = file.type;
  if (type === 'application/pdf') {
    return parsePDF(file);
  } else if (
    type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
    type === 'application/msword'
  ) {
    return parseDOCX(file);
  } else if (type.startsWith('image/')) {
    return parseImage(file);
  } else {
    throw new Error(`不支持的文件格式: ${type}，支持 PDF、Word、图片`);
  }
}
