import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { catalogueEntryFor } from '../../canvas/MyCoreSync';
import ValueEditor from '../../canvas/ValueEditor';
import { useAuth } from '../../context/AuthContext';
import * as valueApi from '../../util/api/value.api';
import { PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/value.api');

const CATALOGUE = [
  { _id: 'family', template_key: 'family', title: 'Family', description: 'The people closest to you.' },
  { _id: 'health', template_key: 'health', title: 'Health', description: 'Body and mind.' },
];

describe('values link to the catalogue by template_key (I-03.07)', () => {
  test('a renamed value still finds its catalogue description', () => {
    expect(catalogueEntryFor({ title: 'My lovely family', template_key: 'family', custom: false }, CATALOGUE).description)
      .toBe('The people closest to you.');
  });

  test('legacy values without a key fall back to the title; custom values have no entry', () => {
    expect(catalogueEntryFor({ title: 'Health', custom: false }, CATALOGUE)._id).toBe('health');
    expect(catalogueEntryFor({ title: 'Health', custom: true }, CATALOGUE)).toBe('');
    expect(catalogueEntryFor({ title: 'Family', template_key: 'gone', custom: false }, CATALOGUE)).toBe('');
    expect(catalogueEntryFor({ title: 'x', template_key: 'family' }, [{ _id: 'family', title: 'Family' }])._id).toBe('family');
  });

  test('picking from the catalogue sends template_key; "Add your own" does not', () => {
    useAuth.mockReturnValue({ profile: PROFILE });
    valueApi.getValueCatalogueAPICall.mockImplementation((lang, q, ok) => ok(CATALOGUE.map((e) => ({ ...e, category: 'relationships' }))));
    const addValue = vi.fn();
    const { unmount } = render(<ValueEditor setOpen={vi.fn()} addValue={addValue} updateValue={vi.fn()} currentValues={[]}
      setSelectedValue={vi.fn()} />, FEEDBACK);
    userEvent.click(screen.getByRole('button', { name: 'Family' }));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addValue.mock.calls[0][1]).toMatchObject({ title: 'Family', custom: false, template_key: 'family' });
    unmount();

    render(<ValueEditor setOpen={vi.fn()} addValue={addValue} updateValue={vi.fn()} currentValues={[]}
      setSelectedValue={vi.fn()} />, FEEDBACK);
    userEvent.click(screen.getByLabelText('Add your own'));
    userEvent.type(screen.getByLabelText('Value'), 'Kite surfing');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addValue.mock.calls[1][1]).not.toHaveProperty('template_key');
  });
});
