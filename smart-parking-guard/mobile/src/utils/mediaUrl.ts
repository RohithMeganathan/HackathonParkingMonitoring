/**
 * Resolve evidence / live-frame paths from WebSocket or API payloads
 * into absolute URLs the Image component can load.
 */
import { ENV } from '@config/env';

export const resolveMediaUrl = (path?: string | null): string | undefined => {
  if (!path) return undefined;
  if (/^https?:\/\//i.test(path)) return path;

  const apiBase = ENV.API_BASE_URL.replace(/\/$/, '');
  const origin = apiBase.replace(/\/api$/i, '');

  if (path.startsWith('/api/')) return `${origin}${path}`;
  if (path.startsWith('/')) return `${origin}${path}`;

  // Strip optional query for path join, then re-attach.
  const [filePath, query] = path.split('?');
  const cleaned = filePath.replace(/^evidence\/media\//i, '');
  const url = `${apiBase}/evidence/media/${cleaned.replace(/^\/+/, '')}`;
  return query ? `${url}?${query}` : url;
};
