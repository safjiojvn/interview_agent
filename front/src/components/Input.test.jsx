import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { Input, TextArea } from '../components/Input';

describe('Input 组件', () => {
  it('应该正确渲染输入框', () => {
    render(<Input placeholder="请输入" />);
    expect(screen.getByPlaceholderText('请输入')).toBeInTheDocument();
  });

  it('有 label 时应该渲染 label', () => {
    render(<Input label="用户名" />);
    expect(screen.getByText('用户名')).toBeInTheDocument();
  });

  it('输入时应该触发 onChange', () => {
    const handleChange = vi.fn();
    render(<Input onChange={handleChange} />);

    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'test' } });
    expect(handleChange).toHaveBeenCalled();
  });

  it('有错误时应该显示错误信息', () => {
    render(<Input error="这是必填项" />);
    expect(screen.getByText('这是必填项')).toBeInTheDocument();
  });

  it('可以传入自定义 className', () => {
    const { container } = render(<Input className="custom-input" />);
    const wrap = container.querySelector('[class*="wrap"]');
    expect(wrap).toBeInTheDocument();
    expect(wrap.className).toContain('custom-input');
  });

  it('可以传入 type 属性', () => {
    const { container } = render(<Input type="email" />);
    expect(container.querySelector('input').type).toBe('email');
  });

  it('可以传入 id 属性', () => {
    const { container } = render(<Input id="username" />);
    expect(container.querySelector('input').id).toBe('username');
  });
});

describe('TextArea 组件', () => {
  it('应该正确渲染文本域', () => {
    render(<TextArea placeholder="请输入" />);
    expect(screen.getByPlaceholderText('请输入')).toBeInTheDocument();
  });

  it('有 label 时应该渲染 label', () => {
    render(<TextArea label="简介" />);
    expect(screen.getByText('简介')).toBeInTheDocument();
  });

  it('输入时应该触发 onChange', () => {
    const handleChange = vi.fn();
    render(<TextArea onChange={handleChange} />);

    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'test' } });
    expect(handleChange).toHaveBeenCalled();
  });

  it('有错误时应该显示错误信息', () => {
    render(<TextArea error="内容不能为空" />);
    expect(screen.getByText('内容不能为空')).toBeInTheDocument();
  });
});
