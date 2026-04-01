import React from 'react';
import useAppStore from '../../store/useAppStore';
import type { MainTab } from '../../types';

const TABS: MainTab[] = ['재난정보', '현장출동', '현장활동', '영상분석', 'AI지휘보좌'];

const MainNav: React.FC = () => {
  const { activeTab, setActiveTab } = useAppStore();

  return (
    <nav className="bg-navy-light border-b border-gray-600 flex-shrink-0 px-2">
      <div className="flex items-center">
        {TABS.map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-6 py-3 text-sm font-semibold border-b-2 transition-all duration-200 ${
              activeTab === tab
                ? 'text-yellow-400 border-yellow-400 bg-navy'
                : 'text-gray-300 border-transparent hover:text-white hover:border-gray-400'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>
    </nav>
  );
};

export default MainNav;
