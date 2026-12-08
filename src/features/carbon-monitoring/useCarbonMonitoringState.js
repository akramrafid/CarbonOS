import { useState, useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useTheme } from '../../context/ThemeContext';
import { useCarbonMapState } from './hooks/useCarbonMapState';
import { useCarbonTelemetryData } from './hooks/useCarbonTelemetryData';
import { useCarbonVerraProvenance } from './hooks/useCarbonVerraProvenance';
import { API_CONNECTION_STATES, probeBackendHealth, resolveFastApiBaseUrl } from '../../lib/apiClient';

export function useCarbonMonitoringState() {
  const { t, i18n } = useTranslation();
  const isBn = i18n.language === 'bn';
  const { theme } = useTheme();
  const isLight = theme === 'light';
  const [projectType, setProjectType] = useState('MANGROVE');

  // Floating Toast notification state
  const [toast, setToast] = useState({ show: false, message: '', type: 'success' });
  const toastTimerRef = useRef(null);
  const showToast = (message, type = 'success') => {
    setToast({ show: true, message, type });
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setToast({ show: false, message: '', type: 'success' }), 4000);
  };

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  // Keep latest selectedJob in a ref so mapState callbacks never read stale null
  const selectedJobRef = useRef(null);

  // Modular state hooks
  // [COMMENTED OUT FOR PERSONAL REFERENCE — passed selectedJob: null because telemetryState initializes after mapState]
  // const mapState = useCarbonMapState({ selectedJob: null, showToast });
  const mapState = useCarbonMapState({ selectedJob: selectedJobRef, showToast });
  const telemetryState = useCarbonTelemetryData({ mapState, showToast });
  selectedJobRef.current = telemetryState.selectedJob;
  const verraState = useCarbonVerraProvenance({
    selectedJob: telemetryState.selectedJob,
    dashboardData: telemetryState.dashboardData,
    showToast
  });

  const [backendConnectionState, setBackendConnectionState] = useState(
    resolveFastApiBaseUrl() ? API_CONNECTION_STATES.CONNECTING : API_CONNECTION_STATES.OFFLINE_DEMO_AVAILABLE
  );

  // Single bounded health probe before fanning out background revalidation requests
  useEffect(() => {
    let cancelled = false;
    const baseUrl = resolveFastApiBaseUrl();
    if (!baseUrl) {
      setBackendConnectionState(API_CONNECTION_STATES.OFFLINE_DEMO_AVAILABLE);
      return undefined;
    }
    (async () => {
      const probe = await probeBackendHealth(baseUrl, 1500);
      if (cancelled) return;
      setBackendConnectionState(probe.state);
      if (!probe.ok) return;
      telemetryState.fetchDashboardStats();
      telemetryState.fetchHistory();
      telemetryState.fetchAlerts();
      verraState.fetchVerificationTasks();
      verraState.fetchModelSettings();
      verraState.fetchProvenanceTrust();
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return {
    isBn,
    theme,
    isLight,
    backendConnectionState,
    projectType,
    setProjectType,
    toast,
    setToast,
    showToast,
    ...mapState,
    ...telemetryState,
    ...verraState
  };
}

export default useCarbonMonitoringState;
