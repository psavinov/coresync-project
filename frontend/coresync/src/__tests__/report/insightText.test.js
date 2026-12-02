import { act } from '@testing-library/react';
import i18n from '../../i18n';
import { insightText } from '../../report/insightText';

const switchTo = (lang) => act(async () => { await i18n.changeLanguage(lang); await i18n.loadNamespaces('report'); });
const ins = (code, params = {}, entityIds = []) => ({ code, params, entity_ids: entityIds });
const textIn = (lang, insight) => insightText(i18n.getFixedT(lang, 'report'), insight);

afterAll(() => switchTo('en'));

describe('insight texts per locale (I-02.14)', () => {
  test.each([
    ['en', ins('GOALS_OVERDUE', { count: 1 }), '1 goal is past its deadline.'],
    ['en', ins('GOALS_OVERDUE', { count: 3 }), '3 goals are past their deadline.'],
    ['en', ins('GOALS_DUE_SOON', { count: 2, days: 14 }), '2 goals are due in the next 14 days.'],
    ['en', ins('WINS', { count: 1, days: 30 }), 'You achieved 1 goal in the last 30 days. Well done!'],
    ['en', ins('FOCUS', { reasons: ['too_many_ongoing_goals'] }), 'Your priorities could use a closer look.'],
    ['ru', ins('GOALS_OVERDUE', { count: 1 }), 'У 1 цели истёк срок.'],
    ['ru', ins('GOALS_OVERDUE', { count: 3 }), 'У 3 целей истёк срок.'],
    ['ru', ins('GOALS_STALE', { count: 5, days: 30 }), 'По 5 целям не было отметок 30 дн.'],
    ['es', ins('GOALS_NO_ACTIONS', { count: 1 }), '1 meta no tiene acciones planificadas.'],
    ['es', ins('VALUES_WITHOUT_GOALS', { count: 2 }), '2 valores aún no tienen metas.'],
  ])('%s: %j', async (lang, insight, expected) => {
    await switchTo(lang);
    expect(textIn(lang, insight)).toBe(expected);
  });

  test('count falls back to the number of entities; unknown codes show the code', async () => {
    await switchTo('en');
    expect(textIn('en', ins('GOALS_NO_ACTIONS', {}, ['g1', 'g2']))).toBe('2 goals have no actions planned.');
    expect(textIn('en', ins('NEW_CODE'))).toBe('NEW_CODE');
  });
});
