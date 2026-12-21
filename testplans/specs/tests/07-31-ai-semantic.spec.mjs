import { test } from '@playwright/test';
import { expect, persona, api } from '../fx.mjs';

// I-16.12: meaning-based matching in the API (the int8 ONNX model in the API image, flag `ai_semantic` on).
async function catalogueValue(u, key, title) {
  return api('POST', `/users/${u.id}/values`, { token: u.token,
    body: { title, weight: 3, color: '#2e7d32', custom: false, template_key: key } });
}

test('GOAL-031 · Improve with AI finds the library goal by meaning, not only words', async () => {
  const u = await persona({ plan: 'advanced' });
  await api('POST', `/users/${u.id}/consents`, { token: u.token, body: { kind: 'ai_suggestions', granted: true, source: 'settings' } });
  const health = await catalogueValue(u, 'health', 'Health');
  const sharpen = (title) => api('POST', `/users/${u.id}/ai/goal-sharpening`, { token: u.token,
    body: { title, value_id: health._id, lang: 'en' } });
  const beer = await sharpen('Fewer beers');
  expect(beer.kind).toBe('draft');
  expect(beer.output.note).toContain('Drink less alcohol');                 // no shared word with the draft
  const python = await sharpen('Learn Python');
  expect(python.output.note).not.toContain('from our library');              // nothing fits: generic targets
});

test('TOD-035 · Quick add: a crisis paraphrase without the listed words gets support', async () => {
  const u = await persona({ plan: 'free' });
  await catalogueValue(u, 'health', 'Health');
  const out = await api('POST', `/users/${u.id}/ai/quick-add`, { token: u.token,
    body: { text: 'I wish I could disappear forever' } });
  expect(out.kind).toBe('resources');
  expect(out.output.category).toBe('self_harm');
  const fine = await api('POST', `/users/${u.id}/ai/quick-add`, { token: u.token, body: { text: 'Walk every evening at 7' } });
  expect(fine.kind).toBe('draft');
});
