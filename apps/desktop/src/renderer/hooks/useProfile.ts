import { useCallback, useEffect, useState } from "react";

import { MOCK_PROFILE_ID } from "../lib/api/mock-data";

const STORAGE_KEY = "luminara_active_profile";

export function useProfile() {
  const [profileId, setProfileIdState] = useState(() => {
    try {
      return localStorage.getItem(STORAGE_KEY) || MOCK_PROFILE_ID;
    } catch {
      return MOCK_PROFILE_ID;
    }
  });

  const setProfileId = useCallback((id: string) => {
    setProfileIdState(id);
    try {
      localStorage.setItem(STORAGE_KEY, id);
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    const handler = () => {
      try {
        const v = localStorage.getItem(STORAGE_KEY);
        if (v) setProfileIdState(v);
      } catch {
        /* ignore */
      }
    };
    window.addEventListener("storage", handler);
    return () => window.removeEventListener("storage", handler);
  }, []);

  return { profileId, setProfileId };
}
