import { create } from "zustand";

/** Access Matrix permission keys (Settings -> Access Matrix). The server enforces the same keys. */
export type PermissionKey =
  | "workspace.view"
  | "workspace.edit"
  | "ai.review"
  | "import.manage"
  | "export.manage"
  | "mobile.capture"
  | "settings.users"
  | "settings.access";

type PermissionsState = {
  permissions: string[];
  setPermissions: (permissions: string[]) => void;
};

/**
 * Permissions of the signed-in user, from /auth/login and /auth/me. Used to hide menus and actions
 * the role cannot use. This is a convenience only: every route is also checked on the server.
 */
export const usePermissionsStore = create<PermissionsState>((set) => ({
  permissions: [],
  setPermissions: (permissions) => set({ permissions }),
}));

export function useCan(permission: PermissionKey): boolean {
  return usePermissionsStore((state) => state.permissions.includes(permission));
}
