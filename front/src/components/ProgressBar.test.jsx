import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ProgressBar } from '../components/ProgressBar';

const defaultSteps = [
  { label: '解析简历', sub: '提取关键信息' },
  { label: '创建会话', sub: 'AI 准备问题' },
  { label: '生成报告', sub: '综合能力分析' },
];

describe('ProgressBar 组件', () => {
  it('应该渲染所有步骤', () => {
    render(<ProgressBar steps={defaultSteps} current={0} />);

    expect(screen.getByText('解析简历')).toBeInTheDocument();
    expect(screen.getByText('创建会话')).toBeInTheDocument();
    expect(screen.getByText('生成报告')).toBeInTheDocument();
  });

  it('应该显示当前步骤编号 (1/3)', () => {
    render(<ProgressBar steps={defaultSteps} current={1} />);

    expect(screen.getByText(/2\/3/)).toBeInTheDocument();
  });

  it('应该显示当前步骤百分比', () => {
    render(<ProgressBar steps={defaultSteps} current={1} />);

    // 1/3 = 33.33%，四舍五入为 33%
    expect(screen.getByText(/33%/)).toBeInTheDocument();
  });

  it('完成后应该显示完成状态', () => {
    render(<ProgressBar steps={defaultSteps} current={2} done />);

    // 使用精确匹配检查 "完成" 文本
    expect(screen.getByText((content, element) => {
      return element.tagName === 'SPAN' && content === '完成';
    })).toBeInTheDocument();
  });

  it('第一步应该有步骤编号 1', () => {
    render(<ProgressBar steps={defaultSteps} current={0} />);

    expect(screen.getByText('1')).toBeInTheDocument();
  });

  it('应该显示子步骤说明', () => {
    render(<ProgressBar steps={defaultSteps} current={0} />);

    expect(screen.getByText('提取关键信息')).toBeInTheDocument();
  });

  it('应该渲染进度条轨道', () => {
    const { container } = render(<ProgressBar steps={defaultSteps} current={0} />);

    // 使用属性选择器查找包含 track 的 class
    const track = container.querySelector('[class*="track"]');
    expect(track).toBeInTheDocument();
  });
});
