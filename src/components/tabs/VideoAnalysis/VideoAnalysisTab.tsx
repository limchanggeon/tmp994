import React, { useState, useEffect, useRef } from 'react';
import useAppStore from '../../../store/useAppStore';
import { getCctv } from '../../../services/api';
import type { VideoMenu, CctvItem } from '../../../types';

const MENU_ITEMS: { key: VideoMenu; label: string; icon: React.ReactNode }[] = [
  {
    key: '드론',
    label: '드론',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M12 4C9.24 4 7 6.24 7 9c0 2.76 2.24 5 5 5s5-2.24 5-5c0-2.76-2.24-5-5-5zm0 8c-1.66 0-3-1.34-3-3s1.34-3 3-3 3 1.34 3 3-1.34 3-3 3zM4 8H2v2h2V8zm16 0h-2v2h2V8zM4 14H2v2h2v-2zm16 0h-2v2h2v-2z" />
      </svg>
    ),
  },
  {
    key: '출동차량',
    label: '출동차량',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-red-400">
        <path d="M18.92 6.01C18.72 5.42 18.16 5 17.5 5h-11c-.66 0-1.21.42-1.42 1.01L3 12v8c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-1h12v1c0 .55.45 1 1 1h1c.55 0 1-.45 1-1v-8l-2.08-5.99zM6.5 16c-.83 0-1.5-.67-1.5-1.5S5.67 13 6.5 13s1.5.67 1.5 1.5S7.33 16 6.5 16zm11 0c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5zM5 11l1.5-4.5h11L19 11H5z" />
      </svg>
    ),
  },
  {
    key: '무인소방로봇',
    label: '무인소방로봇',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M20 9V7c0-1.1-.9-2-2-2h-3c0-1.66-1.34-3-3-3S9 3.34 9 5H6c-1.1 0-2 .9-2 2v2c-1.66 0-3 1.34-3 3s1.34 3 3 3v4c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2v-4c1.66 0 3-1.34 3-3s-1.34-3-3-3zM7.5 11.5c0-.83.67-1.5 1.5-1.5s1.5.67 1.5 1.5S9.83 13 9 13s-1.5-.67-1.5-1.5zm7 7.5H9.5v-2h5v2zm.5-6c-.83 0-1.5-.67-1.5-1.5S14.17 10 15 10s1.5.67 1.5 1.5S15.83 13 15 13z" />
      </svg>
    ),
  },
  {
    key: '고속도로',
    label: '고속도로',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
        <path d="M17 10.5V7c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1v10c0 .55.45 1 1 1h12c.55 0 1-.45 1-1v-3.5l4 4v-11l-4 4z" />
      </svg>
    ),
  },
  {
    key: '산불영상',
    label: '산불영상',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-green-400">
        <path d="M17 12h-5v5h5v-5zM16 1v2H8V1H6v2H5c-1.11 0-1.99.9-1.99 2L3 19c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2h-1V1h-2zm3 18H5V8h14v11z" />
      </svg>
    ),
  },
  {
    key: '3D입체화',
    label: '3D 입체화',
    icon: (
      <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current text-blue-400">
        <path d="M12 3L1 9l11 6 9-4.91V17h2V9L12 3zM5 13.18v4L12 21l7-3.82v-4L12 17l-7-3.82z" />
      </svg>
    ),
  },
];

