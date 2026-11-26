import FeedbackProvider from '../components/feedback/FeedbackProvider';

/**
 * `render(ui, FEEDBACK)`: components that call useToast()/useConfirm() need the provider (I-04.04).
 * Kept out of test-utils/index.js, which some vi.mock factories require() synchronously.
 */
export const FEEDBACK = { wrapper: FeedbackProvider };
