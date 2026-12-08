'use client';

import React, { Suspense, lazy } from 'react';
import GisSidebarControls from './gis/GisSidebarControls';
import GisInspectorDrawer from './gis/GisInspectorDrawer';
import { LAYER_CONFIG } from '../constants';

const DmrvMapStudio = lazy(() => import('../../../components/DmrvMapStudio'));

const MapStudioFallback = () => (
  <div className="h-[560px] w-full rounded-3xl border border-border-subtle bg-bg-surface/60 flex items-center justify-center text-sm font-mono text-fg-muted animate-pulse">
    Initializing WebGL Satellite Studio...
  </div>
);

export function GisMapPanel(props) {
  const {
    isLight,
    mapCenter,
    setMapCenter,
    mapZoom,
    setMapZoom,
    mapBounds,
    setMapBounds,
    basemap,
    setBasemap,
    activeLayer,
    setActiveLayer,
    storedLocations,
    setStoredLocations,
    isDrawing,
    setIsDrawing,
    drawPoints,
    setDrawPoints,
    searchQuery,
    setSearchQuery,
    setHoverCoords,
    inspectedPixel,
    analyzing,
    handleRunAnalysis,
    handleBoundaryUpload,
    handleCoordsSearch,
    handlePixelClick,
    selectedJob,
    setSelectedJob,
    analysisHistory,
    getJobBounds,
    dashboardData,
    activeAlerts
  } = props;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
      {/* Map Viewer Controls Sidebar */}
      <GisSidebarControls
        isLight={isLight}
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
        handleCoordsSearch={handleCoordsSearch}
        drawPoints={drawPoints}
        setDrawPoints={setDrawPoints}
        isDrawing={isDrawing}
        setIsDrawing={setIsDrawing}
        setMapCenter={setMapCenter}
        setMapZoom={setMapZoom}
        setMapBounds={setMapBounds}
        handleRunAnalysis={handleRunAnalysis}
        analyzing={analyzing}
        handleBoundaryUpload={handleBoundaryUpload}
        activeLayer={activeLayer}
        setActiveLayer={setActiveLayer}
        basemap={basemap}
        setBasemap={setBasemap}
      />

      {/* Interactive WebGL MapLibre Studio & Inspection Content */}
      <div className="lg:col-span-3 flex flex-col space-y-4">
        <Suspense fallback={<MapStudioFallback />}>
          <DmrvMapStudio
            drawPoints={drawPoints}
            setDrawPoints={setDrawPoints}
            isDrawing={isDrawing}
            basemap={basemap}
            setBasemap={setBasemap}
            activeLayer={activeLayer}
            layerConfig={LAYER_CONFIG}
            osmContext={selectedJob?.osm_context || null}
            osmOverlays={
              selectedJob?.osm_overlays || {
                leakageBelt: true,
                forest: true,
                water: true,
                roads: true,
                industrial: true
              }
            }
            baselineData={selectedJob?.baseline_data || dashboardData || null}
            donorPlotsGeoJson={selectedJob?.donor_plots_geojson || null}
            inspectedPixel={inspectedPixel}
            activeAlerts={activeAlerts}
            selectedJob={selectedJob}
            mapBounds={mapBounds}
            mapCenter={mapCenter}
            mapZoom={mapZoom}
            onPixelClick={handlePixelClick}
            onHoverCoords={setHoverCoords}
            onFinishDrawing={() => {
              setIsDrawing(false);
              handleRunAnalysis();
            }}
            analyzing={analyzing}
            isLight={isLight}
          />
        </Suspense>

        <GisInspectorDrawer
          isLight={isLight}
          inspectedPixel={inspectedPixel}
          storedLocations={storedLocations}
          setStoredLocations={setStoredLocations}
          selectedJob={selectedJob}
          setSelectedJob={setSelectedJob}
          analysisHistory={analysisHistory}
          setMapBounds={setMapBounds}
          getJobBounds={getJobBounds}
        />
      </div>
    </div>
  );
}

export default GisMapPanel;
