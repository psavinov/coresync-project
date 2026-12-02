import { startOfWeek } from 'date-fns';
import { formatIsoDay } from '../util/dates';

/** localStorage key: one review per user per week (Monday–Sunday), so leaving and coming back resumes it. */
export function reviewKey(userId, today = new Date()) {
  return `coresync.review.${userId}.${formatIsoDay(startOfWeek(today, { weekStartsOn: 1 }))}`;
}

/** The saved progress of this week's review, or null. */
export function loadReview(key) {
  try { return JSON.parse(localStorage.getItem(key)) || null; } catch { return null; }
}

/** Today's entry point (I-02.22): on Sundays, until this week's review is finished. */
export function shouldPromptReview(userId, today = new Date()) {
  return !!userId && today.getDay() === 0 && !loadReview(reviewKey(userId, today))?.finished;
}
