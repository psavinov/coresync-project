import { render, screen } from '@testing-library/react';
import { getPlansAPICall } from '../../util/api/billing.api';
import { loadSalesOpen, resetSalesOpen, useSalesOpen } from '../../billing/useSalesOpen';

vi.mock('../../util/api/billing.api', () => ({ getPlansAPICall: vi.fn() }));

function Probe() {
  return <span data-testid="open">{String(useSalesOpen())}</span>;
}

beforeEach(() => { resetSalesOpen(); getPlansAPICall.mockReset(); });

describe('useSalesOpen (beta flag BILLING_ENABLED)', () => {
  test('true only when the API says the plans can be bought; asked once per page load', async () => {
    getPlansAPICall.mockResolvedValue({ enabled: true, available: true });
    render(<Probe />);
    expect(screen.getByTestId('open')).toHaveTextContent('false');           // unknown: hidden, never flashes
    expect(await screen.findByText('true')).toBeInTheDocument();
    await loadSalesOpen();
    expect(getPlansAPICall).toHaveBeenCalledTimes(1);
  });

  test.each([
    [{ enabled: false, available: false }],
    [{ enabled: true, available: false }],
  ])('closed for %o', async (body) => {
    getPlansAPICall.mockResolvedValue(body);
    expect(await loadSalesOpen()).toBe(false);
  });

  test('an error counts as closed and is asked again next time', async () => {
    getPlansAPICall.mockRejectedValueOnce(new Error('down')).mockResolvedValue({ available: true });
    expect(await loadSalesOpen()).toBe(false);
    expect(await loadSalesOpen()).toBe(true);
  });
});
