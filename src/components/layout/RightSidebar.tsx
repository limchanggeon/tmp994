import React from 'react';
import useAppStore from '../../store/useAppStore';

const MAP_BUTTONS = [
  ['네이버지도', '카카오지도', '브이월드'],
  ['출동경로', '소방서', '안전센터'],
  ['출동차량', '교통돌발정보', '소화전'],
  ['비상소화장치', '헬기장', '무선기지국'],
  ['산악안내표지', '강수량', '수색드론'],
  ['유해화학', '소방헬기', '등산로'],
];

const RightSidebar: React.FC = () => {
  const { rightSidebarOpen, toggleRightSidebar } = useAppStore();

  return (
    <div className="flex flex-shrink-0 relative" style={{ height: '100%' }}>
      {/* Toggle button */}
      <button
        onClick={toggleRightSidebar}
        className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-full z-10
                   bg-sidebar text-white w-5 h-10 flex items-center justify-center
                   rounded-l text-xs hover:bg-sidebar-light transition-colors"
        title={rightSidebarOpen ? '닫기' : '열기'}
      >
        {rightSidebarOpen ? '›' : '‹'}
      </button>

      {rightSidebarOpen && (
        <aside
          className="bg-sidebar text-white overflow-y-auto flex-shrink-0"
          style={{ width: '160px' }}
        >
          <div className="px-2 py-2 border-b border-gray-600">
            <h3 className="text-sm font-bold text-center text-gray-200">주제도</h3>
          </div>

          <div className="p-2 space-y-1">
            {MAP_BUTTONS.map((row, ri) => (
              <div key={ri} className="grid grid-cols-3 gap-1">
                {row.map((btn) => (
                  <button
                    key={btn}
                    className="flex flex-col items-center justify-center gap-0.5 p-1.5 rounded
                               bg-gray-700 hover:bg-gray-600 text-white transition-colors cursor-pointer"
                    title={btn}
                  >
                    <MapIcon name={btn} />
                    <span className="text-center leading-tight" style={{ fontSize: '9px' }}>
                      {btn}
                    </span>
                  </button>
                ))}
              </div>
            ))}
          </div>
        </aside>
      )}
    </div>
  );
};

const MapIcon: React.FC<{ name: string }> = ({ name }) => {
  const iconClass = "w-4 h-4 fill-current flex-shrink-0";

  const icons: Record<string, React.ReactNode> = {
    네이버지도: (
      <svg viewBox="0 0 24 24" className={iconClass + " text-green-400"}>
        <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
      </svg>
    ),
    카카오지도: (
      <svg viewBox="0 0 24 24" className={iconClass + " text-yellow-400"}>
        <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
      </svg>
    ),
    브이월드: (
      <svg viewBox="0 0 24 24" className={iconClass + " text-blue-400"}>
        <path d="M20.5 3l-.16.03L15 5.1 9 3 3.36 4.9c-.21.07-.36.25-.36.48V20.5c0 .28.22.5.5.5l.16-.03L9 18.9l6 2.1 5.64-1.9c.21-.07.36-.25.36-.48V3.5c0-.28-.22-.5-.5-.5zM15 19l-6-2.11V5l6 2.11V19z" />
      </svg>
    ),
    출동경로: (
      <svg viewBox="0 0 24 24" className={iconClass + " text-orange-400"}>
        <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
      </svg>
    ),
    소화전: (
      <svg viewBox="0 0 24 24" className={iconClass + " text-red-400"}>
        <path d="M19 3H5c-1.1 0-1.99.9-1.99 2L3 19c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-1 11h-4v4h-4v-4H6v-4h4V6h4v4h4v4z" />
      </svg>
    ),
  };

  return (
    icons[name] || (
      <svg viewBox="0 0 24 24" className={iconClass + " text-gray-300"}>
        <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 14.5v-9l6 4.5-6 4.5z" />
      </svg>
    )
  );
};

export default RightSidebar;
