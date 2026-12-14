import { readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fireEvent, render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import Notice from '../../components/common/Notice';
import EmptyState from '../../components/common/EmptyState';

const SRC = resolve(__dirname, '../..');
const sources = (dir = SRC) => readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
  if (e.isDirectory()) return e.name === '__tests__' ? [] : sources(join(dir, e.name));
  return e.name.endsWith('.js') ? [join(dir, e.name)] : [];
});
const grep = (re, skip = () => false) => sources().filter((f) => !skip(f))
  .flatMap((f) => readFileSync(f, 'utf8').split('\n').map((line, i) => [f, i + 1, line]))
  .filter(([, , line]) => re.test(line)).map(([f, n]) => `${f.slice(SRC.length + 1)}:${n}`);

describe('feedback components (DS-13)', () => {
  test('Notice: tinted variant class, icon, status vs alert role, actions and dismiss', () => {
    const onDismiss = vi.fn();
    const { container, rerender } = render(<Notice variant="warning" actions={<a href="/x">Fix</a>} onDismiss={onDismiss}>Check your email</Notice>);
    const box = screen.getByRole('status');
    expect(box).toHaveClass('alert', 'alert-warning', 'cs-notice');
    expect(box).toHaveTextContent('Check your email');
    expect(container.querySelector('.cs-notice-icon')).toHaveAttribute('aria-hidden', 'true');
    fireEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(onDismiss).toHaveBeenCalledTimes(1);
    rerender(<Notice variant="danger">Failed</Notice>);
    expect(screen.getByRole('alert')).toHaveClass('alert-danger');
    rerender(<Notice variant="neutral" banner>Offline</Notice>);
    expect(screen.getByRole('status')).toHaveClass('alert-secondary', 'cs-notice-banner', 'd-print-none');
  });

  test('EmptyState: decorative illustration, sentence, one action; compact drops the illustration', () => {
    const { container, rerender } = render(<EmptyState illustration="values" action={<button type="button">Add a value</button>}>No values yet</EmptyState>);
    expect(container.querySelector('svg[data-illustration="values"]')).toHaveAttribute('aria-hidden', 'true');
    expect(screen.getByText('No values yet')).toBeInTheDocument();
    expect(screen.getAllByRole('button')).toHaveLength(1);
    rerender(<EmptyState illustration="values" compact>Nothing</EmptyState>);
    expect(container.querySelector('svg')).toBeNull();
  });

  test('no hand-made alert markup left: banners and notices use <Notice> (react-bootstrap <Alert> is restyled)', () => {
    expect(grep(/className=["'{`]+alert alert-/, (f) => f.endsWith('Notice.js'))).toEqual([]);
  });

  test('empty lists render <EmptyState>, not a bare paragraph', () => {
    // AdminKpis is a staff table, not a user list: exception (DS-13).
    expect(grep(/<p[^>]*>\{t\('[a-z_.]*empty[a-z_]*'\)\}<\/p>/, (f) => f.includes('AdminKpis'))).toEqual([]);
  });
});
