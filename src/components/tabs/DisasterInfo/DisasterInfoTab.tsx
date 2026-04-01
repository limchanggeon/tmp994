import React from 'react';
import VWorldMap from '../../map/VWorldMap';
import DisasterDetailPanel from './DisasterDetailPanel';
import useAppStore from '../../../store/useAppStore';

const DisasterInfoTab: React.FC = () => {
  const { disasterDetailOpen, setDisasterDetailOpen } = useAppStore();

  return (
    <div className="relative w-full h-full">
      <VWorldMap />

      {/* Toggle button for detail panel */}
      <button
        onClick={() => setDisasterDetailOpen(!disasterDetailOpen)}
        className="absolute top-3 left-3 z-30 bg-primary-blue hover:bg-blue-700
                   text-white text-xs px-3 py-1.5 rounded shadow-lg transition-colors"
      >
        {disasterDetailOpen ? '지도 보기' : '상세 재난정보 내역'}
      </button>

      {/* Detail panel overlay */}
      {disasterDetailOpen && <DisasterDetailPanel />}
    </div>
  );
};

export default DisasterInfoTab;
