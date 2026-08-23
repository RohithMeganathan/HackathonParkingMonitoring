import { formatDistanceToNow } from 'date-fns';

/** Indian Standard Time — used for every user-visible timestamp in the app. */
export const IST_TIMEZONE = 'Asia/Kolkata';
const LOCALE = 'en-IN';

const timeFormatter = new Intl.DateTimeFormat(LOCALE, {
  timeZone: IST_TIMEZONE,
  hour: '2-digit',
  minute: '2-digit',
  hour12: true,
});

const dayMonthFormatter = new Intl.DateTimeFormat(LOCALE, {
  timeZone: IST_TIMEZONE,
  day: '2-digit',
  month: 'short',
});

const fullFormatter = new Intl.DateTimeFormat(LOCALE, {
  timeZone: IST_TIMEZONE,
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: true,
});

const istDateKeyFormatter = new Intl.DateTimeFormat('en-CA', {
  timeZone: IST_TIMEZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

/** Parse API/WebSocket ISO timestamps; treat timezone-less values as UTC. */
function parseInstant(isoString: string): Date {
  const trimmed = isoString.trim();
  if (!trimmed) {
    throw new Error('empty timestamp');
  }
  const hasTimezone = /(?:Z|[+-]\d{2}:\d{2})$/i.test(trimmed);
  const normalized = hasTimezone ? trimmed : `${trimmed}Z`;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) {
    throw new Error('invalid timestamp');
  }
  return date;
}

function istDateKey(date: Date): string {
  return istDateKeyFormatter.format(date);
}

function isTodayInIst(date: Date): boolean {
  return istDateKey(date) === istDateKey(new Date());
}

export const formatTime = (isoString: string): string => {
  try {
    return timeFormatter.format(parseInstant(isoString));
  } catch {
    return '--:--';
  }
};

export const formatDateTime = (isoString: string): string => {
  try {
    const date = parseInstant(isoString);
    const time = timeFormatter.format(date);
    if (isTodayInIst(date)) {
      return `Today • ${time}`;
    }
    return `${dayMonthFormatter.format(date)} • ${time}`;
  } catch {
    return isoString;
  }
};

export const formatFullDateTime = (isoString: string): string => {
  try {
    return fullFormatter.format(parseInstant(isoString));
  } catch {
    return isoString;
  }
};

export const formatRelative = (isoString: string): string => {
  try {
    return formatDistanceToNow(parseInstant(isoString), { addSuffix: true });
  } catch {
    return '';
  }
};
