import React, { useEffect, useState } from 'react';
import Header from './components/layout/Header';
import MainNav from './components/layout/MainNav';
import LeftSidebar from './components/layout/LeftSidebar';
import RightSidebar from './components/layout/RightSidebar';
import DisasterInfoTab from './components/tabs/DisasterInfo/DisasterInfoTab';
import FieldDispatchTab from './components/tabs/FieldDispatch/FieldDispatchTab';
import FieldActivityTab from './components/tabs/FieldActivity/FieldActivityTab';
import VideoAnalysisTab from './components/tabs/VideoAnalysis/VideoAnalysisTab';
import AICommandTab from './components/tabs/AICommand/AICommandTab';
import ReportInputScreen from './components/ReportInputScreen';
import useAppStore from './store/useAppStore';
import { getIncidents, getSopContext, getMapConfig } from './services/api';

const App: React.FC = () => {
  const [screen, setScreen] = useState<'input' | 'main'>('input');
  const {
    activeTab,
    setIncidentList,
    setSopContext,
    setIsLoading,
    setVworldKey,
  } = useAppStore();

  const isAITab = activeTab === 'AI지휘보좌';

  useEffect(() => {
    const init = async () => {
      setIsLoading(true);
      const [incidents, sop, mapCfg] = await Promise.all([
        getIncidents(20),
        getSopContext(),
        getMapConfig(),
      ]);
      setIncidentList(incidents);
      setSopContext(sop);
      if (mapCfg?.vworld_key) setVworldKey(mapCfg.vworld_key);
      setIsLoading(false);
    };
    init();
  }, [setIncidentList, setSopContext, setIsLoading, setVworldKey]);

  if (screen === 'input') {
    return <ReportInputScreen onSubmit={() => setScreen('main')} />;
  }

  return (
    <div className="flex flex-col w-full h-full bg-navy overflow-hidden">
      {/* Header */}
      <Header />

      {/* Main Nav */}
      <MainNav />

      {/* Body: sidebar + content */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar - always visible */}
        <LeftSidebar />

        {/* Center content area */}
        <main className="flex-1 overflow-hidden flex flex-col">
          {/* AI tab takes full width + height without right sidebar sharing */}
          {isAITab ? (
            <AICommandTab />
          ) : (
            <div className="flex-1 flex overflow-hidden">
              {/* Tab content */}
              <div className="flex-1 relative overflow-hidden">
                {activeTab === '재난정보' && <DisasterInfoTab />}
                {activeTab === '현장출동' && <FieldDispatchTab />}
                {activeTab === '현장활동' && <FieldActivityTab />}
                {activeTab === '영상분석' && <VideoAnalysisTab />}
              </div>

              {/* Right sidebar */}
              <RightSidebar />
            </div>
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
