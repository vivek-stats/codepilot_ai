import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { Badge } from '../components/Badge';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { LanguageSelector } from '../components/LanguageSelector';

describe('UI Primitives (OpenWeb Beige Aesthetic)', () => {
  describe('Badge', () => {
    it('renders with children and default variant', () => {
      render(<Badge>Easy</Badge>);
      const badge = screen.getByText('Easy');
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveClass('uppercase');
    });

    it('applies variant classes accurately', () => {
      const { rerender } = render(<Badge variant="success">Passed</Badge>);
      expect(screen.getByText('Passed')).toHaveClass('text-[#2E6B47]');

      rerender(<Badge variant="error">Failed</Badge>);
      expect(screen.getByText('Failed')).toHaveClass('text-[#A6342E]');
    });
  });

  describe('Button', () => {
    it('renders text and handles click events', () => {
      const handleClick = vi.fn();
      render(<Button onClick={handleClick}>Generate Code</Button>);
      const btn = screen.getByRole('button', { name: /Generate Code/i });
      fireEvent.click(btn);
      expect(handleClick).toHaveBeenCalledTimes(1);
    });

    it('shows loading spinner and disables button when loading=true', () => {
      const handleClick = vi.fn();
      render(<Button loading onClick={handleClick}>Submit</Button>);
      const btn = screen.getByRole('button');
      expect(btn).toBeDisabled();
      expect(screen.getByText('Processing...')).toBeInTheDocument();
      fireEvent.click(btn);
      expect(handleClick).not.toHaveBeenCalled();
    });
  });

  describe('Card', () => {
    it('renders content inside minimalist beige container', () => {
      render(<Card><span>Card Content</span></Card>);
      expect(screen.getByText('Card Content')).toBeInTheDocument();
    });

    it('handles optional click event', () => {
      const handleClick = vi.fn();
      render(<Card onClick={handleClick}>Interactive Card</Card>);
      fireEvent.click(screen.getByText('Interactive Card'));
      expect(handleClick).toHaveBeenCalledTimes(1);
    });
  });

  describe('LanguageSelector', () => {
    it('renders all four supported languages and handles selection', () => {
      const handleChange = vi.fn();
      render(<LanguageSelector value="python" onChange={handleChange} />);

      expect(screen.getByText('Python')).toBeInTheDocument();
      expect(screen.getByText('Java')).toBeInTheDocument();
      expect(screen.getByText('C++')).toBeInTheDocument();
      expect(screen.getByText('TypeScript')).toBeInTheDocument();

      fireEvent.click(screen.getByText('C++'));
      expect(handleChange).toHaveBeenCalledWith('cpp');
    });

    it('renders empirical compatibility status dots', () => {
      const compatMap = {
        python: { verified: true, status: 'supported' },
        java: { verified: false, status: 'unsupported' },
        cpp: { verified: true, status: 'supported' },
        typescript: { verified: true, status: 'supported' },
      };
      render(<LanguageSelector value="python" onChange={() => {}} compatibilityMap={compatMap} />);
      const javaButton = screen.getByText('Java').closest('button');
      expect(javaButton).toBeInTheDocument();
    });
  });
});
