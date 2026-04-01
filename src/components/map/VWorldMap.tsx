import React, { useEffect, useRef } from 'react';
import Map from 'ol/Map';
import View from 'ol/View';
import TileLayer from 'ol/layer/Tile';
import VectorLayer from 'ol/layer/Vector';
import VectorSource from 'ol/source/Vector';
import XYZ from 'ol/source/XYZ';
import Feature from 'ol/Feature';
import Point from 'ol/geom/Point';
import { fromLonLat } from 'ol/proj';
import { Style, Icon, Text, Fill, Stroke } from 'ol/style';
import { VWORLD_CONFIG } from '../../config/map';
import useAppStore from '../../store/useAppStore';
import 'ol/ol.css';

const VWorldMap: React.FC = () => {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<Map | null>(null);
  const markerSourceRef = useRef<VectorSource | null>(null);
  const { vworldKey, analyzeResult } = useAppStore();

  const apiKey = vworldKey || VWORLD_CONFIG.API_KEY;
  const hasApiKey = apiKey !== 'YOUR_VWORLD_API_KEY_HERE' && apiKey !== '';

  // 지도 초기화
  useEffect(() => {
    if (!mapRef.current) return;

    const tileLayer = new TileLayer({
      source: new XYZ({
        url: hasApiKey
          ? VWORLD_CONFIG.TILE_URL(apiKey)
          : 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        attributions: hasApiKey ? '' : '© OpenStreetMap contributors',
        crossOrigin: 'anonymous',
      }),
    });

    const markerSource = new VectorSource();
    markerSourceRef.current = markerSource;

    const markerLayer = new VectorLayer({ source: markerSource });

    const map = new Map({
      target: mapRef.current,
      layers: [tileLayer, markerLayer],
      view: new View({
        center: fromLonLat(VWORLD_CONFIG.DEFAULT_CENTER),
        zoom: VWORLD_CONFIG.DEFAULT_ZOOM,
      }),
      controls: [],
    });

    mapInstanceRef.current = map;

    return () => {
      map.setTarget(undefined);
      mapInstanceRef.current = null;
      markerSourceRef.current = null;
    };
  }, [hasApiKey, apiKey]);

  // 신고 위치로 이동 + 마커 표시
  useEffect(() => {
    const map = mapInstanceRef.current;
    const markerSource = markerSourceRef.current;
    if (!map || !markerSource) return;

    const lat = analyzeResult?.location?.lat;
    const lng = analyzeResult?.location?.lng;
    if (lat == null || lng == null) return;

    const center = fromLonLat([lng, lat]);

    // 애니메이션 이동
    map.getView().animate({ center, zoom: 15, duration: 1500 });

    // 마커
    markerSource.clear();
    const feature = new Feature({ geometry: new Point(center) });
    feature.setStyle(
      new Style({
        image: new Icon({
          src: 'https://maps.google.com/mapfiles/ms/icons/red-dot.png',
          anchor: [0.5, 1],
          scale: 1.2,
        }),
        text: new Text({
          text: analyzeResult?.location?.extracted_address ?? '신고위치',
          offsetY: -48,
          font: '12px sans-serif',
          fill: new Fill({ color: '#fff' }),
          stroke: new Stroke({ color: '#c00', width: 2 }),
        }),
      }),
    );
    markerSource.addFeature(feature);
  }, [analyzeResult]);

  return (
    <div className="relative w-full h-full bg-gray-800">
      <div ref={mapRef} className="w-full h-full" />
      {!hasApiKey && (
        <div className="absolute bottom-2 left-1/2 -translate-x-1/2 z-10
                        bg-black bg-opacity-70 text-yellow-300 text-xs px-3 py-1.5 rounded
                        pointer-events-none">
          V-World 지도 - OSM 표시 중 (API 키를 config/.env에 설정해주세요)
        </div>
      )}
    </div>
  );
};

export default VWorldMap;