const VideoAnalysisTab: React.FC = () => {
  const { activeVideoMenu, setActiveVideoMenu } = useAppStore();

  return (
    <div className="flex w-full h-full">
      {/* Left sub-menu */}
      <div className="bg-sidebar flex-shrink-0 border-r border-gray-600" style={{ width: '120px' }}>
        <div className="px-2 py-2 border-b border-gray-600">
          <p className="text-gray-400 text-xs text-center">영상분석</p>
        </div>
        <div className="p-2 space-y-1">
          {MENU_ITEMS.map((item) => (
            <button
              key={item.key}
              onClick={() =>
                setActiveVideoMenu(activeVideoMenu === item.key ? null : item.key)
              }
              className={`w-full flex flex-col items-center gap-1 px-2 py-2 rounded text-xs
                         transition-colors cursor-pointer ${
                           activeVideoMenu === item.key
                             ? 'bg-primary-blue text-white'
                             : 'bg-gray-700 text-gray-200 hover:bg-gray-600'
                         }`}
            >
              {item.icon}
              <span className="text-center leading-tight" style={{ fontSize: '10px' }}>
                {item.label}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Content area */}
      <div className="flex-1 overflow-hidden bg-black">
        {activeVideoMenu === null ? (
          <div className="flex items-center justify-center h-full text-gray-500 text-sm">
            <div className="text-center">
              <p className="text-lg mb-2 text-gray-400">영상분석</p>
              <p className="text-gray-600">영상분석탭은 영상으로 표출</p>
              <p className="text-gray-600 text-xs mt-2">좌측 메뉴에서 항목을 선택하세요</p>
            </div>
          </div>
        ) : activeVideoMenu === '고속도로' ? (
          <HighwayCctvPanel onBack={() => setActiveVideoMenu(null)} />
        ) : (
          <VideoGridPanel
            title={activeVideoMenu}
            onBack={() => setActiveVideoMenu(null)}
          />
        )}
      </div>
    </div>
  );
};

// HLS video player using hls.js loaded via CDN (window.Hls)
declare const Hls: any;

const HlsVideo: React.FC<{ url: string; name: string }> = ({ url, name }) => {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    // Try native HLS first (Safari), then hls.js
    if (video.canPlayType('application/vnd.apple.mpegurl')) {
      video.src = url;
    } else if (typeof Hls !== 'undefined' && Hls.isSupported()) {
      const hls = new Hls({ enableWorker: false });
      hls.loadSource(url);
      hls.attachMedia(video);
      return () => hls.destroy();
    } else {
      video.src = url;
    }
  }, [url]);

  return (
    <video
      ref={videoRef}
      className="w-full h-full object-cover"
      autoPlay
      muted
      playsInline
      title={name}
      onError={() => {/* stream may be unavailable */}}
    />
  );
};

