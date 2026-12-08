'use client';

import React, { useState, useEffect } from 'react';
import PageHeader from '@/components/ui/PageHeader';
import Badge from '@/components/ui/Badge';
import { DataProvenanceBadge } from '@/components/ui/DataProvenanceBadge';
import SystemTelemetryCard from './mrv/SystemTelemetryCard';
import IotStationCard from './mrv/IotStationCard';
import AssetHealthAlertsCard from './mrv/AssetHealthAlertsCard';
import { escapeCsvCell, safeGetItem, safeSetItem } from '@/lib/safeStorage';

const DJANGO_API_URL = process.env.NEXT_PUBLIC_DJANGO_API_URL || '';

const MRVDashboard = () => {
  // [COMMENTED OUT FOR PERSONAL REFERENCE — third-party IoT API tokens must never ship in VITE_* client bundles]
  // const BLYNK_TOKEN = import.meta.env.VITE_BLYNK_AUTH_TOKEN || '';

  const [trends, setTrends] = useState([]);
  const [trendsLoading, setTrendsLoading] = useState(true);

  // Blynk Telemetry State
  const [metrics, setMetrics] = useState({
    temp: null,
    hum: null,
    air: null,
    co2: null
  });
  const [telemetryHistory, setTelemetryHistory] = useState([]);
  const [telemetryLoading, setTelemetryLoading] = useState(true);
  const [blynkError, setBlynkError] = useState(null);
  const [lastSyncTime, setLastSyncTime] = useState(null);
  const [deviceConnected, setDeviceConnected] = useState(false);
  const [mitigatedToday, setMitigatedToday] = useState(450.2);

  // Dashboard navigation/tabs
  const [chartMetric, setChartMetric] = useState('co2');
  const [leftTab, setLeftTab] = useState('sensor_logs');

  const fetchTrends = () => {
    if (!DJANGO_API_URL) {
      setTrendsLoading(false);
      return;
    }
    fetch(`${DJANGO_API_URL}/api/farmers-ai/mrv/carbon-health-trends/`)
      .then((res) => res.json())
      .then((data) => {
        if (!data.error && Array.isArray(data)) {
          setTrends(data);
        }
        setTrendsLoading(false);
      })
      .catch(() => {
        setTrendsLoading(false);
      });
  };

  const fetchTelemetryHistory = async () => {
    if (!DJANGO_API_URL) {
      const localHistory = safeGetItem('carbonos_telemetry_history');
      if (localHistory) {
        try {
          setTelemetryHistory(JSON.parse(localHistory));
        } catch {
          setTelemetryHistory([]);
        }
      }
      setTelemetryLoading(false);
      return;
    }
    try {
      const res = await fetch(`${DJANGO_API_URL}/api/farmers-ai/mrv/telemetry/history/`);
      if (!res.ok) throw new Error('Failed to fetch history');
      const data = await res.json();
      if (Array.isArray(data)) {
        setTelemetryHistory(data);
      }
    } catch {
      const localHistory = safeGetItem('carbonos_telemetry_history');
      if (localHistory) {
        try {
          setTelemetryHistory(JSON.parse(localHistory));
        } catch {
          setTelemetryHistory([]);
        }
      }
    } finally {
      setTelemetryLoading(false);
    }
  };

  const saveTelemetry = async (temp, hum, air, co2) => {
    const timestampStr = new Date().toISOString();
    const newReading = {
      temperature: temp,
      humidity: hum,
      air_quality: air,
      co2: co2,
      timestamp: timestampStr
    };

    let localHistory = [];
    const stored = safeGetItem('carbonos_telemetry_history');
    if (stored) {
      try {
        localHistory = JSON.parse(stored);
      } catch {
        localHistory = [];
      }
    }
    localHistory = [newReading, ...localHistory].slice(0, 50);
    safeSetItem('carbonos_telemetry_history', JSON.stringify(localHistory));

    if (!DJANGO_API_URL) {
      setTelemetryHistory(localHistory);
      return;
    }

    try {
      const res = await fetch(`${DJANGO_API_URL}/api/farmers-ai/mrv/telemetry/save/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          temperature: temp,
          humidity: hum,
          air_quality: air,
          co2: co2
        })
      });
      if (res.ok) {
        fetchTelemetryHistory();
      } else {
        setTelemetryHistory(localHistory);
      }
    } catch {
      setTelemetryHistory(localHistory);
    }
  };

  const fetchBlynkLive = async () => {
    // [COMMENTED OUT FOR PERSONAL REFERENCE — direct client Blynk Cloud fetches exposed auth token; telemetry is polled via backend]
    // if (!BLYNK_TOKEN) { ... }
    // const connRes = await fetch(`https://blynk.cloud/external/api/isHardwareConnected?token=...`);
    // const res = await fetch(`https://blynk.cloud/external/api/getAll?token=...`);
    if (!DJANGO_API_URL) {
      setDeviceConnected(false);
      setBlynkError('Hardware telemetry proxy offline (local archive mode).');
      setMetrics({ temp: null, hum: null, air: null, co2: null });
      setTelemetryLoading(false);
      return;
    }
    try {
      const res = await fetch(`${DJANGO_API_URL}/api/farmers-ai/mrv/telemetry/history/`);
      if (!res.ok) throw new Error('Telemetry proxy unavailable');
      const rows = await res.json();
      if (Array.isArray(rows) && rows.length > 0) {
        const latest = rows[0];
        setTelemetryHistory(rows);
        setMetrics({
          temp: Number.isFinite(Number(latest.temperature)) ? Number(latest.temperature) : null,
          hum: Number.isFinite(Number(latest.humidity)) ? Number(latest.humidity) : null,
          air: Number.isFinite(Number(latest.air_quality)) ? Number(latest.air_quality) : null,
          co2: Number.isFinite(Number(latest.co2)) ? Number(latest.co2) : null
        });
        setDeviceConnected(true);
        setLastSyncTime(new Date().toLocaleTimeString());
        setBlynkError(null);
      } else {
        setDeviceConnected(false);
        setBlynkError('No server-proxied telemetry packets recorded yet.');
        setMetrics({ temp: null, hum: null, air: null, co2: null });
      }
    } catch {
      setDeviceConnected(false);
      setBlynkError('Unable to reach server telemetry feed.');
    } finally {
      setTelemetryLoading(false);
    }
  };

  const downloadExcel = () => {
    if (telemetryHistory.length === 0) return;

    const headers = [
      'Timestamp',
      'Temperature (°C)',
      'Humidity (%)',
      'Air Quality (raw)',
      'CO2 Level (ppm)'
    ];
    const rows = telemetryHistory.map((item) => [
      new Date(item.timestamp).toLocaleString(),
      item.temperature,
      item.humidity,
      item.air_quality,
      item.co2
    ]);

    const csvContent = [
      headers.map(escapeCsvCell).join(','),
      ...rows.map((row) => row.map(escapeCsvCell).join(','))
    ].join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute(
      'download',
      `carbon_telemetry_history_${new Date().toISOString().slice(0, 10)}.csv`
    );
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  useEffect(() => {
    fetchTrends();
    fetchTelemetryHistory();
    fetchBlynkLive();

    const interval = setInterval(() => {
      if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return;
      fetchBlynkLive();
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    let timer;
    if (deviceConnected) {
      timer = setInterval(() => {
        if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return;
        setMitigatedToday((prev) => prev + 0.00012);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [deviceConnected]);

  const getAirStatus = (raw) => {
    if (raw === null || isNaN(raw))
      return { text: 'Waiting...', style: 'text-fg-secondary bg-bg-muted border border-border-subtle', color: 'text-fg-secondary' };
    if (raw <= 250)
      return { text: 'GOOD', style: 'text-accent bg-bg-muted border border-accent/30', color: 'text-accent' };
    if (raw <= 450)
      return {
        text: 'MODERATE',
        style: 'text-status-warning bg-bg-muted border border-border-strong',
        color: 'text-status-warning'
      };
    return { text: 'POOR', style: 'text-status-danger bg-bg-muted border border-border-strong', color: 'text-status-danger' };
  };

  const getCO2Status = (raw) => {
    if (raw === null || isNaN(raw))
      return { text: 'Waiting...', style: 'text-fg-secondary bg-bg-muted border border-border-subtle', color: 'text-fg-secondary' };
    if (raw <= 5000)
      return {
        text: 'EXCELLENT',
        style: 'text-accent bg-bg-muted border border-accent/30',
        color: 'text-accent'
      };
    if (raw <= 10000)
      return {
        text: 'FAIR',
        style: 'text-status-warning bg-bg-muted border border-border-strong',
        color: 'text-status-warning'
      };
    return { text: 'HIGH', style: 'text-status-danger bg-bg-muted border border-border-strong', color: 'text-status-danger' };
  };

  const getBlynkAlerts = () => {
    const alerts = [];
    if (!deviceConnected) {
      alerts.push({
        region: 'Blynk IoT Node',
        risk_percentage: 100,
        total_diagnoses: 1,
        at_risk_count: 1,
        risk_type: 'offline',
        message: 'Blynk IoT hardware node is offline. Real-time verification stream suspended.',
        isBlynk: true
      });
    } else {
      if (metrics.co2 !== null && metrics.co2 > 5000) {
        alerts.push({
          region: 'Blynk IoT Node',
          risk_percentage: metrics.co2 > 10000 ? 95 : 65,
          total_diagnoses: 1,
          at_risk_count: 1,
          risk_type: 'co2',
          message: `Critical CO2 Level: ${metrics.co2} ppm. Risk of elevated soil carbon respiration.`,
          isBlynk: true
        });
      }
      if (metrics.air !== null && metrics.air > 250) {
        alerts.push({
          region: 'Blynk IoT Node',
          risk_percentage: metrics.air > 450 ? 90 : 50,
          total_diagnoses: 1,
          at_risk_count: 1,
          risk_type: 'air',
          message: `Poor Air Quality: ${metrics.air} raw. Potential forest fire smoke or pollution.`,
          isBlynk: true
        });
      }
      if (metrics.temp !== null && metrics.temp > 35) {
        alerts.push({
          region: 'Blynk IoT Node',
          risk_percentage: metrics.temp > 40 ? 80 : 40,
          total_diagnoses: 1,
          at_risk_count: 1,
          risk_type: 'heat',
          message: `Extreme Heat Stress: ${metrics.temp.toFixed(
            1
          )}°C. High risk of perennial crop dehydration.`,
          isBlynk: true
        });
      }
    }
    return alerts;
  };

  const airStatus = deviceConnected
    ? getAirStatus(metrics.air)
    : {
      text: 'OFFLINE',
      style: 'text-status-danger bg-bg-muted border border-border-strong',
      color: 'text-status-danger'
    };
  const co2Status = deviceConnected
    ? getCO2Status(metrics.co2)
    : {
      text: 'OFFLINE',
      style: 'text-status-danger bg-bg-muted border border-border-strong',
      color: 'text-status-danger'
    };

  const blynkAlerts = getBlynkAlerts();
  const allAlerts = [...blynkAlerts, ...trends];
  const hasAlerts = allAlerts.length > 0;

  return (
        <div className="w-full max-w-[1600px] mx-auto flex flex-col space-y-6">
          <PageHeader
            title="MRV Dashboard"
            description="Real-time Measurement, Reporting, and Verification data feeds from IoT sensor stations and satellite telemetry."
            badge={<DataProvenanceBadge status={deviceConnected ? "LIVE" : "SIMULATED"} label={deviceConnected ? "LIVE IoT Feed (Draft)" : "IoT Offline · Pending Sync"} />}
            breadcrumbs={[
              { label: 'Platform', path: '/platform/mrv-dashboard' },
              { label: 'MRV Telemetry', path: '/platform/mrv-dashboard' }
            ]}
          />

          {/* Core System Telemetry Card */}
          <SystemTelemetryCard
            deviceConnected={deviceConnected}
            mitigatedToday={mitigatedToday}
          />

          {/* ESP8266 Carbon Monitor live feeds */}
          <IotStationCard
            deviceConnected={deviceConnected}
            lastSyncTime={lastSyncTime}
            downloadExcel={downloadExcel}
            telemetryHistory={telemetryHistory}
            metrics={metrics}
            airStatus={airStatus}
            co2Status={co2Status}
            chartMetric={chartMetric}
            setChartMetric={setChartMetric}
            telemetryLoading={telemetryLoading}
            leftTab={leftTab}
            setLeftTab={setLeftTab}
          />

          {/* Farmer's AI Carbon Asset Alerts */}
          <AssetHealthAlertsCard
            trendsLoading={trendsLoading}
            hasAlerts={hasAlerts}
            allAlerts={allAlerts}
          />
      </div>
      );
};

      export default MRVDashboard;
