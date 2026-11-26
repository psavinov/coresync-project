import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Modal from 'react-bootstrap/Modal';
import EditorSurface, { openEditorSurfaces } from '../../components/common/EditorSurface';
import FieldHelp from '../../components/common/FieldHelp';
import ActionsDisplay from '../../canvas/ActionsDisplay';
import { useAuth } from '../../context/AuthContext';
import { ACTION, GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

const surfaces = () => document.querySelectorAll('[data-editor-surface]');

function Editor({ onClose }) {
  return (
    <EditorSurface className="value-modal" onClose={onClose} labelledBy="t">
      <Modal.Header><Modal.Title as="h2" id="t">Edit</Modal.Title></Modal.Header>
      <Modal.Body><input aria-label="Name" /></Modal.Body>
      <Modal.Footer><button type="button">Save</button></Modal.Footer>
    </EditorSurface>
  );
}

describe('EditorSurface (I-04.11)', () => {
  test('a modal dialog rendered into <body>, focused, counted while open', () => {
    const { container, unmount } = render(<div><Editor onClose={vi.fn()} /></div>);
    const dialog = screen.getByRole('dialog', { name: 'Edit' });
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(container.contains(dialog)).toBe(false); // portal: no ancestor transform can clip it
    expect(dialog).toHaveFocus();
    expect(dialog).toHaveClass('value-modal', 'modal-content');
    expect(openEditorSurfaces()).toBe(1);
    unmount();
    expect(openEditorSurfaces()).toBe(0);
  });

  test('Escape and the backdrop close it; Tab stays inside', () => {
    const onClose = vi.fn();
    render(<Editor onClose={onClose} />);
    userEvent.tab();
    expect(screen.getByLabelText('Name')).toHaveFocus();
    userEvent.tab();
    expect(screen.getByRole('button', { name: 'Save' })).toHaveFocus();
    userEvent.tab();
    expect(screen.getByLabelText('Name')).toHaveFocus();
    userEvent.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalledTimes(1);
    userEvent.click(document.querySelector('[data-editor-surface]').previousSibling);
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  test('drawer from 992 px, sheet below; the footer never scrolls away and buttons are 44 px', () => {
    const css = readFileSync(resolve(__dirname, '../../components/common/EditorSurface.module.css'), 'utf8');
    const desktop = css.slice(css.indexOf('@media (min-width: 992px)'));
    expect(css).toMatch(/\.surface \{[^}]*position: absolute;[^}]*inset: 0;/); // full-screen sheet by default
    expect(desktop).toMatch(/\.surface \{[^}]*left: auto;[^}]*width: min\(100vw, 32rem\)/);
    expect(css).toMatch(/\.surface :global\(\.modal-body\) \{[^}]*overflow-y: auto/);
    expect(css).toMatch(/\.surface :global\(\.modal-footer\) \{[^}]*flex: none/);
    expect(css).toMatch(/\.surface :global\(\.modal-footer \.btn\) \{[^}]*min-height: 44px/);
  });
});

describe('FieldHelp (I-04.11)', () => {
  test('collapsed by default, still describes the field, expands on demand', () => {
    render(<><input aria-label="Weight" aria-describedby="weight-help" /><FieldHelp id="weight-help">1 to 5.</FieldHelp></>);
    const help = document.getElementById('weight-help');
    expect(help).not.toBeVisible();
    expect(screen.getByLabelText('Weight')).toHaveAccessibleDescription('1 to 5.');
    const toggle = screen.getByRole('button', { name: 'More about this field' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(toggle).toHaveAttribute('aria-controls', 'weight-help');
    userEvent.click(toggle);
    expect(help).toBeVisible();
    expect(screen.getByRole('button', { name: 'Hide help' })).toHaveAttribute('aria-expanded', 'true');
  });
});

describe('only one editor surface at a time (I-04.11)', () => {
  test('the action editor replaces the actions list instead of stacking on it', async () => {
    const props = { goal: GOAL, value: VALUE, actions: [ACTION], setOpen: vi.fn(), type: 'min',
      deleteAction: vi.fn(), updateAction: vi.fn(), addAction: vi.fn() };
    render(<ActionsDisplay {...props} />, FEEDBACK);
    expect(surfaces()).toHaveLength(1);
    userEvent.click(document.querySelector('.cs-icon-edit').closest('button'));
    expect(surfaces()).toHaveLength(1);
    expect(screen.getByRole('dialog', { name: ACTION.summary })).toBeInTheDocument();
    expect(screen.queryByRole('dialog', { name: 'Actions' })).toBeNull();
    userEvent.keyboard('{Escape}');
    await waitFor(() => expect(screen.getByRole('dialog', { name: 'Actions' })).toBeInTheDocument());
    expect(surfaces()).toHaveLength(1);
  });
});
