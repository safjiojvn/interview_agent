import { describe, expect, it } from 'vitest';
import { buildQuestionTypeEntry, getQuestionTypeLabel } from './interviewProgress';

describe('interview progress labels', () => {
  it('uses the response phase label when practice mode advances to a pending next question', () => {
    const entry = buildQuestionTypeEntry(2, {
      phase: 'technical_project',
      isFollowUp: false,
    });

    expect(entry).toEqual({
      index: 2,
      phase: 'technical_project',
      label: '项目型',
    });
  });

  it('keeps follow-up questions labeled as 追问', () => {
    expect(getQuestionTypeLabel('technical_project', true)).toBe('追问');
  });
});
