import { axiosClient } from './axiosClient';
import { LoginRequest, LoginResponse } from '@types/auth';

export const authApi = {
  login: (payload: LoginRequest) =>
    axiosClient.post<LoginResponse>('/auth/login', payload).then(r => r.data),

  logout: () => axiosClient.post('/auth/logout').then(r => r.data),

  me: () => axiosClient.get('/auth/me').then(r => r.data),
};
