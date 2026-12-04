import { getPlaceAPICall, searchPlacesAPICall } from '../../util/api/places.api';
import { request } from '../../util/api/client';

vi.mock('../../util/api/client', () => ({ request: vi.fn(() => Promise.resolve({ items: [] })) }));

test('places API builds the query (I-05.15)', async () => {
  await searchPlacesAPICall('tok', 'Мад', { country: 'ES', lang: 'ru' });
  expect(request).toHaveBeenCalledWith('GET', `/places?q=${encodeURIComponent('Мад')}&country=ES&lang=ru`, { token: 'tok' });
  await getPlaceAPICall('tok', '3117735', 'es');
  expect(request).toHaveBeenLastCalledWith('GET', '/places/3117735?lang=es', { token: 'tok' });
  await getPlaceAPICall('tok', '3117735');
  expect(request).toHaveBeenLastCalledWith('GET', '/places/3117735', { token: 'tok' });
});
