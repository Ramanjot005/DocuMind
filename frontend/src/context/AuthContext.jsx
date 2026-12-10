import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  clearStoredToken,
  fetchCurrentUser,
  getStoredToken,
  loginUser,
  registerUser,
  setStoredToken,
  setUnauthorizedHandler,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()));
  const [authNotice, setAuthNotice] = useState("");

  const logout = useCallback((noticeMessage = "") => {
    clearStoredToken();
    setToken(null);
    setUser(null);
    setAuthNotice(typeof noticeMessage === "string" ? noticeMessage : "");
  }, []);

  useEffect(() => {
    setUnauthorizedHandler((message) => {
      logout(message);
    });
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  useEffect(() => {
    let active = true;

    async function loadUser() {
      const existingToken = getStoredToken();
      if (!existingToken) {
        if (active) {
          setLoading(false);
        }
        return;
      }

      try {
        const profile = await fetchCurrentUser(existingToken);
        if (active) {
          setToken(existingToken);
          setUser(profile);
        }
      } catch (err) {
        if (active) {
          clearStoredToken();
          setToken(null);
          setUser(null);
          if (err?.status === 401) {
            setAuthNotice("Your session has expired. Please log in again.");
          }
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadUser();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async ({ email, password }) => {
    setAuthNotice("");
    const data = await loginUser({ email, password });
    setStoredToken(data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    return data;
  }, []);

  const register = useCallback(async ({ name, email, password }) => {
    setAuthNotice("");
    const data = await registerUser({ name, email, password });
    setStoredToken(data.access_token);
    setToken(data.access_token);
    setUser(data.user);
    return data;
  }, []);

  const clearNotice = useCallback(() => setAuthNotice(""), []);

  const value = useMemo(
    () => ({
      user,
      token,
      loading,
      authNotice,
      isAuthenticated: Boolean(user && token),
      login,
      register,
      logout,
      clearNotice,
    }),
    [user, token, loading, authNotice, login, register, logout, clearNotice]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return context;
}
