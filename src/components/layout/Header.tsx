import React, { useState, useEffect } from 'react';
import useAppStore from '../../store/useAppStore';

const Header: React.FC = () => {
  const [now, setNow] = useState(new Date());
  const { incidentList } = useAppStore();

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const formatDate = (d: Date) => {
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    const hours = String(d.getHours()).padStart(2, '0');
    const minutes = String(d.getMinutes()).padStart(2, '0');
    const seconds = String(d.getSeconds()).padStart(2, '0');
    const weekdays = ['일', '월', '화', '수', '목', '금', '토'];
    const weekday = weekdays[d.getDay()];
    return `${year}-${month}-${day}(${weekday}) ${hours}:${minutes}:${seconds}`;
  };

  // API에서 가져온 사건 목록에서 카운터 산정
  const fireCount = incidentList.filter(
    (i) => i.status !== null && i.status !== 'ERROR',
  ).length;

  return (
    <header className="bg-navy border-b border-gray-700 flex-shrink-0">
      {/* Top row */}
      <div className="flex items-center justify-between px-4 py-2" style={{ minHeight: '48px' }}>
        {/* Left: Logo */}
        <div className="flex items-center gap-3">
          {/* Fire icon */}
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 flex items-center justify-center">
              <svg viewBox="0 0 24 24" className="w-7 h-7 text-orange-400 fill-current">
                <path d="M17.66 11.2C17.43 10.9 17.15 10.64 16.89 10.38C16.22 9.78 15.46 9.35 14.82 8.72C13.33 7.26 13 4.85 13.95 3C13 3.23 12.17 3.75 11.46 4.32C8.87 6.4 7.85 10.07 9.07 13.22C9.11 13.32 9.15 13.42 9.15 13.55C9.15 13.77 9 13.97 8.8 14.05C8.57 14.15 8.33 14.09 8.14 13.93C8.08 13.88 8.04 13.83 8 13.76C6.87 12.33 6.69 10.28 7.45 8.64C5.78 10 4.87 12.3 5 14.47C5.06 14.97 5.12 15.47 5.29 15.97C5.43 16.57 5.7 17.17 6 17.7C7.08 19.43 8.95 20.67 10.96 20.92C13.1 21.19 15.39 20.8 17.03 19.32C18.86 17.66 19.5 15 18.56 12.72L18.43 12.46C18.22 12 17.66 11.2 17.66 11.2Z" />
              </svg>
            </div>
            <span className="text-white font-bold text-lg tracking-wide">P119 현장지원시스템</span>
          </div>
          <span className="bg-red-600 text-white text-xs font-bold px-2 py-0.5 rounded">
            재난현황판
          </span>
        </div>

        {/* Right: controls */}
        <div className="flex items-center gap-4 text-sm text-gray-300">
          <button className="px-3 py-1 border border-gray-500 rounded text-xs hover:bg-gray-700 transition-colors">
            사용자 메뉴얼
          </button>
          <span className="text-gray-300 font-medium">경기도소방재난본부</span>
          <span className="text-gray-200 font-mono text-xs">{formatDate(now)}</span>
          {/* Settings icon */}
          <button className="p-1 hover:text-white transition-colors">
            <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-gray-400 hover:text-white">
              <path d="M19.14,12.94c0.04-0.3,0.06-0.61,0.06-0.94c0-0.32-0.02-0.64-0.07-0.94l2.03-1.58c0.18-0.14,0.23-0.41,0.12-0.61 l-1.92-3.32c-0.12-0.22-0.37-0.29-0.59-0.22l-2.39,0.96c-0.5-0.38-1.03-0.7-1.62-0.94L14.4,2.81c-0.04-0.24-0.24-0.41-0.48-0.41 h-3.84c-0.24,0-0.43,0.17-0.47,0.41L9.25,5.35C8.66,5.59,8.12,5.92,7.63,6.29L5.24,5.33c-0.22-0.08-0.47,0-0.59,0.22L2.74,8.87 C2.62,9.08,2.66,9.34,2.86,9.48l2.03,1.58C4.84,11.36,4.8,11.69,4.8,12s0.02,0.64,0.07,0.94l-2.03,1.58 c-0.18,0.14-0.23,0.41-0.12,0.61l1.92,3.32c0.12,0.22,0.37,0.29,0.59,0.22l2.39-0.96c0.5,0.38,1.03,0.7,1.62,0.94l0.36,2.54 c0.05,0.24,0.24,0.41,0.48,0.41h3.84c0.24,0,0.44-0.17,0.47-0.41l0.36-2.54c0.59-0.24,1.13-0.56,1.62-0.94l2.39,0.96 c0.22,0.08,0.47,0,0.59-0.22l1.92-3.32c0.12-0.22,0.07-0.47-0.12-0.61L19.14,12.94z M12,15.6c-1.98,0-3.6-1.62-3.6-3.6 s1.62-3.6,3.6-3.6s3.6,1.62,3.6,3.6S13.98,15.6,12,15.6z" />
            </svg>
          </button>
        </div>
      </div>

      {/* Counter row */}
      <div className="flex items-center justify-end px-4 pb-1.5 gap-3">
        <CounterBadge
          label="광역"
          count={null}
          color="bg-purple-700"
          icon={
            <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
              <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
            </svg>
          }
        />
        <CounterBadge
          label="화재"
          count={fireCount > 0 ? fireCount : null}
          color="bg-red-700"
          icon={
            <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
              <path d="M17.66 11.2C17.43 10.9 17.15 10.64 16.89 10.38C16.22 9.78 15.46 9.35 14.82 8.72C13.33 7.26 13 4.85 13.95 3C13 3.23 12.17 3.75 11.46 4.32C8.87 6.4 7.85 10.07 9.07 13.22C9.11 13.32 9.15 13.42 9.15 13.55C9.15 13.77 9 13.97 8.8 14.05C8.57 14.15 8.33 14.09 8.14 13.93C8.08 13.88 8.04 13.83 8 13.76C6.87 12.33 6.69 10.28 7.45 8.64C5.78 10 4.87 12.3 5 14.47C5.06 14.97 5.12 15.47 5.29 15.97C5.43 16.57 5.7 17.17 6 17.7C7.08 19.43 8.95 20.67 10.96 20.92C13.1 21.19 15.39 20.8 17.03 19.32C18.86 17.66 19.5 15 18.56 12.72L18.43 12.46C18.22 12 17.66 11.2 17.66 11.2Z" />
            </svg>
          }
        />
        <CounterBadge
          label="구조"
          count={null}
          color="bg-blue-700"
          icon={
            <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
              <path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm0 4c1.4 0 2.8 1.1 2.8 2.5V9c.6.3 1.2.9 1.2 1.5v5c0 .8-.7 1.5-1.5 1.5h-5c-.8 0-1.5-.7-1.5-1.5v-5c0-.6.6-1.2 1.2-1.5V7.5C9.2 6.1 10.6 5 12 5z" />
            </svg>
          }
        />
        <CounterBadge
          label="구급"
          count={null}
          color="bg-green-700"
          icon={
            <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
              <path d="M19 3H5c-1.1 0-1.99.9-1.99 2L3 19c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-1 11h-4v4h-4v-4H6v-4h4V6h4v4h4v4z" />
            </svg>
          }
        />
      </div>
    </header>
  );
};

interface CounterBadgeProps {
  label: string;
  count: number | null;
  color: string;
  icon: React.ReactNode;
}

const CounterBadge: React.FC<CounterBadgeProps> = ({ label, count, color, icon }) => (
  <div className={`flex items-center gap-1.5 ${color} px-3 py-1 rounded text-white text-xs font-medium`}>
    {icon}
    <span>{label}</span>
    <span className="font-bold">{count !== null ? `${count}건` : '-'}</span>
  </div>
);

export default Header;
