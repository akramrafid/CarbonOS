'use client';

// Shares what the accounting workspace knows (organisation, role, demo state, connectivity, review queue) with the
// application shell, so the sidebar can hide sections a role cannot open and the top bar can show real status.
// The workspace publishes; the shell only reads. Nothing here grants access: the API enforces every permission.
import { createContext, useContext, useEffect, useMemo, useState } from 'react';

/**
 * @typedef {object} WorkspaceSnapshot
 * @property {string} organizationId
 * @property {string} organizationName
 * @property {string} role              ESG role, e.g. esg_admin, auditor
 * @property {string[]} permissions     subset of read, write, review, admin
 * @property {boolean} isDemo           demo organisation or demo session
 * @property {boolean} isOfflineDemo    the ESG service runs on this device, without internet
 * @property {'connected' | 'unreachable'} connection
 * @property {{ activities: number, scope3: number, metrics: number, factors: number } | null} reviewQueue
 */

/** True inside the workspace frame, whose header already says where you are. */
export const AppShellContext = createContext(false);

const WorkspaceContext = createContext({ workspace: null, publish: () => {} });

export function WorkspaceProvider({ children }) {
  const [workspace, publish] = useState(/** @type {WorkspaceSnapshot | null} */ (null));
  const value = useMemo(() => ({ workspace, publish }), [workspace]);
  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

/** The workspace that was opened in this frame, or null (signed out, or none opened yet). */
export function useWorkspace() {
  return useContext(WorkspaceContext).workspace;
}

/** Publish a snapshot. It stays when the visitor goes to another page of the frame, where the session is still open. */
export function usePublishWorkspace(snapshot) {
  const { publish } = useContext(WorkspaceContext);
  const key = snapshot ? JSON.stringify(snapshot) : '';
  useEffect(() => {
    publish(key ? JSON.parse(key) : null);
  }, [key, publish]);
}
