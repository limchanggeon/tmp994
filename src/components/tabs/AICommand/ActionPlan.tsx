import React from 'react';
import useAppStore from '../../../store/useAppStore';
import type { ActionPlanSubTab } from '../../../types';

const SUB_TABS: { key: ActionPlanSubTab; label: string; color: string; activeColor: string }[] = [
  { key: '자원동원현황', label: '자원동원현황', color: 'bg-gray-700 text-gray-300', activeColor: 'bg-red-400 text-white' },
  { key: '대응활동계획', label: '대응활동계획', color: 'bg-gray-700 text-gray-300', activeColor: 'bg-green-600 text-white' },
  { key: '화재영상', label: '화재영상', color: 'bg-gray-700 text-gray-300', activeColor: 'bg-gray-500 text-white' },
  { key: '3d도면', label: '3d도면', color: 'bg-gray-700 text-gray-300', activeColor: 'bg-gray-500 text-white' },
];

const ActionPlan: React.FC = () => {
  const { activeActionPlanSubTab, setActiveActionPlanSubTab } = useAppStore();

  return (
    <div className="text-white text-xs flex flex-col h-full">
      {/* Sub tabs */}
      <div className="flex flex-wrap gap-1 p-2 border-b border-gray-600 flex-shrink-0">
        {SUB_TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveActionPlanSubTab(tab.key)}
            className={`px-2 py-1 rounded text-xs font-medium transition-colors ${
              activeActionPlanSubTab === tab.key ? tab.activeColor : tab.color + ' hover:bg-gray-600'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Sub-tab content */}
      <div className="flex-1 overflow-y-auto p-2">
        {activeActionPlanSubTab === '자원동원현황' && <ResourceStatus />}
        {activeActionPlanSubTab === '대응활동계획' && <ResponsePlan />}
        {activeActionPlanSubTab === '화재영상' && (
          <PlaceholderContent title="화재 영상" note="영상 스트리밍 연동 필요" />
        )}
        {activeActionPlanSubTab === '3d도면' && (
          <PlaceholderContent title="3D 도면" note="3D 렌더링 연동 필요" />
        )}
      </div>
    </div>
  );
};

const ResourceStatus: React.FC = () => {
  const { analyzeResult } = useAppStore();
  const needs = analyzeResult?.can_card?.needs ?? [];
  const resourceNeed = needs.find((n) => n.label === '자원');
  const commandNeed = needs.find((n) => n.label === '지휘');
  const sopNeed = needs.find((n) => n.label === 'SOP');

  return (
    <div className="space-y-3">
      {resourceNeed ? (
        <div>
          <p className="font-bold text-red-300 mb-2">①투입 자원</p>
          <div className="pl-2 text-gray-300">
            <p>{resourceNeed.value}</p>
          </div>
        </div>
      ) : (
        <div>
          <p className="font-bold text-red-300 mb-2">①투입 자원</p>
          <p className="pl-2 text-gray-500">데이터 없음</p>
        </div>
      )}

      {commandNeed && (
        <div>
          <p className="font-bold text-red-300 mb-2">②지휘 수준</p>
          <div className="pl-2 text-gray-300">
            <p>{commandNeed.value}</p>
          </div>
        </div>
      )}

      {sopNeed && (
        <div>
          <p className="font-bold text-red-300 mb-2">③SOP 참조</p>
          <div className="pl-2 text-gray-300">
            <p>{sopNeed.value}</p>
          </div>
        </div>
      )}

      {needs.length === 0 && (
        <p className="text-gray-500">데이터 없음</p>
      )}
    </div>
  );
};

const ResponsePlan: React.FC = () => {
  const { analyzeResult } = useAppStore();
  const can = analyzeResult?.can_card ?? null;
  const sop = analyzeResult?.sop ?? null;
  const warnings = analyzeResult?.parsing?.warnings ?? [];

  return (
    <div className="space-y-3">
      <div>
        <p className="font-bold text-green-300 mb-2">①작전도</p>
        <div className="bg-gray-800 border border-gray-600 rounded p-2 h-16 flex items-center justify-center text-gray-500 text-xs">
          방면별 소방력 배치 지도
        </div>
      </div>

      <div>
        <p className="font-bold text-green-300 mb-2">①위험성</p>
        {warnings.length > 0 ? (
          <ul className="space-y-0.5 pl-2 text-gray-300">
            {warnings.map((w, i) => (
              <li key={i} className="flex items-center gap-1">
                <span className="text-red-400">⚠</span>
                <span>{w}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="pl-2 text-gray-500">데이터 없음</p>
        )}
      </div>

      <div>
        <p className="font-bold text-green-300 mb-2">①지휘조직</p>
        <div className="space-y-0.5 pl-2 text-gray-300">
          {sop?.command_level ? (
            <p><span className="text-yellow-300">지휘:</span> {sop.command_level}</p>
          ) : (
            <p className="text-gray-500">데이터 없음</p>
          )}
        </div>
      </div>

      <div>
        <p className="font-bold text-green-300 mb-2">①대응목표</p>
        {can?.actions?.length ? (
          <ul className="space-y-0.5 pl-2">
            {can.actions.map((action, i) => (
              <li key={i} className="flex items-start gap-1 text-gray-300">
                <span className="text-blue-400">-</span>
                <span>{action}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="pl-2 text-gray-500">데이터 없음</p>
        )}
      </div>

      <div>
        <p className="font-bold text-green-300 mb-2">타임라인</p>
        <div className="space-y-1 pl-2 border-l-2 border-gray-600">
          <p className="ml-2 text-gray-500 text-xs">타임라인 데이터 없음</p>
        </div>
      </div>
    </div>
  );
};

const PlaceholderContent: React.FC<{ title: string; note: string }> = ({ title, note }) => (
  <div className="flex items-center justify-center h-full min-h-24 text-gray-500">
    <div className="text-center">
      <p className="font-bold text-gray-400">{title}</p>
      <p className="text-xs mt-1">{note}</p>
    </div>
  </div>
);

export default ActionPlan;
