import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { execSync } from 'node:child_process';
import { fireEvent, render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import Button from '../../components/common/Button';

const SRC = resolve(__dirname, '../..');

describe('buttons (DS-10)', () => {
  test('loading: spinner, aria-busy, aria-disabled (keeps focus), clicks swallowed', () => {
    const onClick = vi.fn();
    render(<Button variant="primary" loading onClick={onClick}>Save</Button>);
    const button = screen.getByRole('button', { name: 'Save' });
    expect(button).toHaveAttribute('aria-busy', 'true');
    expect(button).toHaveAttribute('aria-disabled', 'true');
    expect(button).not.toBeDisabled();
    expect(button.querySelector('.spinner-border')).toHaveAttribute('aria-hidden', 'true');
    button.focus();
    fireEvent.click(button);
    expect(onClick).not.toHaveBeenCalled();
    expect(button).toHaveFocus();
  });

  test('variants map to the design-system classes; idle buttons act normally', () => {
    const onClick = vi.fn();
    render(<><Button variant="ghost" onClick={onClick}>Cancel</Button><Button variant="ghost-danger" size="sm">Delete</Button></>);
    expect(screen.getByRole('button', { name: 'Cancel' })).toHaveClass('btn', 'btn-ghost');
    expect(screen.getByRole('button', { name: 'Delete' })).toHaveClass('btn-ghost-danger', 'btn-sm');
    expect(screen.getByRole('button', { name: 'Cancel' })).not.toHaveAttribute('aria-busy');
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  test('no outline or filled-grey button variants left in src', () => {
    const hits = execSync(`grep -rnE "btn-outline-|variant=[\\"'{]+outline-|['\\"]outline-(primary|secondary|danger)['\\"]" ${SRC} --include=*.js --exclude-dir=__tests__ || true`).toString();
    expect(hits).toBe('');
  });

  test('every variant has its token rule; focus ring on every button; heights 32 / 40 / 48', () => {
    const css = readFileSync(resolve(SRC, 'styles/vendor.css'), 'utf8');
    for (const v of ['primary', 'secondary', 'ghost', 'danger', 'ghost-danger', 'link']) expect(css).toMatch(new RegExp(`\\.btn-${v}[ ,{]`));
    expect(css).toMatch(/\.btn {[^}]*min-height: 2\.5rem/);
    expect(css).toMatch(/\.btn-sm {[^}]*min-height: 2rem/);
    expect(css).toMatch(/\.btn-lg {[^}]*min-height: 3rem/);
    expect(readFileSync(resolve(SRC, 'styles/base.css'), 'utf8')).toMatch(/\.btn:focus-visible,[\s\S]*?box-shadow: var\(--cs-focus-ring\)/);
  });
});
