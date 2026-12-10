import { useState } from 'react';
import { FASTAPI_API_URL, authFetch } from '../constants';

export const useCarbonDroneVerification = ({ showToast }) => {
  const [verificationTasks, setVerificationTasks] = useState([]);
  const [loadingTasks, setLoadingTasks] = useState(false);
  const [selectedTaskForDrone, setSelectedTaskForDrone] = useState(null);
  // Blank until the surveyor enters the survey; an unchanged form must not submit invented values.
  const [droneFormData, setDroneFormData] = useState({
    drone_chm_path: "",
    surveyed_biomass: "",
    sensor_model: "",
    resolution_cm: "",
    operator_id: "",
    survey_notes: ""
  });
  const [submittingDrone, setSubmittingDrone] = useState(false);

  const fetchVerificationTasks = async () => {
    setLoadingTasks(true);
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/verification-tasks`);
      if (res.ok) {
        const data = await res.json();
        if (Array.isArray(data)) setVerificationTasks(data);
      }
    } catch {
      // Retain default tasks
    } finally {
      setLoadingTasks(false);
    }
  };

  const handleCompleteDroneSurvey = async (e) => {
    e.preventDefault();
    if (!selectedTaskForDrone) return;
    const biomassMgHa = parseFloat(droneFormData.surveyed_biomass);
    if (!Number.isFinite(biomassMgHa) || biomassMgHa <= 0 || !droneFormData.sensor_model.trim() || !droneFormData.operator_id.trim()) {
      showToast('Enter the surveyed biomass, sensor and operator before submitting the survey.', 'error');
      return;
    }
    setSubmittingDrone(true);
    const carbonTcHa = Number((biomassMgHa * 0.475).toFixed(3));
    try {
      const res = await authFetch(`${FASTAPI_API_URL}/api/carbon/verification-tasks/${encodeURIComponent(selectedTaskForDrone.id)}/complete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          measured_biomass_mg_ha: biomassMgHa,
          measured_carbon_tc_ha: carbonTcHa,
          survey_date: new Date().toISOString().slice(0, 10),
          drone_platform: droneFormData.sensor_model,
          raw_imagery_path: droneFormData.drone_chm_path,
          collected_by: droneFormData.operator_id,
          data_source: 'drone_lidar',
        })
      });
      if (res.ok) {
        const completed = await res.json();
        setVerificationTasks(prev => prev.map(t => t.id === selectedTaskForDrone.id ? {
          ...t,
          status: completed.status || 'completed',
          priority: 'RESOLVED',
          recommended_action: `UAV LiDAR survey ingested (${droneFormData.sensor_model}).`,
          survey_result: {
            sensor_model: droneFormData.sensor_model,
            measured_biomass_mg_ha: completed.measured_biomass_mg_ha ?? biomassMgHa,
            measured_carbon_tc_ha: completed.measured_carbon_tc_ha ?? carbonTcHa,
            operator_id: droneFormData.operator_id,
            calibrated_at: new Date().toISOString(),
          }
        } : t));
        showToast(`UAV LiDAR data ingested for parcel ${selectedTaskForDrone.parcel_id}!`, 'success');
        setSelectedTaskForDrone(null);
      } else {
        const err = await res.json().catch(() => ({}));
        showToast(err.detail || `Failed to complete verification task (HTTP ${res.status}).`, 'error');
      }
    } catch {
      // [COMMENTED OUT FOR PERSONAL REFERENCE — never fake verification task completion on network failure]
      showToast('Failed to reach verification backend to submit drone survey.', 'error');
    } finally {
      setSubmittingDrone(false);
    }
  };

  return {
    verificationTasks,
    loadingTasks,
    droneFormData, setDroneFormData,
    submittingDrone,
    selectedTaskForDrone, setSelectedTaskForDrone,
    fetchVerificationTasks,
    handleCompleteDroneSurvey
  };
};
