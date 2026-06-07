export const PHASE_LABELS = {
  self_intro: '自我介绍',
  technical_rag: '技术型',
  technical_project: '项目型',
  behavioral_rag: '非技术型',
  behavioral_story: '情景型',
  completed: '面试结束',
};

export function getQuestionTypeLabel(phase, isFollowUp) {
  if (isFollowUp) return '追问';
  return PHASE_LABELS[phase] || phase || '面试环节';
}

export function buildQuestionTypeEntry(index, { phase = '', isFollowUp = false } = {}) {
  return {
    index,
    phase,
    label: getQuestionTypeLabel(phase, isFollowUp),
  };
}
