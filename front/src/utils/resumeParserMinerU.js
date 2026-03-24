/**
 * MinerU 官方 API 简历解析
 * https://mineru.net/apiManage/docs
 * 使用 Agent 轻量解析 API（免登录，IP 限频）
 */
const BASE_URL = 'https://mineru.net/api/v1/agent';
const API_TOKEN = 'eyJ0eXBlIjoiSldUIiwiYWxnIjoiSFM1MTIifQ.eyJqdGkiOiI4NDkwMDY3NSIsInJvbCI6IlJPTEVfUkVHSVNURVIiLCJpc3MiOiJPcGVuWExhYiIsImlhdCI6MTc3NDMyMjA1NywiY2xpZW50SWQiOiJsa3pkeDU3bnZ5MjJqa3BxOXgydyIsInBob25lIjoiMTU1MTE2OTM4NjciLCJvcGVuSWQiOm51bGwsInV1aWQiOiJkZjdjOTM4Ni1kNmQzLTQ0ODEtYmU1MC0zNDQ0ZTE4YzdjZTAiLCJlbWFpbCI6IiIsImV4cCI6MTc4MjA5ODA1N30.50VBPFotbyuQ5IMkJV35m1YATng4wXA-EBs2yaG4szKo3OPnh-ajP1kfR_LLg8uOgJd7f0fg37zL7w8vGjwIeA';

/**
 * 轮询任务状态，直到完成或失败
 */
async function pollTask(taskId, timeout = 120000, interval = 3000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const res = await fetch(`${BASE_URL}/parse/${taskId}`, {
      headers: { Authorization: `Bearer ${API_TOKEN}` },
    });
    const json = await res.json();
    const state = json.data?.state;
    const elapsed = Math.round((Date.now() - start) / 1000);

    if (state === 'done') {
      console.log(`[MinerU] 解析完成，耗时 ${elapsed}s`);
      return json.data;
    }
    if (state === 'failed') {
      throw new Error(`MinerU 解析失败: ${json.data?.err_msg} (${json.data?.err_code})`);
    }
    console.log(`[MinerU] ${elapsed}s - ${stateLabels[state] || state}...`);
    await sleep(interval);
  }
  throw new Error('MinerU 解析超时');
}

const stateLabels = {
  'waiting-file': '等待上传',
  uploading: '文件上传中',
  pending: '排队中',
  running: '解析中',
};

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

/**
 * 解析 PDF 简历（MinerU 官方 API）
 * @param {File} file
 * @returns {Promise<{parsedText: string, parsedData: object}>}
 */
export async function parsePDFWithMinerU(file) {
  console.log('[MinerU] 开始解析:', file.name, `${(file.size / 1024).toFixed(1)} KB`);

  // 步骤1：获取签名上传 URL
  const resp1 = await fetch(`${BASE_URL}/parse/file`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${API_TOKEN}`,
    },
    body: JSON.stringify({
      file_name: file.name,
      language: 'ch',
    }),
  });
  const info = await resp1.json();
  if (info.code !== 0) {
    throw new Error(`获取上传链接失败: ${info.msg}`);
  }

  const { task_id, file_url } = info.data;
  console.log('[MinerU] task_id:', task_id);

  // 步骤2：PUT 上传文件
  console.log('[MinerU] 上传文件中...');
  const putRes = await fetch(file_url, {
    method: 'PUT',
    body: file,
  });
  if (putRes.status !== 200 && putRes.status !== 201) {
    throw new Error(`文件上传失败: HTTP ${putRes.status}`);
  }
  console.log('[MinerU] 文件上传成功');

  // 步骤3：轮询等待解析完成
  const result = await pollTask(task_id);

  // 步骤4：下载 Markdown 结果
  console.log('[MinerU] 下载解析结果...');
  const mdRes = await fetch(result.markdown_url);
  const markdown = await mdRes.text();
  console.log(`[MinerU] Markdown 长度: ${markdown.length}`);

  // 打印完整的解析结果（用户要的就是这个）
  console.group('[MinerU] ========== 简历解析结果 ==========');
  console.log(markdown);
  console.groupEnd();

  // 传给后端备用（如果后端开了的话）
  try {
    const backendResp = await fetch('http://127.0.0.1:8000/resume/upload', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ markdown, task_id, fileName: file.name }),
    });
    if (backendResp.ok) {
      console.log('[MinerU] 已推送到后端');
    }
  } catch {
    // 后端没开无所谓
  }

  return {
    parsedText: markdown,
    parsedData: { task_id, markdown_url: result.markdown_url, rawMarkdown: markdown },
  };
}
