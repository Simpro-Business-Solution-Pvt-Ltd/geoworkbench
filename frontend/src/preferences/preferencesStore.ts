import { create } from "zustand";

import { DEFAULT_USER_PREFERENCES, type UserPreferences } from "./userPreferences";

type PreferencesState = {
  preferences: UserPreferences;
  setPreferences: (preferences: UserPreferences) => void;
};

/**
 * The signed-in user's unit and format preferences, shared with deeply nested workbench components
 * (log tracks, depth card, tooltips) so they follow the Preferences page without prop drilling.
 * App keeps it in sync with the saved preferences.
 */
export const usePreferencesStore = create<PreferencesState>((set) => ({
  preferences: DEFAULT_USER_PREFERENCES,
  setPreferences: (preferences) => set({ preferences }),
}));

export function useUserPreferences(): UserPreferences {
  return usePreferencesStore((state) => state.preferences);
}
