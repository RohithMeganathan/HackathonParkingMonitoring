import { format, formatDistanceToNow, isToday, parseISO } from 'date-fns';

export const formatTime = (isoString: string): string => {
  try {
    return format(parseISO(isoString), 'hh:mm a');
  } catch {
    return '--:--';
  }
};

export const formatDateTime = (isoString: string): string => {
  try {
    const d = parseISO(isoString);
    return isToday(d) ? `Today • ${format(d, 'hh:mm a')}` : format(d, 'dd MMM • hh:mm a');
  } catch {
    return isoString;
  }
};

export const formatFullDateTime = (isoString: string): string => {
  try {
    return format(parseISO(isoString), 'dd MMM yyyy, hh:mm a');
  } catch {
    return isoString;
  }
};

export const formatRelative = (isoString: string): string => {
  try {
    return formatDistanceToNow(parseISO(isoString), { addSuffix: true });
  } catch {
    return '';
  }
};
