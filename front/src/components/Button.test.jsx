import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { Button } from '../components/Button';

describe('Button 组件', () => {
  it('应该正确渲染按钮文本', () => {
    render(<Button>点击我</Button>);
    expect(screen.getByRole('button', { name: '点击我' })).toBeInTheDocument();
  });

  it('点击按钮时应该调用 onClick', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>点击我</Button>);

    fireEvent.click(screen.getByRole('button'));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('应该渲染为一个 button 元素', () => {
    const { container } = render(<Button>主按钮</Button>);
    expect(container.querySelector('button')).toBeInTheDocument();
  });

  it('可以渲染多个子元素', () => {
    render(
      <Button>
        <span>图标</span>
        <span>文本</span>
      </Button>
    );
    expect(screen.getByText('图标')).toBeInTheDocument();
    expect(screen.getByText('文本')).toBeInTheDocument();
  });

  it('可以传入额外的 className', () => {
    const { container } = render(<Button className="custom-class">自定义</Button>);
    expect(container.querySelector('button').className).toContain('custom-class');
  });

  it('禁用状态应该阻止点击', () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick} disabled>禁用按钮</Button>);

    const button = screen.getByRole('button');
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(handleClick).not.toHaveBeenCalled();
  });

  it('可以传入 type 属性', () => {
    const { container } = render(<Button type="submit">提交</Button>);
    expect(container.querySelector('button').type).toBe('submit');
  });
});
