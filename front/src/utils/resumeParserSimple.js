/**
 * 简历文本提取（不依赖后端，备用方案）
 * parsePDFLocal 是 MinerU 不可用时的 fallback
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

pdfjsLib.GlobalWorkerOptions.workerSrc = new URL(
  'pdfjs-dist/build/pdf.worker.min.mjs',
  import.meta.url
).href;

/** 从纯文本中结构化提取关键字段 */
export function parseResumeText(text) {
  const fullText = text.trim();
  const lines = fullText.split(/\r?\n/).map(l => l.trim()).filter(Boolean);

  // PDF.js 提取中文时每个字符之间有空格，需合并
  // 例如 "林 泽 宇" → "林泽宇"
  const merged = fullText.replace(/\s+([\u4e00-\u9fa5])/g, '$1');

  // 姓名：优先查找 "姓  名：" 后面的值，其次行首中文名
  const name = (() => {
    const m = merged.match(/姓\s*名[：:]\s*([\u4e00-\u9fa5]{2,4})/);
    if (m) return m[1];
    // 在前5行找不含关键词的行首人名（2-4个汉字）
    for (let i = 0; i < Math.min(5, lines.length); i++) {
      const lm = lines[i].replace(/\s+/g, '').match(/^([\u4e00-\u9fa5]{2,4})$/);
      if (lm) return lm[1];
    }
    return '';
  })();

  // 手机号
  const phone = (merged.match(/1[3-9]\d{9}/) || [])[0] || '';

  // 邮箱
  const email = (merged.match(/[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}/) || [])[0] || '';

  // 学历：优先 "学  历：" 后面的值，其次关键词
  const degree = (() => {
    const m = merged.match(/学\s*历[：:]\s*([^\s]{2,10})/);
    if (m) return m[1];
    return ['博士','硕士','研究生','本科','学士','大专','高中','中专'].find(k => merged.includes(k)) || '';
  })();

  // 工作年限：查找 "工作年限" / "工作年限" 后面的数字
  const experienceYears = (() => {
    const m = merged.match(/(?:工作年限|工作年限)[：:\s]*(\d+)\s*年/);
    if (m) return m[1] + '年';
    // 回退：全文第一个 X 年
    const m2 = merged.match(/(\d+)\s*年/);
    return m2 ? m2[1] + '年' : '';
  })();

  // 期望职位
  const targetPosition = (() => {
    const m = merged.match(/(?:求职意向|应聘岗位|期望职位|目标岗位)[：:]\s*(.+?)(?:\s{2,}|$)/);
    return m ? m[1].trim() : '';
  })();

  // 技能列表
  const skillKeywords = [
    'JavaScript','TypeScript','React','Vue','Angular','Node.js',
    'Python','Java','Go','C\+\+','C#','PHP','Ruby','Rust',
    'HTML','CSS','Sass','Less',
    'SQL','MySQL','PostgreSQL','MongoDB','Redis',
    'Git','Docker','Kubernetes','AWS','Azure','GCP',
    'Linux','Nginx','Apache',
    'Spring','Django','Flask','FastAPI',
    'TensorFlow','PyTorch','机器学习','深度学习','NLP',
    'Figma','Sketch','Adobe','Photoshop','Illustrator',
    'Axure','墨刀','PRD','需求分析','产品设计',
    '项目管理','敏捷开发','Scrum','JIRA',
  ];
  const skills = skillKeywords.filter(s => merged.includes(s.replace('\\', '')));

  return { name, phone, email, education: degree, experienceYears, targetPosition, skills, rawText: merged };
}

/** 提取 PDF 纯文本（本地 fallback） */
export async function parsePDFLocal(file) {
  const arrayBuffer = await file.arrayBuffer();
  const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
  const pageTexts = [];
  for (let i = 1; i <= pdf.numPages; i++) {
    const page = await pdf.getPage(i);
    const content = await page.getTextContent();
    pageTexts.push(content.items.map(item => item.str).join(' '));
  }
  const fullText = pageTexts.join('\n');
  console.log('[parsePDFLocal] 提取文本长度:', fullText.length);
  return { parsedText: fullText, parsedData: parseResumeText(fullText) };
}

/** 提取 Word 纯文本 */
export async function parseDOCX(file) {
  const arrayBuffer = await file.arrayBuffer();
  const result = await mammoth.extractRawText({ arrayBuffer });
  const fullText = result.value;
  console.log('[parseDOCX] 提取文本长度:', fullText.length);
  return { parsedText: fullText, parsedData: parseResumeText(fullText) };
}
