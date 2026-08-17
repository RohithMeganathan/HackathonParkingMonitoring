import { axiosClient } from './axiosClient';
import { normalizeAlert } from './mappers';
import { DashboardSummary, RepeatOffender } from '@types/dashboard';
import { AlertItem } from '@types/alert';

export const dashboardApi = {
  getSummary: () =>
    axiosClient.get<DashboardSummary>('/dashboard').then(r => {
      const data = r.data;
      return {
        ...data,
        repeatOffenders: data.repeatOffenders ?? [],
        latestAlert: data.latestAlert
          ? normalizeAlert(data.latestAlert as unknown as Record<string, unknown>)
          : null,
      };
    }),

  getRepeatOffenders: (params?: { limit?: number; days?: number }) =>
    axiosClient
      .get<RepeatOffender[]>('/repeat-offenders', { params })
      .then(r => r.data),
};
