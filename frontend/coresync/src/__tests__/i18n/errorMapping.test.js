import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import i18n from '../../i18n';
import { fieldErrors, fieldMessage, toUserMessage } from '../../util/api/errorMessages';
import { request } from '../../util/api/client';
import ValueEditor from '../../canvas/ValueEditor';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/value.api');

const RANGE = { code: 'VALIDATION_ERROR', message: 'Invalid request: weight: ...', error: 'Bad Request',
  fields: [{ field: 'weight', rule: 'range', params: { min: 1, max: 5 } }] };

describe('API error → user message (I-01.11)', () => {
  test('a known code uses the catalogue, not the English server message', () => {
    expect(toUserMessage({ code: 'EMAIL_TAKEN', message: 'User with this email already exists, please login instead.' }))
      .toBe('An account with this email already exists. Please log in instead.');
  });

  test('unknown codes fall back to the server message, then to a generic text', () => {
    expect(toUserMessage({ code: 'SOMETHING_NEW', message: 'Server says no.' })).toBe('Server says no.');
    expect(toUserMessage({ code: 'event.too_large', message: 'Too big.' })).toBe('Too big.');   // analytics codes
    expect(toUserMessage({ message: 'No code at all.' })).toBe('No code at all.');
    expect(toUserMessage(null, 'Fallback')).toBe('Fallback');
    expect(toUserMessage({})).toBe('Something went wrong. Please try again.');
  });

  test('validation errors are rendered from templates', () => {
    expect(toUserMessage(RANGE)).toBe('Importance must be between 1 and 5.');
    expect(fieldMessage({ field: 'title', rule: 'max_length', params: { max: 200 } })).toBe('Title must be at most 200 characters.');
    expect(fieldMessage({ field: 'deep.unknown_field', rule: 'weird_rule' })).toBe('unknown_field isn’t valid.');
    // B-071: "at least 1 characters" reads as "required"
    expect(fieldMessage({ field: 'name', rule: 'min_length', params: { min: 1 } })).toBe(fieldMessage({ field: 'name', rule: 'required' }));
    expect(fieldMessage({ field: 'name', rule: 'min_length', params: { min: 1 } })).not.toMatch(/1 characters/);
    expect(fieldErrors(RANGE)).toEqual({ weight: 'Importance must be between 1 and 5.' });
    expect(fieldErrors({ code: 'EMAIL_TAKEN' })).toEqual({});
  });

  test('"Importance must be between 1 and 5" comes from the template in other locales too', async () => {
    i18n.addResourceBundle('ru', 'errors', {
      validation: { range: '{{field}}: значение от {{min}} до {{max}}.' }, field: { weight: 'Важность' },
    }, true, true);
    await act(async () => { await i18n.changeLanguage('ru'); });
    expect(toUserMessage(RANGE)).toBe('Важность: значение от 1 до 5.');
    i18n.removeResourceBundle('ru', 'errors');
  });

  test('the API client puts the translated message, code and field errors on ApiError', async () => {
    fetch.mockResolvedValue({ ok: false, status: 400, headers: { get: () => null }, json: () => Promise.resolve(RANGE) });
    await expect(request('POST', '/x')).rejects.toMatchObject({
      status: 400, code: 'VALIDATION_ERROR', message: 'Importance must be between 1 and 5.',
      fields: { weight: 'Importance must be between 1 and 5.' },
    });
  });
});

test('server field errors show next to the input in the value editor (I-01.11)', async () => {
  useAuth.mockReturnValue({ profile: PROFILE });
  const addValue = vi.fn((u, data, t, ok, err) => err({ message: 'Importance must be between 1 and 5.', code: 'VALIDATION_ERROR',
    fields: { weight: 'Importance must be between 1 and 5.' } }));
  render(<ValueEditor setOpen={vi.fn()} addValue={addValue} updateValue={vi.fn()} currentValues={[]} setSelectedValue={vi.fn()} />, FEEDBACK);
  userEvent.click(screen.getByLabelText('Add your own'));
  userEvent.type(screen.getByLabelText('Value'), 'Curiosity');
  userEvent.click(screen.getByRole('button', { name: 'Save' }));
  const range = document.getElementById('value-weight');
  expect(range).toHaveAttribute('aria-invalid', 'true');
  expect(range).toHaveAccessibleDescription(expect.stringContaining('Importance must be between 1 and 5.'));
  expect(screen.getByRole('alert')).toHaveTextContent('Importance must be between 1 and 5.');
});
