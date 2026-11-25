// Short localized date (date-fns "P": MM/DD/YYYY with the default en-US locale).
// Only ever used to *display* dates; API values are ISO strings (see util/dates.js).
export const DATE_FORMAT = 'P';

export const TIMEZONE = Intl.DateTimeFormat().resolvedOptions().timeZone;
