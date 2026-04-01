import React from 'react';
import useAppStore from '../../../store/useAppStore';
import type { AISubTab } from '../../../types';
import SituationEval from './SituationEval';
import ResponseGoal from './ResponseGoal';
import ActionPlan from './ActionPlan';
import ResponseEval from './ResponseEval';

const AI_SUBTABS: {
  key: AISubTab;
  label: string;
  activeColor: string;
  inactiveColor: string;
}[] = [
  {
    key: '상황평가',
    label: '상황평가',
    activeColor: 'bg-blue-600 text-white',
    inactiveColor: 'bg-gray-700 text-gray-400 hover:bg-gray-600',
  },
  {
    key: '대응목표',
    label: '대응목표',
    activeColor: 'bg-gray-500 text-white',
    inactiveColor: 'bg-gray-700 text-gray-400 hover:bg-gray-600',
  },
  {
    key: '활동계획',
    label: '활동계획',
    activeColor: 'bg-yellow-500 text-black',
    inactiveColor: 'bg-gray-700 text-gray-400 hover:bg-gray-600',
  },
  {
    key: '대응평가',
    label: '대응평가',
    activeColor: 'bg-white text-black',
    inactiveColor: 'bg-gray-700 text-gray-400 hover:bg-gray-600',
  },
];

const AICommandTab: React.FC = () => {
  const { openAISubTabs, toggleAISubTab, isReassessing, analyzeResult } = useAppStore();

  // AI 착안사항: CAN 조건 또는 SOP 필수 조치에서 추출
  const aiNotes: string[] = (() => {
    const conditions = analyzeResult?.can_card?.conditions ?? [];
    const actions = analyzeResult?.sop?.required_actions ?? [];
    const items = [
      ...conditions.map((c) => c.text),
      ...actions,
    ].filter(Boolean);
    return items.length > 0 ? items.slice(0, 5) : [];
  })();

  return (
    <div className="relative flex flex-col w-full h-full bg-navy overflow-hidden">
      {/* Sub-tabs header row */}
      <div className="flex items-center gap-2 px-4 py-2 border-b border-gray-600 flex-shrink-0 bg-navy-light">
        {AI_SUBTABS.map((tab) => {
          const isOpen = openAISubTabs.includes(tab.key);
          return (
            <button
              key={tab.key}
              onClick={() => toggleAISubTab(tab.key)}
              className={`px-4 py-1.5 rounded text-xs font-semibold transition-colors ${
                isOpen ? tab.activeColor : tab.inactiveColor
              }`}
            >
              {tab.label}
            </button>
          );
        })}
        <div className="ml-auto text-gray-400 text-xs">
          {openAISubTabs.length === 0 && '탭을 선택하세요'}
          {openAISubTabs.length > 0 && `${openAISubTabs.length}개 탭 활성`}
        </div>
      </div>

      {/* Main content area */}
      <div className="flex-1 flex overflow-hidden">
        {/* Column panels */}
        <div className="flex-1 flex overflow-hidden">
          {AI_SUBTABS.map((tab) => {
            const isOpen = openAISubTabs.includes(tab.key);
            if (!isOpen) return null;
            return (
              <div
                key={tab.key}
                className="flex-1 flex flex-col border-r border-gray-600 overflow-hidden min-w-0"
                style={{ minWidth: '200px' }}
              >
                {/* Column header */}
                <div className={`px-3 py-2 text-xs font-bold flex-shrink-0 ${
                  tab.key === '상황평가' ? 'bg-blue-800 text-blue-200' :
                  tab.key === '대응목표' ? 'bg-gray-700 text-gray-200' :
                  tab.key === '활동계획' ? 'bg-yellow-700 text-yellow-200' :
                  'bg-gray-600 text-gray-100'
                }`}>
                  {tab.label}
                </div>
                {/* Column content */}
                <div className="flex-1 overflow-y-auto bg-gray-900">
                  {tab.key === '상황평가' && <SituationEval />}
                  {tab.key === '대응목표' && <ResponseGoal />}
                  {tab.key === '활동계획' && <ActionPlan />}
                  {tab.key === '대응평가' && <ResponseEval />}
                </div>
              </div>
            );
          })}

          {openAISubTabs.length === 0 && (
            <div className="flex-1 flex items-center justify-center text-gray-500 text-sm">
              <div className="text-center">
                <p className="text-lg mb-2">AI 지휘보좌</p>
                <p className="text-gray-600">상단의 탭을 클릭하여 내용을 확인하세요</p>
              </div>
            </div>
          )}
        </div>

        {/* AI 착안사항 floating panel */}
        <div
          className="flex-shrink-0 border-l border-yellow-600 bg-gray-900 overflow-y-auto"
          style={{ width: '180px' }}
        >
          <div className="px-3 py-2 bg-yellow-700 bg-opacity-30 border-b border-yellow-600">
            <p className="text-yellow-300 text-xs font-bold">AI 착안사항</p>
            <p className="text-yellow-500 text-xs">자동 생성</p>
          </div>
          <div className="p-2 space-y-2">
            {aiNotes.length > 0 ? (
              aiNotes.map((note, i) => (
                <div
                  key={i}
                  className="border border-yellow-700 rounded p-2 bg-yellow-900 bg-opacity-20"
                >
                  <p className="text-yellow-200 text-xs">{note}</p>
                </div>
              ))
            ) : (
              <div className="border border-gray-600 rounded p-2 bg-gray-800">
                <p className="text-gray-400 text-xs">데이터 없음</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Reassessing overlay */}
      {isReassessing && (
        <div className="absolute inset-0 bg-black bg-opacity-80 flex items-center justify-center z-50">
          <div className="text-center text-white">
            <div className="hourglass-spin text-6xl mb-4">⌛</div>
            <p className="text-xl font-bold text-yellow-400">AI 재평가 중...</p>
            <p className="text-gray-400 text-sm mt-2">잠시만 기다려주세요</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default AICommandTab;
