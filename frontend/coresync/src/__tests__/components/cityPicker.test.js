import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import CityPicker from '../../components/profile/CityPicker';
import CitySetting from '../../components/profile/CitySetting';
import { getPlaceAPICall, searchPlacesAPICall } from '../../util/api/places.api';
import { getProfileAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import { useAuth } from '../../context/AuthContext';
import { securityHeaders } from '../../security/headers';

vi.mock('../../util/api/places.api', () => ({ searchPlacesAPICall: vi.fn(), getPlaceAPICall: vi.fn() }));
vi.mock('../../util/api/profile.api', () => ({ getProfileAPICall: vi.fn(), updateProfileFieldsAPICall: vi.fn() }));
vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const MADRID = { id: '3117735', name: 'Madrid', country: 'ES' };
const MADRIDEJOS = { id: '9999001', name: 'Madridejos', country: 'ES' };

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  searchPlacesAPICall.mockResolvedValue({ items: [MADRID, MADRIDEJOS] });
  getPlaceAPICall.mockResolvedValue(MADRID);
});
afterEach(() => vi.useRealTimers());

async function typeAndWait(text) {
  userEvent.type(screen.getByRole('combobox'), text);
  await act(async () => { vi.advanceTimersByTime(300); });
  return screen.findByRole('listbox');
}

describe('city picker (I-05.19)', () => {
  test('searches /places after a pause and picks with the keyboard', async () => {
    const onChange = vi.fn();
    render(<CityPicker token="t" value={null} onChange={onChange} />);
    const box = screen.getByRole('combobox', { name: 'City' });
    expect(box).toHaveAttribute('aria-expanded', 'false');
    await typeAndWait('Madr');
    expect(searchPlacesAPICall).toHaveBeenLastCalledWith('t', 'Madr', { lang: 'en' });
    expect(box).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['Madrid, ES', 'Madridejos, ES']);
    expect(screen.getByText('City data: GeoNames (CC BY 4.0)')).toBeInTheDocument();
    userEvent.keyboard('{ArrowDown}');
    expect(box.getAttribute('aria-activedescendant')).toMatch(/-1$/);
    userEvent.keyboard('{Enter}');
    expect(onChange).toHaveBeenCalledWith('9999001');
  });

  test('one character does not search; no match says so', async () => {
    render(<CityPicker token="t" value={null} onChange={vi.fn()} />);
    userEvent.type(screen.getByRole('combobox'), 'M');
    await act(async () => { vi.advanceTimersByTime(300); });
    expect(searchPlacesAPICall).not.toHaveBeenCalled();
    searchPlacesAPICall.mockResolvedValue({ items: [] });
    await typeAndWait('x');
    expect(screen.getByText('No matching city')).toBeInTheDocument();
  });

  test('shows the stored city and can remove it', async () => {
    const onChange = vi.fn();
    render(<CityPicker token="t" value="3117735" onChange={onChange} />);
    expect(await screen.findByText('Your city: Madrid, ES')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Remove' }));
    expect(onChange).toHaveBeenCalledWith(null);
  });

  test('CitySetting saves the city to the profile', async () => {
    useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
    getProfileAPICall.mockResolvedValue({ city_id: null });
    updateProfileFieldsAPICall.mockResolvedValue({ city_id: '3117735' });
    render(<CitySetting />);
    await typeAndWait('Madr');
    userEvent.click(screen.getByRole('option', { name: 'Madrid, ES' }));
    await waitFor(() => expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { city_id: '3117735' }));
    expect(await screen.findByText('City saved.')).toBeInTheDocument();
  });
});

function sourceFiles(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return name === '__tests__' ? [] : sourceFiles(path);
    return /\.(js|jsx)$/.test(name) ? [path] : [];
  });
}

test('no navigator.geolocation calls remain and the browser is told so', () => {
  const offenders = sourceFiles(join(__dirname, '..', '..')).filter((file) => /navigator\.geolocation|nominatim/i.test(readFileSync(file, 'utf8')));
  expect(offenders).toEqual([]);
  const headers = securityHeaders({});
  expect(headers['Permissions-Policy']).toMatch(/geolocation=\(\)/);
  expect(headers['Content-Security-Policy']).not.toMatch(/nominatim/);
});
