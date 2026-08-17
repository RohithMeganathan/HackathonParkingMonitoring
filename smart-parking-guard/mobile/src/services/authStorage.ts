/**
 * Secure-ish token persistence.
 * For production, swap AsyncStorage for react-native-keychain
 * (this scaffold uses AsyncStorage to avoid extra native linking
 * during the hackathon build — flagged clearly for hardening).
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import { User } from '@types/auth';

const TOKEN_KEY = '@spg/auth_token';
const USER_KEY = '@spg/auth_user';

export const authStorage = {
  async getToken(): Promise<string | null> {
    return AsyncStorage.getItem(TOKEN_KEY);
  },
  async setToken(token: string): Promise<void> {
    await AsyncStorage.setItem(TOKEN_KEY, token);
  },
  async getUser(): Promise<User | null> {
    const raw = await AsyncStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  },
  async setUser(user: User): Promise<void> {
    await AsyncStorage.setItem(USER_KEY, JSON.stringify(user));
  },
  async clear(): Promise<void> {
    await AsyncStorage.multiRemove([TOKEN_KEY, USER_KEY]);
  },
};
