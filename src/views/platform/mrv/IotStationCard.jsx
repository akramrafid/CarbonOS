import React from 'react';
import {
  Database,
  Download,
  Thermometer,
  Droplets,
  Wind,
  Activity,
  Loader2
} from '@/components/ui/icons';
import TelemetryChart from './TelemetryChart';
import Button from '@/components/ui/Button';
import { Tabs } from '@/components/ui/Tabs';
import { ConnectivityStatus, FreshnessIndicator } from '@/components/ui/ClimatePrimitives';

export function IotStationCard({
  deviceConnected,
  lastSyncTime,
  downloadExcel,
  telemetryHistory,
  metrics,
  airStatus,
  co2Status,
  chartMetric,
  setChartMetric,
  telemetryLoading,
  leftTab,
  setLeftTab
}) {
  return (
    <div className="bg-bg-surface border border-border-subtle p-6 sm:p-8 rounded-3xl shadow-sm">
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between md:items-center mb-6 gap-4">
        <div>
          <h2 className="font-sans font-bold text-2xl text-fg-primary flex items-center">
            <Database className="w-5 h-5 text-accent mr-2" aria-hidden="true" />
            Carbon Monitor IoT Station
          </h2>
          <p className="text-xs text-fg-muted font-mono mt-1">
            Sensor Interface: ESP8266 Prototype Adapter • {deviceConnected ? 'Local Feed Connected' : 'No Live Hardware Connected'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 self-start md:self-auto">
          <Button
            variant="secondary"
            size="sm"
            onClick={downloadExcel}
            disabled={telemetryHistory.length === 0}
            className="flex items-center gap-1.5"
            title="Download History to Excel"
          >
            <Download className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Download Excel</span>
          </Button>

          <ConnectivityStatus
            state={deviceConnected ? 'connected' : 'offline'}
            label={deviceConnected ? 'CONNECTED' : 'DISCONNECTED'}
          />

          {lastSyncTime && (
            <FreshnessIndicator
              state={deviceConnected ? 'fresh' : 'stale'}
              observedAt={lastSyncTime}
            />
          )}
        </div>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {/* Temp */}
        <div className="p-5 bg-bg-muted border border-border-subtle rounded-xl relative group overflow-hidden transition-colors duration-200 hover:border-border-strong">
          <div className="flex justify-between items-center mb-2">
            <span className="font-mono text-[11px] text-fg-muted uppercase tracking-wider">Temperature</span>
            <Thermometer className="w-4 h-4 text-secondary-accent" aria-hidden="true" />
          </div>
          <div className="flex items-baseline mb-1">
            <span className="font-mono tabular-nums text-3xl font-bold text-secondary-accent">
              {deviceConnected && metrics.temp !== null ? metrics.temp.toFixed(1) : '--'}
            </span>
            <span className="font-mono text-xs text-fg-secondary ml-1">°C</span>
          </div>
          <div className="text-[11px] text-fg-muted font-mono">Live DHT Sensor</div>
        </div>

        {/* Hum */}
        <div className="p-5 bg-bg-muted border border-border-subtle rounded-xl relative group overflow-hidden transition-colors duration-200 hover:border-border-strong">
          <div className="flex justify-between items-center mb-2">
            <span className="font-mono text-[11px] text-fg-muted uppercase tracking-wider">Humidity</span>
            <Droplets className="w-4 h-4 text-secondary-accent" aria-hidden="true" />
          </div>
          <div className="flex items-baseline mb-1">
            <span className="font-mono tabular-nums text-3xl font-bold text-secondary-accent">
              {deviceConnected && metrics.hum !== null ? metrics.hum.toFixed(1) : '--'}
            </span>
            <span className="font-mono text-xs text-fg-secondary ml-1">%</span>
          </div>
          <div className="text-[11px] text-fg-muted font-mono">Relative density</div>
        </div>

        {/* Air Quality */}
        <div
          className={`p-5 bg-bg-muted border rounded-xl relative group overflow-hidden transition-colors duration-200 ${
            metrics.air !== null && deviceConnected ? 'border-accent/30' : 'border-border-subtle'
          }`}
        >
          <div className="flex justify-between items-center mb-2">
            <span className="font-mono text-[11px] text-fg-muted uppercase tracking-wider">Air Quality</span>
            <Wind className={`w-4 h-4 ${airStatus.color}`} aria-hidden="true" />
          </div>
          <div className="flex items-baseline mb-1">
            <span className="font-mono tabular-nums text-3xl font-bold text-fg-primary">
              {deviceConnected && metrics.air !== null ? metrics.air : '--'}
            </span>
            <span className="font-mono text-[11px] text-fg-secondary ml-1">raw</span>
          </div>
          <span
            className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded uppercase font-mono ${airStatus.style}`}
          >
            {airStatus.text}
          </span>
        </div>

        {/* CO2 */}
        <div
          className={`p-5 bg-bg-muted border rounded-xl relative group overflow-hidden transition-colors duration-200 ${
            metrics.co2 !== null && deviceConnected ? 'border-accent/30' : 'border-border-subtle'
          }`}
        >
          <div className="flex justify-between items-center mb-2">
            <span className="font-mono text-[11px] text-fg-muted uppercase tracking-wider">CO2 Level</span>
            <Activity className={`w-4 h-4 ${co2Status.color}`} aria-hidden="true" />
          </div>
          <div className="flex items-baseline mb-1">
            <span className="font-mono tabular-nums text-3xl font-bold text-fg-primary">
              {deviceConnected && metrics.co2 !== null ? metrics.co2 : '--'}
            </span>
            <span className="font-mono text-[11px] text-fg-secondary ml-1">ppm</span>
          </div>
          <span
            className={`inline-block text-[10px] font-bold px-2 py-0.5 rounded uppercase font-mono ${co2Status.style}`}
          >
            {co2Status.text}
          </span>
        </div>
      </div>

      {/* Historical Trends Visualized */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Chart Area */}
        <div className="lg:col-span-2 p-6 bg-bg-muted border border-border-subtle rounded-2xl flex flex-col justify-between h-[420px]">
          <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-3 mb-4">
            <span className="text-xs font-mono font-bold text-fg-primary tracking-wider flex items-center">
              <Activity className="w-4 h-4 text-accent mr-1.5" aria-hidden="true" />
              HISTORICAL TREND ANALYSES
            </span>
            <Tabs
              tabs={[
                { id: 'co2', label: 'CO2' },
                { id: 'air', label: 'AQI' },
                { id: 'temp', label: 'TEMP' },
                { id: 'hum', label: 'HUM' }
              ]}
              activeTab={chartMetric}
              onChange={setChartMetric}
              size="sm"
            />
          </div>

          <div className="flex-1 flex items-center justify-center">
            {telemetryLoading ? (
              <Loader2 className="w-6 h-6 animate-spin text-accent" aria-hidden="true" />
            ) : (
              <TelemetryChart history={telemetryHistory} metricType={chartMetric} />
            )}
          </div>
        </div>

        {/* Log stream / Mock Stream Panel */}
        <div className="p-6 bg-bg-muted border border-border-subtle rounded-2xl flex flex-col justify-between h-[420px]">
          <div className="flex justify-between items-center border-b border-border-subtle pb-3 mb-3">
            <span className="text-xs font-mono font-bold text-fg-primary tracking-wider">&gt;&gt; LOG STREAM</span>
            <Tabs
              tabs={[
                { id: 'sensor_logs', label: 'SENSOR' },
                { id: 'mock_stream', label: 'SIM' }
              ]}
              activeTab={leftTab}
              onChange={setLeftTab}
              size="sm"
            />
          </div>

          {leftTab === 'sensor_logs' ? (
            <div className="flex-1 overflow-y-auto space-y-2 pr-1 font-mono text-xs text-fg-secondary scrollbar-thin max-h-[320px]">
              {telemetryLoading ? (
                <div className="flex items-center justify-center h-full">
                  <Loader2 className="w-4 h-4 animate-spin text-accent" aria-hidden="true" />
                </div>
              ) : telemetryHistory.length === 0 ? (
                <div className="text-center text-fg-muted mt-8">NO TELEMETRY RECORDED YET</div>
              ) : (
                telemetryHistory.map((item, idx) => {
                  const time = new Date(item.timestamp).toLocaleTimeString();
                  return (
                    <div
                      key={item.id || idx}
                      className="hover:text-fg-primary transition-colors border-b border-border-subtle pb-1"
                    >
                      <span className="text-accent">[{time}]</span> ESP: CO2={item.co2} AQI=
                      {item.air_quality} T={item.temperature}°C H={item.humidity}%
                    </div>
                  );
                })
              )}
            </div>
          ) : (
            <div className="flex-1 overflow-y-auto space-y-3 font-mono text-xs text-fg-secondary scrollbar-thin max-h-[320px]">
              <div className="text-status-warning font-semibold">[DEMO SAMPLE LOG — ILLUSTRATIVE ONLY, NOT LIVE HARDWARE]</div>
              <div>[SAMPLE-NODE-84A] Example solar telemetry schema payload.</div>
              <div>[SAMPLE-NODE-92C] Example cookstove thermal event schema.</div>
              <div>[SAMPLE-GEO] Example satellite boundary ingestion schema.</div>
              <div className="text-accent">[SAMPLE-FARMER-AI] Example crop diagnosis log entry.</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default IotStationCard;
