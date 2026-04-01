import React, { useState, useEffect, useRef } from 'react';
import useAppStore from '../store/useAppStore';
import { analyzeIncident, getIncidents, getBuildingLedger } from '../services/api';
import type { ApiIncident } from '../types';

interface Props {
  onSubmit: () => void;
}

const SAMPLE_REPORTS = [
  '강남구 역삼동 테헤란로 123, 10층 건물 3층에서 연기가 납니다. 사람이 갇혀있는 것 같습니다.',
  '수원시 팔달구 인계동 아파트 202동 1504호에서 불이 났어요. 빨리 와주세요.',
  '부산 해운대구 중동 해운대 백사장 근처 식당에서 화재 발생, 대피 중입니다.',
];

const ReportInputScreen: React.FC<Props> = ({ onSubmit }) => {
  const [reportText, setReportText] = useState('');
  const [address, setAddress] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recentIncidents, setRecentIncidents] = useState<ApiIncident[]>([]);
  const [now, setNow] = useState(new Date());
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { setAnalyzeResult, setIncidentList, setBuildingLedger } = useAppStore();

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    getIncidents(5).then((data) => setRecentIncidents(Array.isArray(data) ? data : []));
  }, []);

  const formatDate = (d: Date) => {
    const pad = (n: number) => String(n).padStart(2, '0');
    const days = ['일', '월', '화', '수', '목', '금', '토'];
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}(${days[d.getDay()]}) ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  };

  const formatRelative = (dateStr: string) => {
    const diff = Math.floor((Date.now() - new Date(dateStr).getTime()) / 1000);
    if (diff < 60) return `${diff}초 전`;
    if (diff < 3600) return `${Math.floor(diff / 60)}분 전`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}시간 전`;
    return new Date(dateStr).toLocaleDateString('ko-KR');
  };

  const handleSubmit = async () => {
    if (!reportText.trim()) {
      setError('신고 내용을 입력해 주세요.');
      textareaRef.current?.focus();
      return;
    }
    setError(null);
    setIsAnalyzing(true);

    const result = await analyzeIncident(reportText.trim(), address.trim() || null);
    if (result) {
      setAnalyzeResult(result);
      const lat = result.location?.lat;
      const lng = result.location?.lng;
      const [incidents, ledger] = await Promise.all([
        getIncidents(20),
        lat != null && lng != null ? getBuildingLedger(lat, lng) : Promise.resolve(null),
      ]);
      setIncidentList(incidents);
      setBuildingLedger(ledger);
      onSubmit();
    } else {
      setError('분석 중 오류가 발생했습니다. 백엔드 서버 연결을 확인해 주세요.');
    }
    setIsAnalyzing(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && e.ctrlKey) handleSubmit();
  };

  const handleLoadRecent = (incident: ApiIncident) => {
    setReportText(incident.reporter_text ?? '');
  };

  return (
    <div className="flex flex-col w-full h-full bg-navy overflow-hidden">
      {/* Header */}
      <header className="bg-navy border-b border-gray-700 flex-shrink-0 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <svg viewBox="0 0 24 24" className="w-7 h-7 text-orange-400 fill-current">
            <path d="M17.66 11.2C17.43 10.9 17.15 10.64 16.89 10.38C16.22 9.78 15.46 9.35 14.82 8.72C13.33 7.26 13 4.85 13.95 3C13 3.23 12.17 3.75 11.46 4.32C8.87 6.4 7.85 10.07 9.07 13.22C9.11 13.32 9.15 13.42 9.15 13.55C9.15 13.77 9 13.97 8.8 14.05C8.57 14.15 8.33 14.09 8.14 13.93C8.08 13.88 8.04 13.83 8 13.76C6.87 12.33 6.69 10.28 7.45 8.64C5.78 10 4.87 12.3 5 14.47C5.06 14.97 5.12 15.47 5.29 15.97C5.43 16.57 5.7 17.17 6 17.7C7.08 19.43 8.95 20.67 10.96 20.92C13.1 21.19 15.39 20.8 17.03 19.32C18.86 17.66 19.5 15 18.56 12.72L18.43 12.46C18.22 12 17.66 11.2 17.66 11.2Z" />
          </svg>
          <span className="text-white font-bold text-lg tracking-wide">P119 현장지원시스템</span>
          <span className="bg-red-600 text-white text-xs font-bold px-2 py-0.5 rounded">신고 접수</span>
        </div>
        <div className="flex items-center gap-4 text-sm text-gray-300">
          <span className="text-gray-300 font-medium">경기도소방재난본부</span>
          <span className="text-gray-200 font-mono text-xs">{formatDate(now)}</span>
        </div>
      </header>

      {/* Body */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left: input form */}
        <div className="flex-1 flex flex-col items-center justify-center px-8 py-10 gap-6">
          {/* Title */}
          <div className="text-center mb-2">
            <div className="flex items-center justify-center gap-2 mb-1">
              <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
              <span className="text-red-400 text-xs font-semibold tracking-widest uppercase">Live</span>
            </div>
            <h1 className="text-white text-2xl font-bold">신고 내용 입력</h1>
            <p className="text-gray-400 text-sm mt-1">신고 접수 내용을 입력하면 AI가 상황을 분석합니다</p>
          </div>

          {/* Main input card */}
          <div className="w-full max-w-2xl bg-navy-light border border-gray-600 rounded-lg p-5 flex flex-col gap-4">
            {/* Reporter text */}
            <div className="flex flex-col gap-1.5">
              <label className="text-gray-300 text-xs font-semibold tracking-wide flex items-center gap-1.5">
                <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 fill-current text-orange-400">
                  <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z" />
                </svg>
                신고 내용 <span className="text-red-400">*</span>
              </label>
              <textarea
                ref={textareaRef}
                value={reportText}
                onChange={(e) => setReportText(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="신고 접수 내용을 그대로 입력하세요&#10;예) 강남구 역삼동 123번지 건물 3층에서 연기가 납니다. 사람이 있는 것 같아요."
                className="w-full h-36 bg-navy border border-gray-600 rounded text-white text-sm placeholder-gray-500 resize-none p-3 focus:outline-none focus:border-orange-500 transition-colors leading-relaxed"
                disabled={isAnalyzing}
              />
              <span className="text-gray-500 text-xs text-right">{reportText.length}자 · Ctrl+Enter로 제출</span>
            </div>

            {/* Address */}
            <div className="flex flex-col gap-1.5">
              <label className="text-gray-300 text-xs font-semibold tracking-wide flex items-center gap-1.5">
                <svg viewBox="0 0 24 24" className="w-3.5 h-3.5 fill-current text-blue-400">
                  <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
                </svg>
                발생 주소 <span className="text-gray-500">(선택)</span>
              </label>
              <input
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="예) 경기도 수원시 팔달구 인계동 123-4"
                className="w-full bg-navy border border-gray-600 rounded text-white text-sm placeholder-gray-500 px-3 py-2 focus:outline-none focus:border-blue-500 transition-colors"
                disabled={isAnalyzing}
              />
            </div>

            {/* Error */}
            {error && (
              <div className="flex items-center gap-2 bg-red-900/40 border border-red-700 rounded px-3 py-2 text-red-300 text-xs">
                <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current flex-shrink-0">
                  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z" />
                </svg>
                {error}
              </div>
            )}

            {/* Submit */}
            <button
              onClick={handleSubmit}
              disabled={isAnalyzing}
              className="w-full py-3 rounded font-bold text-sm tracking-wide transition-all flex items-center justify-center gap-2
                bg-orange-600 hover:bg-orange-500 text-white disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isAnalyzing ? (
                <>
                  <svg className="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                  </svg>
                  AI 분석 중...
                </>
              ) : (
                <>
                  <svg viewBox="0 0 24 24" className="w-4 h-4 fill-current">
                    <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
                  </svg>
                  AI 분석 시작
                </>
              )}
            </button>
          </div>

          {/* Sample inputs */}
          <div className="w-full max-w-2xl">
            <p className="text-gray-500 text-xs mb-2">샘플 신고 내용</p>
            <div className="flex flex-col gap-1.5">
              {SAMPLE_REPORTS.map((s, i) => (
                <button
                  key={i}
                  onClick={() => setReportText(s)}
                  disabled={isAnalyzing}
                  className="text-left text-xs text-gray-400 hover:text-gray-200 bg-navy-light/50 hover:bg-navy-light border border-gray-700 hover:border-gray-500 rounded px-3 py-2 transition-all truncate disabled:opacity-40"
                >
                  <span className="text-orange-500 font-bold mr-1.5">#{i + 1}</span>
                  {s}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right: recent incidents */}
        <div className="w-72 flex-shrink-0 border-l border-gray-700 bg-navy-light flex flex-col">
          <div className="px-4 py-3 border-b border-gray-700 flex items-center justify-between">
            <span className="text-gray-200 text-xs font-bold tracking-wide">최근 신고 이력</span>
            <span className="text-gray-500 text-xs">{recentIncidents.length}건</span>
          </div>
          <div className="flex-1 overflow-y-auto">
            {recentIncidents.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full gap-2 text-gray-600">
                <svg viewBox="0 0 24 24" className="w-8 h-8 fill-current">
                  <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z" />
                </svg>
                <span className="text-xs">이력 없음</span>
              </div>
            ) : (
              recentIncidents.map((inc) => (
                <button
                  key={inc.id}
                  onClick={() => handleLoadRecent(inc)}
                  disabled={isAnalyzing}
                  className="w-full text-left px-4 py-3 border-b border-gray-700/50 hover:bg-navy transition-colors disabled:opacity-40 group"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-orange-400 text-xs font-bold">#{inc.id}</span>
                    <span className={`text-xs px-1.5 py-0.5 rounded ${
                      inc.status === 'ERROR' ? 'bg-red-900/50 text-red-300' : 'bg-green-900/50 text-green-300'
                    }`}>
                      {inc.status ?? '처리중'}
                    </span>
                  </div>
                  <p className="text-gray-300 text-xs leading-relaxed line-clamp-2 group-hover:text-white transition-colors">
                    {inc.reporter_text ?? '-'}
                  </p>
                  <p className="text-gray-600 text-xs mt-1">
                    {inc.created_at ? formatRelative(inc.created_at) : ''}
                  </p>
                </button>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReportInputScreen;
