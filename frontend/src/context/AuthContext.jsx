import { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  addToWishlist,
  fetchCurrentUser,
  fetchWishlist,
  getStoredAuthToken,
  loginUser,
  registerUser,
  removeFromWishlist,
  setStoredAuthToken,
} from "../services/api";

const AuthContext = createContext(null);

/**
 * Provides authenticated user state and persistent MongoDB wishlist helpers.
 */
export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredAuthToken());
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(() => Boolean(getStoredAuthToken()));
  const [savedIds, setSavedIds] = useState(() => new Set());
  const [wishlistBusyIds, setWishlistBusyIds] = useState(() => new Set());

  const loadWishlistIds = useCallback(async () => {
    try {
      const data = await fetchWishlist();
      setSavedIds(new Set(data.property_ids || []));
    } catch {
      setSavedIds(new Set());
    }
  }, []);

  useEffect(() => {
    let active = true;
    const savedToken = getStoredAuthToken();

    if (!savedToken) {
      setAuthLoading(false);
      return;
    }

    fetchCurrentUser(savedToken)
      .then(async (profile) => {
        if (!active) return;
        setUser(profile);
        setToken(savedToken);
        await loadWishlistIds();
      })
      .catch(() => {
        if (!active) return;
        setStoredAuthToken("");
        setToken("");
        setUser(null);
        setSavedIds(new Set());
      })
      .finally(() => {
        if (active) {
          setAuthLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [loadWishlistIds]);

  const login = useCallback(
    async (credentials) => {
      const data = await loginUser(credentials);
      setStoredAuthToken(data.access_token);
      setToken(data.access_token);
      setUser(data.user);
      await loadWishlistIds();
      return data.user;
    },
    [loadWishlistIds]
  );

  const register = useCallback(
    async (payload) => {
      const data = await registerUser(payload);
      setStoredAuthToken(data.access_token);
      setToken(data.access_token);
      setUser(data.user);
      await loadWishlistIds();
      return data.user;
    },
    [loadWishlistIds]
  );

  const logout = useCallback(() => {
    setStoredAuthToken("");
    setToken("");
    setUser(null);
    setSavedIds(new Set());
  }, []);

  const isSaved = useCallback(
    (propertyId) => savedIds.has(propertyId),
    [savedIds]
  );

  const toggleWishlist = useCallback(
    async (propertyId) => {
      if (!user) {
        const err = new Error("Please sign in to save properties to your wishlist.");
        err.requiresAuth = true;
        throw err;
      }

      setWishlistBusyIds((prev) => new Set(prev).add(propertyId));
      try {
        const currentlySaved = savedIds.has(propertyId);
        if (currentlySaved) {
          await removeFromWishlist(propertyId);
          setSavedIds((prev) => {
            const next = new Set(prev);
            next.delete(propertyId);
            return next;
          });
          return false;
        }
        await addToWishlist(propertyId);
        setSavedIds((prev) => new Set(prev).add(propertyId));
        return true;
      } finally {
        setWishlistBusyIds((prev) => {
          const next = new Set(prev);
          next.delete(propertyId);
          return next;
        });
      }
    },
    [savedIds, user]
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        authLoading,
        savedIds,
        savedCount: savedIds.size,
        wishlistBusyIds,
        isSaved,
        toggleWishlist,
        refreshWishlist: loadWishlistIds,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider.");
  }
  return ctx;
}
