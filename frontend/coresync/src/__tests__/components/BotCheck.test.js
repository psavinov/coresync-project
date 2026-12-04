import React from 'react';
import { act, render, screen } from '@testing-library/react';

// setupTests mocks BotCheck for the form tests; here we test the real component.
const { default: BotCheck, Honeypot } = await vi.importActual('../../components/common/BotCheck');

describe('BotCheck (I-13.08)', () => {
  test('renders the self-hosted widget pointing at our challenge endpoint', () => {
    const { container } = render(<BotCheck onChange={() => {}} />);
    const widget = container.querySelector('altcha-widget');
    expect(widget).not.toBeNull();
    expect(widget.getAttribute('challengeurl')).toBe('http://api.test/api/v1/auth/challenge');
  });

  test('reports the payload only when verified', () => {
    const onChange = vi.fn();
    const { container } = render(<BotCheck onChange={onChange} />);
    const widget = container.querySelector('altcha-widget');
    act(() => { widget.dispatchEvent(new CustomEvent('statechange', { detail: { state: 'verifying' } })); });
    expect(onChange).toHaveBeenLastCalledWith('');
    act(() => { widget.dispatchEvent(new CustomEvent('statechange', { detail: { state: 'verified', payload: 'p1' } })); });
    expect(onChange).toHaveBeenLastCalledWith('p1');
    act(() => { widget.dispatchEvent(new CustomEvent('statechange', { detail: { state: 'expired' } })); });
    expect(onChange).toHaveBeenLastCalledWith('');
  });

  test('honeypot is hidden from people and assistive tech', () => {
    const { container } = render(<Honeypot value="" onChange={() => {}} />);
    expect(container.firstChild).toHaveAttribute('aria-hidden', 'true');
    expect(screen.getByLabelText('Website')).toHaveAttribute('tabindex', '-1');
  });
});
