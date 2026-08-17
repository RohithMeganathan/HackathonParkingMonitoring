/**
 * Central Axios instance.
 * - Base URL is injected from environment configuration (never hardcoded).
 * - Attaches JWT bearer token from secure storage on every request.
 * - Normalizes error responses so screens can render consistent error states.
 */
import axios, { AxiosError, AxiosInstance } from 'axios';
import { ENV } from '@config/env';
import { authStorage } from '@services/authStorage';

export interface ApiError {
  status: number | null;
  message: string;
  code?: string;
}

type FastApiDetail =
  | string
  | { msg?: string; message?: string }
  | Array<{ msg?: string; message?: string }>;

const messageFromDetail = (detail: FastApiDetail | undefined): string | undefined => {
  if (!detail) return undefined;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map(item => item?.msg ?? item?.message)
      .filter((part): part is string => Boolean(part));
    return parts.length ? parts.join('; ') : undefined;
  }
  return detail.msg ?? detail.message;
};

export const axiosClient: AxiosInstance = axios.create({
  baseURL: ENV.API_BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

axiosClient.interceptors.request.use(async config => {
  const token = await authStorage.getToken();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let onUnauthorized: (() => void) | null = null;
export const registerUnauthorizedHandler = (handler: () => void) => {
  onUnauthorized = handler;
};

axiosClient.interceptors.response.use(
  response => response,
  (error: AxiosError<{ message?: string; detail?: FastApiDetail; code?: string }>) => {
    const status = error.response?.status ?? null;
    const data = error.response?.data;

    if (status === 401) {
      onUnauthorized?.();
    }

    const normalized: ApiError = {
      status,
      message:
        data?.message ??
        messageFromDetail(data?.detail) ??
        (error.code === 'ECONNABORTED'
          ? 'Request timed out. Check your network connection.'
          : status === null
          ? 'Unable to reach the server. Check your connection.'
          : 'Something went wrong. Please try again.'),
      code: data?.code,
    };

    return Promise.reject(normalized);
  },
);