const HighwayCctvPanel: React.FC<{ onBack: () => void }> = ({ onBack }) => {
  const { analyzeResult } = useAppStore();
  const [cctvList, setCctvList] = useState<CctvItem[]>([]);
  const [loading, setLoading] = useState(false);

  const lat = analyzeResult?.location?.lat;
  const lng = analyzeResult?.location?.lng;

  useEffect(() => {
    if (lat == null || lng == null) return;
    setLoading(true);
    getCctv(lat, lng, 20).then((data) => {
      setCctvList(data.slice(0, 4));
      setLoading(false);
    });
  }, [lat, lng]);

  const slots = [0, 1, 2, 3];

  return (
    <div className="flex flex-col w-full h-full bg-black">
      <div className="flex items-center justify-between px-3 py-2 bg-gray-900 border-b border-gray-700">
        <div className="flex items-center gap-2">
          <button onClick={onBack} className="p-1.5 hover:bg-gray-700 rounded transition-colors text-white" title="홈으로">
            <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current"><path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" /></svg>
          </button>
          <span className="text-white text-sm font-bold">고속도로 CCTV</span>
        </div>
        <span className="text-gray-400 text-xs">{loading ? '로딩 중...' : `${cctvList.length}개 카메라`}</span>
      </div>
      <div className="flex-1 grid grid-cols-2 grid-rows-2 gap-1 p-1">
        {slots.map((i) => {
          const cam = cctvList[i];
          return (
            <div key={i} className="bg-gray-900 border border-gray-700 rounded flex flex-col overflow-hidden">
              <div className="flex items-center justify-between px-2 py-1 bg-gray-800 flex-shrink-0">
                <span className="text-white text-xs truncate max-w-[80%]">{cam ? cam.name : `채널 ${i + 1}`}</span>
                {cam && <span className="text-red-400 text-xs font-bold">● LIVE</span>}
              </div>
              <div className="flex-1 relative bg-black">
                {cam ? (
                  <HlsVideo url={cam.url} name={cam.name} />
                ) : (
                  <div className="absolute inset-0 flex items-center justify-center text-gray-600">
                    <div className="text-center">
                      <svg viewBox="0 0 24 24" className="w-10 h-10 fill-current mx-auto mb-1">
                        <path d="M17 10.5V7c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1v10c0 .55.45 1 1 1h12c.55 0 1-.45 1-1v-3.5l4 4v-11l-4 4z" />
                      </svg>
                      <p className="text-xs">카메라 없음</p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

interface VideoGridPanelProps {
  title: string;
  onBack: () => void;
}

const VideoGridPanel: React.FC<VideoGridPanelProps> = ({ title, onBack }) => {
  const [playing, setPlaying] = useState(false);

  return (
    <div className="flex flex-col w-full h-full bg-black">
      {/* Top bar */}
      <div className="flex items-center justify-between px-3 py-2 bg-gray-900 border-b border-gray-700">
        <div className="flex items-center gap-2">
          <button
            onClick={onBack}
            className="p-1.5 hover:bg-gray-700 rounded transition-colors text-white"
            title="홈으로"
          >
            <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
              <path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z" />
            </svg>
          </button>
          <span className="text-white text-sm font-bold">{title} 영상</span>
        </div>
        <span className="text-gray-400 text-xs">LIVE</span>
      </div>

      {/* 2x2 Video Grid */}
      <div className="flex-1 grid grid-cols-2 grid-rows-2 gap-1 p-1">
        {[1, 2, 3, 4].map((n) => (
          <div
            key={n}
            className="bg-gray-900 border border-gray-700 rounded flex flex-col"
          >
            {/* Video header */}
            <div className="flex items-center justify-between px-2 py-1 bg-gray-800 rounded-t">
              <span className="text-white text-xs">채널 {n}</span>
              <span className="text-red-400 text-xs pulse font-bold">● LIVE</span>
            </div>
            {/* Video placeholder */}
            <div className="flex-1 flex items-center justify-center">
              <div className="text-center text-gray-600">
                <svg viewBox="0 0 24 24" className="w-10 h-10 fill-current mx-auto mb-1">
                  <path d="M17 10.5V7c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1v10c0 .55.45 1 1 1h12c.55 0 1-.45 1-1v-3.5l4 4v-11l-4 4z" />
                </svg>
                <p className="text-xs">{title} {n}번 카메라</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Playback controls */}
      <div className="flex items-center justify-center gap-4 py-2 bg-gray-900 border-t border-gray-700">
        <button className="text-gray-400 hover:text-white transition-colors">
          <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
            <path d="M6 6h2v12H6zm3.5 6l8.5 6V6z" />
          </svg>
        </button>
        <button
          className="text-white hover:text-yellow-400 transition-colors"
          onClick={() => setPlaying(!playing)}
        >
          {playing ? (
            <svg viewBox="0 0 24 24" className="w-6 h-6 fill-current">
              <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z" />
            </svg>
          ) : (
            <svg viewBox="0 0 24 24" className="w-6 h-6 fill-current">
              <path d="M8 5v14l11-7z" />
            </svg>
          )}
        </button>
        <button className="text-gray-400 hover:text-white transition-colors">
          <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current">
            <path d="M6 18l8.5-6L6 6v12zM16 6v12h2V6h-2z" />
          </svg>
        </button>
        <div className="flex-1 mx-4">
          <input
            type="range"
            min={0}
            max={100}
            defaultValue={0}
            className="w-full accent-yellow-400"
          />
        </div>
        <span className="text-gray-400 text-xs">00:00 / 00:00</span>
      </div>
    </div>
  );
};

export default VideoAnalysisTab;
