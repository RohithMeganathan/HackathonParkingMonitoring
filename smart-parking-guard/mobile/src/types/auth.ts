export interface User {
  id: string;
  name: string;
  email: string;
  role: 'admin' | 'security_officer' | 'viewer';
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  token: string;
  refreshToken?: string;
  user: User;
}
